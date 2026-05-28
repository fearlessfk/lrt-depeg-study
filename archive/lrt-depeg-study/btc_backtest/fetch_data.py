"""
主流币 PT（LBTC）回测 — 数据获取

数据策略：
  - BTC/USDT 价格：Binance API（真实数据）
  - LBTC/BTC 比率：合成（peg + 已知脱锚事件）
  - LBTC PT 价格：合成（基于 Implied APY 模型）
  - Babylon 质押收益率：合成（基于已公布范围）
  - BTC 永续资金费率：Binance API（真实数据）
  - Aave USDC 借款利率：从 quant_backtest/data/borrow_hourly.csv 复制

⚠ PT 价格、LBTC/BTC 比率和 Babylon 收益率为合成数据。
"""

import logging, os, time
from datetime import datetime, timedelta, timezone
import pandas as pd
import numpy as np
import requests
import shutil

log = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "btc_backtest", "data")
os.makedirs(DATA_DIR, exist_ok=True)

START_DT = datetime(2024, 5, 1, tzinfo=timezone.utc)
END_DT = datetime(2026, 5, 1, tzinfo=timezone.utc)

# Pendle LBTC 到期日（从 Pendle API 获取）
LBTC_EXPIRIES = [
    "2024-12-26", "2025-03-27", "2025-06-26",
    "2025-09-25", "2025-12-18",
]

# LBTC/BTC 脱锚事件
LBTC_DEVENTS = [
    ("2024-07-01 12:00", 48, -1.5, "liquidity", "早期流动性不足"),
    ("2024-08-05 06:00", 12, -2.5, "macro_shock", "8/5 黑色星期一"),
    ("2024-12-15 08:00", 72, -3.0, "security", "Babylon 协议安全审计延期"),
    ("2025-04-10 16:00", 36, -2.0, "liquidity", "跨链桥拥堵导致 LBTC 折价"),
    ("2025-09-20 00:00", 120, -5.0, "staker_unbond", "大量验证者解质押，LBTC 流动性承压"),
]


def fetch_btc_price() -> pd.DataFrame:
    """从 Binance 获取 BTC/USDT 小时级价格"""
    log.info("[1/6] BTC/USDT hourly (Binance)...")
    start_ts = int(START_DT.timestamp() * 1000)
    end_ts = int(END_DT.timestamp() * 1000)

    all_k = []
    cursor = start_ts
    while cursor < end_ts:
        params = {
            "symbol": "BTCUSDT", "interval": "1h",
            "startTime": cursor, "endTime": end_ts, "limit": 1000,
        }
        try:
            r = requests.get("https://api.binance.com/api/v3/klines", params=params, timeout=30)
            r.raise_for_status()
            data = r.json()
            if not data:
                break
            for k in data:
                all_k.append({
                    "timestamp": datetime.fromtimestamp(k[0] / 1000, tz=timezone.utc),
                    "btc_price": float(k[4]),
                })
            last = data[-1][0]
            if last <= cursor:
                break
            cursor = last + 1
        except Exception as e:
            log.warning(f"  Binance fetch error: {e}")
            break
        time.sleep(0.05)

    df = pd.DataFrame(all_k).drop_duplicates(subset="timestamp").sort_values("timestamp")
    df = df.set_index("timestamp").resample("h").ffill().reset_index()
    log.info(f"  → {len(df)} rows, range: {df['timestamp'].min()} → {df['timestamp'].max()}")
    return df


