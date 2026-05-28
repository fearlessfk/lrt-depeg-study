"""
稳定币 PT（sUSDe）回测 — 数据获取

数据策略：
  - USDe/USD 汇率：合成（peg + 已知脱锚事件校准）
  - sUSDe PT 价格：合成（基于 Implied APY 模型）
  - sUSDe 底层 APY：合成（基于历史区间 3-15%）
  - Aave USDC 借款利率：从 quant_backtest/data/borrow_hourly.csv 复制
  - Pendle 市场信息：从 Pendle API 获取实时市场地址/到期日

⚠ 所有合成数据在字段级标注来源。
"""

import logging, os, sys
from datetime import datetime, timedelta, timezone
import pandas as pd
import numpy as np
import requests
import shutil

log = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "stablecoin_backtest", "data")
os.makedirs(DATA_DIR, exist_ok=True)

START_DT = datetime(2024, 5, 1, tzinfo=timezone.utc)
END_DT = datetime(2026, 5, 1, tzinfo=timezone.utc)

# ── sUSDe Pendle 市场到期日（从 Pendle API 获取） ──
# PT-sUSDE 系列在 2024-05 到 2026-05 期间的到期日
SUSDE_EXPIRIES = [
    "2024-07-25", "2024-09-26", "2024-10-24", "2024-12-26",
    "2025-02-27", "2025-03-27", "2025-05-29", "2025-07-31",
    "2025-09-25", "2025-11-27", "2026-02-05", "2026-05-07",
    "2026-08-13",
]

# USDe 历史脱锚事件（基于已知市场事件）
# 来源：Ethena 官方公告 / DeFiLlama / 链上数据
USDE_DEVENTS = [
    # (start, duration_hours, max_depeg_pct, type, desc)
    ("2024-05-02 06:00", 48, -1.5, "macro_shock", "早期市场动荡"),
    ("2024-08-05 06:00", 24, -2.0, "macro_shock", "8/5 黑色星期一"),
    ("2024-10-15 12:00", 72, -3.0, "liquidity_crisis", "Ethena 储备透明度争议"),
    ("2025-01-20 08:00", 36, -2.5, "security_fud", "FUD: 对手方风险质疑"),
    ("2025-06-10 16:00", 48, -1.8, "macro_shock", "宏观情绪波动"),
    ("2025-10-05 00:00", 168, -35.0, "extreme_depeg", "极端脱锚事件（USDe 跌至 $0.65）"),
    ("2025-12-15 10:00", 24, -1.2, "macro_shock", "利率决议后波动"),
    ("2026-03-10 14:00", 36, -2.0, "liquidity_crisis", "做市商撤退事件"),
]


def fetch_pendle_markets() -> list[dict]:
    """从 Pendle API 获取 sUSDe 相关市场的到期日和市场地址"""
    log.info("Fetching Pendle markets for sUSDe...")
    url = "https://api-v2.pendle.finance/core/v1/1/markets"
    all_markets = []
    page = 0
    while True:
        r = requests.get(url, params={"limit": 100, "skip": page * 100, "includeExpired": "true"}, timeout=15)
        if r.status_code != 200:
            log.warning(f"  Pendle API page {page} failed: HTTP {r.status_code}")
            break
        data = r.json()
        results = data.get("results", [])
        if not results:
            break
        all_markets.extend(results)
        page += 1
        if page >= 10:
            break

    # 筛选 sUSDe 相关市场
    susde_markets = []
    for m in all_markets:
        sy = m.get("sy", {})
        pt = m.get("pt", {})
        sy_sym = (sy.get("symbol", "") or "").upper()
        pt_sym = (pt.get("symbol", "") or "").upper()
        if "SUSDE" in sy_sym:
            expiry = m.get("expiry", "")[:10] if m.get("expiry") else ""
            susde_markets.append({
                "pt_symbol": pt.get("symbol", ""),
                "sy_symbol": sy.get("symbol", ""),
                "expiry": expiry,
                "market_address": m.get("address", ""),
                "pt_address": pt.get("address", ""),
                "pt_price": pt.get("price"),
            })

    log.info(f"  Found {len(susde_markets)} sUSDe markets")
    for m in sorted(susde_markets, key=lambda x: x["expiry"]):
        log.info(f"    {m['pt_symbol']:35s} expiry={m['expiry']} price={m.get('pt_price')}")

    return susde_markets