def fetch_btc_funding() -> pd.DataFrame:
    """从 Binance 获取 BTC 永续资金费率"""
    log.info("[2/6] BTC funding rate (Binance)...")
    start_ts = int(START_DT.timestamp() * 1000)
    end_ts = int(END_DT.timestamp() * 1000)

    all_r = []
    cursor = start_ts
    while cursor < end_ts:
        params = {
            "symbol": "BTCUSDT",
            "startTime": cursor, "endTime": end_ts, "limit": 1000,
        }
        try:
            r = requests.get("https://fapi.binance.com/fapi/v1/fundingRate", params=params, timeout=30)
            r.raise_for_status()
            data = r.json()
            if not data:
                break
            for e in data:
                all_r.append({
                    "timestamp": datetime.fromtimestamp(e["fundingTime"] / 1000, tz=timezone.utc),
                    "funding_rate": float(e["fundingRate"]),
                })
            last = data[-1]["fundingTime"]
            if last <= cursor:
                break
            cursor = last + 1
        except Exception as e:
            log.warning(f"  Funding fetch error: {e}")
            break
        time.sleep(0.05)

    if all_r:
        df = pd.DataFrame(all_r).drop_duplicates(subset="timestamp").sort_values("timestamp")
        log.info(f"  → {len(df)} rows (raw, 8h intervals)")
    else:
        log.warning("  No funding data — synthetic fallback")
        dates = pd.date_range(START_DT, END_DT, freq="8h", tz=timezone.utc)
        np.random.seed(42)
        rates = np.clip(np.random.lognormal(-5.3, 0.8, len(dates)) * 0.0001, 0.00001, 0.001)
        df = pd.DataFrame({"timestamp": dates, "funding_rate": rates})

    # 重采样到小时级
    df_hourly = df.set_index("timestamp").resample("h").ffill().reset_index()
    df_hourly["funding_rate_hourly"] = df_hourly["funding_rate"]
    log.info(f"  → {len(df_hourly)} rows (hourly)")
    return df_hourly


def synthesize_lbtc_ratio(btc_price: pd.DataFrame) -> pd.Series:
    """
    合成 LBTC/BTC 小时级比率。

    LBTC 是 Babylon 上的 BTC 质押衍生品（LST），
    正常情况下应 1:1 锚定 BTC。脱锚时 LBTC < BTC。
    """
    log.info("[3/6] Synthesizing LBTC/BTC ratio...")
    hours = pd.DatetimeIndex(btc_price["timestamp"])
    n = len(hours)
    np.random.seed(42)

    noise = np.random.normal(0, 0.0003, n)
    noise = pd.Series(noise).ewm(span=48).mean().values
    ratio = 1.0 + noise

    for start_str, dur_h, max_dep, etype, desc in LBTC_DEVENTS:
        evt_start = datetime.strptime(start_str, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        evt_end = evt_start + timedelta(hours=dur_h)

        start_idx = hours.get_indexer([evt_start], method="nearest")[0]
        end_idx = hours.get_indexer([evt_end], method="nearest")[0]
        evt_len = end_idx - start_idx
        if evt_len < 2:
            continue

        entry_len = max(1, int(evt_len * 0.2))
        hold_len = max(1, int(evt_len * 0.3))
        recovery_len = evt_len - entry_len - hold_len

        depeg_path = np.zeros(evt_len)
        depeg_path[:entry_len] = np.linspace(0, max_dep, entry_len)
        depeg_path[entry_len:entry_len + hold_len] = max_dep
        if recovery_len > 0:
            depeg_path[entry_len + hold_len:] = np.linspace(max_dep, 0, recovery_len)

        ratio[start_idx:end_idx] = 1.0 + depeg_path / 100.0
        log.info(f"    Event @ {evt_start.date()}: max={max_dep:+.1f}% dur={dur_h:.0f}h")

    min_r, max_r = ratio.min(), ratio.max()
    log.info(f"  LBTC/BTC ratio: [{min_r:.4f}, {max_r:.4f}]")
    return pd.Series(ratio, name="lbtc_btc_ratio", index=range(n))


def compute_implied_apy(pt_price: float, days_to_expiry: float) -> float:
    if pt_price <= 0 or days_to_expiry <= 1:
        return 0.0
    return (1.0 / pt_price - 1.0) * 365.0 / days_to_expiry


def synthesize_lbtc_pt_price(btc_price_arr: np.ndarray, ratio_arr: np.ndarray,
                              hours: pd.DatetimeIndex) -> pd.Series:
    """
    合成 LBTC PT 小时级价格。

    LBTC PT 面值 = 1 LBTC（到期时），LBTC = ratio × BTC。
    PT 折价来自：到期时间 + 协议风险 + 流动性溢价。
    """
    log.info("[4/6] Synthesizing LBTC PT hourly prices...")
    n = len(btc_price_arr)
    np.random.seed(126)

    expiry_dates = sorted([datetime.strptime(e, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                           for e in LBTC_EXPIRIES])
    log.info(f"  Using {len(expiry_dates)} expiry dates")

    days_to_expiry = np.full(n, 90.0)
    for i, ts in enumerate(hours):
        future = [e for e in expiry_dates if e > ts]
        if future:
            dte = (future[0] - ts).total_seconds() / 86400.0
            days_to_expiry[i] = np.clip(dte, 7, 180)

    # 基础 spread（正常市场 0-1.5%）
    base_spread = np.random.uniform(0.0, 0.015, n)
    base_spread = pd.Series(base_spread).ewm(span=720).mean().values

    # 事件 spread（带均值回归）
    DECAY_HOURS = 168
    event_spread = np.zeros(n)
    for start_str, dur_h, max_dep, etype, desc in LBTC_DEVENTS:
        evt_start = datetime.strptime(start_str, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        evt_end = evt_start + timedelta(hours=dur_h)
        for i, ts in enumerate(hours):
            if evt_start <= ts <= evt_end:
                if abs(max_dep) > 3:
                    event_spread[i] = np.random.uniform(0.10, 0.25)
                elif abs(max_dep) > 2:
                    event_spread[i] = np.random.uniform(0.03, 0.10)
                else:
                    event_spread[i] = np.random.uniform(0.01, 0.03)
            elif evt_end < ts <= evt_end + timedelta(hours=DECAY_HOURS):
                decay_frac = 1.0 - (ts - evt_end).total_seconds() / (DECAY_HOURS * 3600)
                if abs(max_dep) > 3:
                    event_spread[i] = np.random.uniform(0.05, 0.15) * decay_frac
                elif abs(max_dep) > 2:
                    event_spread[i] = np.random.uniform(0.02, 0.05) * decay_frac

    event_spread = pd.Series(event_spread).ewm(span=24).mean().values
    event_spread = np.clip(event_spread, 0, 0.50)

    # Babylon 基础质押收益率（假设 1-4% APY)
    babylon_apy = np.random.uniform(0.01, 0.04, n)
    babylon_apy = pd.Series(babylon_apy).ewm(span=720).mean().values

    total_apy = babylon_apy + base_spread + event_spread
    total_apy = np.clip(total_apy, 0.005, 3.0)

    # PT 价格 = 1 / (1 + apy * dte / 365)
    pt_price = 1.0 / (1.0 + total_apy * days_to_expiry / 365.0)
    pt_price = np.clip(pt_price, 0.60, 1.0)

    # 面值 × BTC 价格 × ratio 得到美元价格
    # 注意：这里 PT 面值是 1 LBTC，所以 USD 价格 = pt_price × btc_price × ratio
    # 但我们只保存 PT 本身的价格比率，回测中会乘 BTC 价格

    min_p, max_p = pt_price.min(), pt_price.max()
    log.info(f"  PT price range: [{min_p:.4f}, {max_p:.4f}]")
    implied_apy = np.array([compute_implied_apy(p, d) for p, d in zip(pt_price, days_to_expiry)])
    log.info(f"  Implied APY range: [{implied_apy.min()*100:.1f}%, {implied_apy.max()*100:.1f}%]")

    return pd.Series(pt_price, index=hours)


def synthesize_babylon_apy() -> pd.Series:
    """合成 Babylon 质押收益率序列"""
    log.info("[5/6] Synthesizing Babylon yield APY...")
    hours = pd.date_range(START_DT, END_DT, freq="h", tz=timezone.utc)
    n = len(hours)
    np.random.seed(21)

    periods = [
        ("2024-05-01", "2024-09-01", 0.04, 0.02),
        ("2024-09-01", "2025-01-01", 0.06, 0.03),
        ("2025-01-01", "2025-06-01", 0.05, 0.02),
        ("2025-06-01", "2025-10-01", 0.04, 0.02),
        ("2025-10-01", "2026-01-01", 0.03, 0.01),
        ("2026-01-01", "2026-05-01", 0.05, 0.02),
    ]

    apy = np.zeros(n)
    for start_s, end_s, mean_apy, std_apy in periods:
        s = datetime.strptime(start_s, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        e = datetime.strptime(end_s, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        mask = (hours >= s) & (hours < e)
        n_period = mask.sum()
        apy[mask] = np.clip(np.random.normal(mean_apy, std_apy, n_period), 0.001, 0.15)

    apy = pd.Series(apy).ewm(span=24).mean().values
    apy = np.clip(apy, 0.001, 0.15)
    return pd.Series(apy, index=hours)


def copy_borrow_rate() -> str:
    """复制借款利率数据"""
    src = os.path.join(BASE_DIR, "quant_backtest", "data", "borrow_hourly.csv")
    dst = os.path.join(DATA_DIR, "borrow_hourly.csv")
    if os.path.exists(src):
        shutil.copy2(src, dst)
        log.info("[6/6] Copied Aave borrow rate")
        return dst
    log.warning("[6/6] Borrow rate not found, generating synthetic...")
    hours = pd.date_range(START_DT, END_DT, freq="h", tz=timezone.utc)
    np.random.seed(42)
    apr = np.clip(np.random.lognormal(1.5, 0.6, len(hours)), 1.0, 45.0)
    df = pd.DataFrame({"timestamp": hours, "borrow_rate_apr": apr})
    df.to_csv(dst, index=False)
    return dst


def merge_and_save(btc: pd.DataFrame, lbtc_ratio: pd.Series,
                   pt_price: pd.Series, babylon_apy: pd.Series,
                   funding: pd.DataFrame, borrow_path: str):
    """合并为 btc_backtest/data/lbtc_prices_hourly.csv"""
    log.info("Merging to hourly prices...")
    hours = pd.DatetimeIndex(btc["timestamp"])
    fund_8h = funding.set_index("timestamp")["funding_rate_hourly"]
    borrow = pd.read_csv(borrow_path, parse_dates=["timestamp"])
    borrow_idx = borrow.set_index("timestamp")["borrow_rate_apr"]

    expiry_dates = sorted([datetime.strptime(e, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                           for e in LBTC_EXPIRIES])

    rows = []
    for i, ts in enumerate(hours):
        future = [e for e in expiry_dates if e > ts]
        dte = (future[0] - ts).total_seconds() / 86400.0 if future else 90.0
        dte = np.clip(dte, 7, 180)

        # 资金费率（小时级）
        fr = fund_8h.reindex([ts], method="ffill").iloc[0] if ts in fund_8h.index else 0
        fr_val = float(fr) if pd.notna(fr) else 0.0

        br = borrow_idx.reindex([ts], method="ffill").iloc[0] if ts in borrow_idx.index else 5.0
        br = float(br) if pd.notna(br) else 5.0

        iapy = compute_implied_apy(pt_price.iloc[i], dte)

        rows.append({
            "timestamp": ts,
            "btc_price": round(btc["btc_price"].iloc[i], 2),
            "lbtc_btc_ratio": round(lbtc_ratio.iloc[i], 6),
            "pt_price": round(pt_price.iloc[i], 6),
            "implied_apy": round(iapy, 6),
            "underlying_apy": round(babylon_apy.iloc[i], 6),
            "days_to_expiry": round(dte, 2),
            "funding_rate_hourly": fr_val,
            "borrow_rate_apr": round(br, 4),
        })

    result = pd.DataFrame(rows)
    out_path = os.path.join(DATA_DIR, "lbtc_prices_hourly.csv")
    result.to_csv(out_path, index=False)
    log.info(f"  → {out_path}: {len(result)} rows")
    log.info(f"  BTC price: [{result['btc_price'].min():.0f}, {result['btc_price'].max():.0f}]")
    log.info(f"  LBTC/BTC ratio: [{result['lbtc_btc_ratio'].min():.4f}, {result['lbtc_btc_ratio'].max():.4f}]")
    log.info(f"  PT price: [{result['pt_price'].min():.4f}, {result['pt_price'].max():.4f}]")
    log.info(f"  Implied APY: [{result['implied_apy'].min()*100:.1f}%, {result['implied_apy'].max()*100:.1f}%]")
    return result


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    log.info("=" * 60)
    log.info("BTC PT (LBTC) — Data Pipeline")
    log.info("⚠  LBTC/BTC ratio and PT prices are synthetic")
    log.info("=" * 60)

    btc = fetch_btc_price()
    funding = fetch_btc_funding()
    babylon_apy = synthesize_babylon_apy()
    lbtc_ratio = synthesize_lbtc_ratio(btc)
    hours = pd.date_range(START_DT, END_DT, freq="h", tz=timezone.utc)
    pt_price = synthesize_lbtc_pt_price(btc["btc_price"].values, lbtc_ratio.values, hours)
    borrow_path = copy_borrow_rate()
    merge_and_save(btc, lbtc_ratio, pt_price, babylon_apy, funding, borrow_path)

    log.info(f"\n  Files in {DATA_DIR}/:")
    for f in sorted(os.listdir(DATA_DIR)):
        sz = os.path.getsize(os.path.join(DATA_DIR, f))
        log.info(f"    {f}: {sz/1024:.0f} KB")


if __name__ == "__main__":
    main()