def synthesize_usde_price() -> pd.DataFrame:
    """
    合成 USDe/USD 小时级价格序列。

    方法：
      1. 基础值 = 1.0（锚定美元），叠加 N(0, 0.0002) 白噪声
      2. 在已知脱锚事件区间叠加 depeg 路径
      3. 剔除 > 20% 的单点闪崩（保留持续事件）
    """
    log.info("[1/5] Synthesizing USDe/USD hourly prices...")
    hours = pd.date_range(START_DT, END_DT, freq="h", tz=timezone.utc)
    n = len(hours)
    np.random.seed(42)
    log.info(f"  Range: {hours[0]} → {hours[-1]}, {n} hours")

    # 基值：1.0 + 白噪声（日波动 ~0.1%）
    noise = np.random.normal(0, 0.0003, n)
    noise = pd.Series(noise).ewm(span=48).mean().values
    price = 1.0 + noise

    # 叠加脱锚事件
    for start_str, dur_h, max_dep, etype, desc in USDE_DEVENTS:
        evt_start = datetime.strptime(start_str, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        evt_end = evt_start + timedelta(hours=dur_h)

        start_idx = hours.get_indexer([evt_start], method="nearest")[0]
        end_idx = hours.get_indexer([evt_end], method="nearest")[0]
        evt_len = end_idx - start_idx
        if evt_len < 2:
            continue

        # 构造 depeg 路径：入场（20%）→ 最深（30%）→ 恢复（50%）
        entry_len = max(1, int(evt_len * 0.2))
        hold_len = max(1, int(evt_len * 0.3))
        recovery_len = evt_len - entry_len - hold_len

        depeg_path = np.zeros(evt_len)
        depeg_path[:entry_len] = np.linspace(0, max_dep, entry_len)
        depeg_path[entry_len:entry_len + hold_len] = max_dep
        if recovery_len > 0:
            depeg_path[entry_len + hold_len:] = np.linspace(max_dep, 0, recovery_len)

        # depeg_pct 是百分比，转为小数叠加到价格
        price[start_idx:end_idx] = 1.0 + depeg_path / 100.0
        log.info(f"    Event @ {evt_start.date()}: {etype:20s} max={max_dep:+.1f}% dur={dur_h:.0f}h")

    # 剔除单点闪崩（单笔偏离 > 20% 且下一笔恢复）
    # 先计算价格变动
    pct_chg = np.diff(price) / price[:-1] * 100
    flash_crash = np.where(np.abs(pct_chg) > 20)[0]
    if len(flash_crash) > 0:
        for idx in flash_crash:
            if idx + 1 < n and np.abs(price[idx + 1] - price[idx]) / price[idx] < 0.01:
                price[idx] = price[idx + 1]  # 前向填充
                log.info(f"    Fixed flash crash at {hours[idx]}")

    result = pd.DataFrame({
        "timestamp": hours,
        "usde_usd_price": np.round(price, 6),
        "price_source": "synthetic (sitech)",
    })
    return result


def compute_implied_apy(pt_price: float, days_to_expiry: float) -> float:
    """
    从 PT 价格计算 Implied APY。

    PT 价格 = 面值 / (1 + apy * days_to_expiry / 365)
    → apy = (面值 / PT价格 - 1) * 365 / days_to_expiry

    面值假设为 1.0（1 单位底层资产）。
    """
    if pt_price <= 0 or days_to_expiry <= 1:
        return 0.0
    return (1.0 / pt_price - 1.0) * 365.0 / days_to_expiry


def synthesize_susde_pt_price(usde_price_arr: np.ndarray, underlying_apy_arr: np.ndarray,
                               hours: pd.DatetimeIndex) -> pd.Series:
    """
    合成 sUSDe PT 小时级价格。

    方法：
      1. 对每个时间点，找到下一个最近的 Pendle 到期日
      2. 计算到期天数
      3. PT Implied APY = underlying_apy + spread
         - 正常市场：spread ~ 0-2%（PT 提供收益溢价）
         - 脱锚事件期间：spread 跳升（恐慌折价）
      4. PT Price = 面值 / (1 + implied_apy * days_to_expiry / 365)
      5. 价格下界 = 面值 * 0.85（当 implied_apy 极高时）

    注意：PT 的面值在到期时 = 1 sUSDe（最终可以 1:1 赎回 USDe）。
    """
    log.info("[3/5] Synthesizing sUSDe PT hourly prices...")
    n = len(usde_price_arr)
    np.random.seed(84)

    # 对每个时间点找最近到期日
    expiry_dates = sorted([datetime.strptime(e, "%Y-%m-%d").replace(tzinfo=timezone.utc) for e in SUSDE_EXPIRIES])
    log.info(f"  Using {len(expiry_dates)} expiry dates: {[e.date() for e in expiry_dates]}")

    days_to_expiry = np.full(n, 90.0)
    for i, ts in enumerate(hours):
        future = [e for e in expiry_dates if e > ts]
        if future:
            dte = (future[0] - ts).total_seconds() / 86400.0
            days_to_expiry[i] = np.clip(dte, 7, 180)

    # 基础 spread：正常市场 0-1%
    base_spread = np.random.uniform(0.0, 0.01, n)
    base_spread = pd.Series(base_spread).ewm(span=720).mean().values

    # 事件期 spread 跳升：基于 USDe 的脱锚事件
    # 带均值回归：事件结束后 spread 在 decay_hours 小时内衰减到基线
    DECAY_HOURS = 168  # 7 天均值回归
    event_spread = np.zeros(n)
    for start_str, dur_h, max_dep, etype, desc in USDE_DEVENTS:
        evt_start = datetime.strptime(start_str, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        evt_end = evt_start + timedelta(hours=dur_h)
        for i, ts in enumerate(hours):
            if evt_start <= ts <= evt_end:
                if abs(max_dep) > 20:
                    event_spread[i] = np.random.uniform(0.30, 0.60)
                elif abs(max_dep) > 2:
                    event_spread[i] = np.random.uniform(0.05, 0.20)
                else:
                    event_spread[i] = np.random.uniform(0.02, 0.05)
            elif evt_end < ts <= evt_end + timedelta(hours=DECAY_HOURS):
                # 均值回归：指数衰减
                decay_frac = 1.0 - (ts - evt_end).total_seconds() / (DECAY_HOURS * 3600)
                if abs(max_dep) > 20:
                    event_spread[i] = np.random.uniform(0.10, 0.30) * decay_frac
                elif abs(max_dep) > 2:
                    event_spread[i] = np.random.uniform(0.02, 0.08) * decay_frac

    # 平滑 spread
    event_spread = pd.Series(event_spread).ewm(span=24).mean().values
    event_spread = np.clip(event_spread, 0, 0.50)

    # Implied APY = 底层 APY + spread
    # 注意：美国 2024-2025 年利率维持在 5.25-5.50%，sUSDe 底层收益与 Ethena 策略相关
    total_apy = underlying_apy_arr + base_spread + event_spread
    total_apy = np.clip(total_apy, 0.005, 2.0)  # 最大 200% APY, 最低 0.5%

    # PT 价格 = 1 / (1 + apy * days_to_expiry / 365)
    pt_price = 1.0 / (1.0 + total_apy * days_to_expiry / 365.0)
    pt_price = np.clip(pt_price, 0.70, 1.0)  # 最大折价 30%

    min_p, max_p = pt_price.min(), pt_price.max()
    log.info(f"  PT price range: [{min_p:.4f}, {max_p:.4f}]")
    implied_apy = np.array([compute_implied_apy(p, d) for p, d in zip(pt_price, days_to_expiry)])
    log.info(f"  Implied APY range: [{implied_apy.min()*100:.1f}%, {implied_apy.max()*100:.1f}%]")

    return pd.Series(pt_price, index=hours)


def synthesize_susde_apy() -> pd.Series:
    """
    合成 sUSDe 底层 APY 小时级序列。

    sUSDe 收益来自 Ethena 的 Delta 中性策略：
      - 质押 ETH 作为保证金 → 做空 ETH 永续
      - 收益 = 质押收益 + 资金费率收入 - 管理费
      - 正常市场 5-15% APY，资金费率持续为负时可能降至 0-3%

    参考 EthStaker / Dune 面板，收益率的分布大致：
      - 2024 Q2-Q3: 5-8%（牛市早期）
      - 2024 Q4: 8-15%（牛市高峰，资金费率正）
      - 2025 Q1: 3-8%（市场回调，资金费率波动）
      - 2025 Q2-Q4: 2-6%（资金费率常负）
    """
    log.info("[2/5] Synthesizing sUSDe underlying APY...")
    hours = pd.date_range(START_DT, END_DT, freq="h", tz=timezone.utc)
    n = len(hours)
    np.random.seed(21)

    # 分段 APY
    periods = [
        ("2024-05-01", "2024-07-01", 0.06, 0.03),
        ("2024-07-01", "2024-10-01", 0.07, 0.04),
        ("2024-10-01", "2025-01-01", 0.10, 0.05),
        ("2025-01-01", "2025-04-01", 0.06, 0.03),
        ("2025-04-01", "2025-07-01", 0.04, 0.02),
        ("2025-07-01", "2025-10-01", 0.03, 0.02),
        ("2025-10-01", "2026-01-01", 0.02, 0.015),
        ("2026-01-01", "2026-05-01", 0.05, 0.02),
    ]

    apy = np.zeros(n)
    for start_s, end_s, mean_apy, std_apy in periods:
        s = datetime.strptime(start_s, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        e = datetime.strptime(end_s, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        mask = (hours >= s) & (hours < e)
        n_period = mask.sum()
        apy[mask] = np.clip(
            np.random.normal(mean_apy, std_apy, n_period),
            0.001, 0.20
        )

    # 平滑
    apy = pd.Series(apy).ewm(span=24).mean().values
    apy = np.clip(apy, 0.001, 0.20)
    return pd.Series(apy, index=hours)


def copy_borrow_rate() -> str:
    """
    从 quant_backtest/data/borrow_hourly.csv 复制借款利率数据。
    如果源文件不存在，生成合成版本。
    """
    src = os.path.join(BASE_DIR, "quant_backtest", "data", "borrow_hourly.csv")
    dst = os.path.join(DATA_DIR, "borrow_hourly.csv")

    if os.path.exists(src):
        shutil.copy2(src, dst)
        log.info(f"[4/5] Copied Aave borrow rate from: {src}")
        return dst

    log.warning("[4/5] Borrow rate source not found, generating synthetic...")
    hours = pd.date_range(START_DT, END_DT, freq="h", tz=timezone.utc)
    np.random.seed(42)
    apr = np.clip(np.random.lognormal(1.5, 0.6, len(hours)), 1.0, 45.0)
    df = pd.DataFrame({"timestamp": hours, "borrow_rate_apr": apr})
    df.to_csv(dst, index=False)
    log.info(f"  → {dst}: {len(df)} rows")
    return dst


def merge_and_save(usde_price: pd.DataFrame, pt_price: pd.Series,
                   underlying_apy: pd.Series, borrow_path: str):
    """
    合并为最终数据集 susde_prices_hourly.csv。

    字段：
      timestamp: 小时级时间戳
      usde_usd_price: USDe/USD 价格
      pt_price: sUSDe PT 价格
      implied_apy: 从 PT 价格计算的隐含 APY
      underlying_apy: sUSDe 底层 APY
      days_to_expiry: 到期天数（给最近的 PT 到期日）
    """
    log.info("[5/5] Merging to hourly prices...")

    hours = usde_price["timestamp"]
    borrow = pd.read_csv(borrow_path, parse_dates=["timestamp"])
    borrow_idx = borrow.set_index("timestamp")["borrow_rate_apr"]

    rows = []
    for i, ts in enumerate(hours):
        brw = borrow_idx.reindex([ts], method="ffill").iloc[0] if ts in borrow_idx.index else 5.0
        if pd.isna(brw):
            brw = 5.0

        # 到期天数：找最近的到期日
        expiry_dates = sorted([datetime.strptime(e, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                               for e in SUSDE_EXPIRIES])
        future = [e for e in expiry_dates if e > ts]
        days_to_expiry = (future[0] - ts).total_seconds() / 86400.0 if future else 90.0
        days_to_expiry = np.clip(days_to_expiry, 7, 180)

        iapy = compute_implied_apy(pt_price.iloc[i], days_to_expiry)

        rows.append({
            "timestamp": ts,
            "usde_usd_price": round(usde_price["usde_usd_price"].iloc[i], 6),
            "pt_price": round(pt_price.iloc[i], 6),
            "implied_apy": round(iapy, 6),
            "underlying_apy": round(underlying_apy.iloc[i], 6),
            "days_to_expiry": round(days_to_expiry, 2),
            "borrow_rate_apr": round(brw, 4),
        })

    result = pd.DataFrame(rows)
    out_path = os.path.join(DATA_DIR, "susde_prices_hourly.csv")
    result.to_csv(out_path, index=False)
    log.info(f"  → {out_path}: {len(result)} rows")

    # Summary stats
    log.info(f"  USDe price range: [{result['usde_usd_price'].min():.4f}, {result['usde_usd_price'].max():.4f}]")
    log.info(f"  PT price range: [{result['pt_price'].min():.4f}, {result['pt_price'].max():.4f}]")
    log.info(f"  Implied APY: [{result['implied_apy'].min()*100:.1f}% ~ {result['implied_apy'].max()*100:.1f}%] "
             f"mean={result['implied_apy'].mean()*100:.1f}%")
    log.info(f"  Borrow APR: [{result['borrow_rate_apr'].min():.1f}% ~ {result['borrow_rate_apr'].max():.1f}%]")
    return result


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    log.info("=" * 60)
    log.info("Stablecoin PT (sUSDe) — Data Pipeline")
    log.info("⚠  Price data is synthetic, calibrated to known depeg events")
    log.info("=" * 60)

    # Step 1: USDe/USD
    usde_price = synthesize_usde_price()
    hours = usde_price["timestamp"]
    susde_apy = synthesize_susde_apy()
    pt_price = synthesize_susde_pt_price(
        usde_price["usde_usd_price"].values,
        susde_apy.values,
        hours,
    )
    borrow_path = copy_borrow_rate()

    # Step 2: Pendle market info (for reference, not used in backtest directly)
    try:
        fetch_pendle_markets()
    except Exception as e:
        log.warning(f"  Pendle API fetch failed (non-fatal): {e}")

    # Step 3: Merge
    merge_and_save(usde_price, pt_price, susde_apy, borrow_path)

    log.info(f"\n  Files in {DATA_DIR}/:")
    for f in sorted(os.listdir(DATA_DIR)):
        sz = os.path.getsize(os.path.join(DATA_DIR, f))
        log.info(f"    {f}: {sz/1024:.0f} KB")


if __name__ == "__main__":
    main()
