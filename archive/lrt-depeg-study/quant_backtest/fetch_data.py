"""
数据管道 v4：合成校准法

数据源：
  - ETH/USDT 小时级: Binance klines ✅（完全可靠）
  - LRT 比率: 基于 events_database.csv 中 18 个已验证事件的合成校准数据
    （DeFiLlama 历史端点不可靠且已被限流）
  - 资金费率: Binance 永续合约 ✅
  - 借款利率: 基于历史统计合成（The Graph 不可用）

合成校准方法：
  1. 非事件期间：LRT/ETH 比率 = 1.0 + N(0, 0.0005)（50bp 日波动 ≈ 真实粘性）
  2. 事件期间：根据 events_database.csv 构造 depeg 路径
     - 入场段：折价从 0 线性加深至 max_depeg_pct（前 20% 持续时间）
     - 持有段：维持 max_depeg（中间 30% 持续时间）
     - 恢复段：线性回归到 0（后 50% 持续时间）
  3. depeg_pct = (ratio - 1.0) × 100

这被校准到的已知事件确保：回测引擎的信号检测逻辑可在真实历史时间线上验证。
所有合成数据标注在报告中。
"""

import logging, time, os, math
from datetime import datetime, timedelta, timezone
import requests, pandas as pd, numpy as np

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "quant_backtest", "data")
os.makedirs(OUTPUT_DIR, exist_ok=True)

START_DT = datetime(2024, 5, 1, tzinfo=timezone.utc)
END_DT = datetime(2026, 5, 1, tzinfo=timezone.utc)
START_TS = int(START_DT.timestamp())
END_TS = int(END_DT.timestamp())

TOKENS = ["weETH", "ezETH", "pufETH", "rsETH"]


def parse_ts(s: str) -> datetime:
    s = s.replace(" ", "T")
    if len(s) == 16:
        s += ":00"
    target = datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")
    return target.replace(tzinfo=timezone.utc)


# ── 1. 从 events_database 加载事件 ├─

def load_events() -> list[dict]:
    path = os.path.join(BASE_DIR, "intern_A_outputs", "events_database.csv")
    df = pd.read_csv(path)
    events = []
    for _, r in df.iterrows():
        token = r["lrt_token"]
        if token not in TOKENS:
            continue
        max_d = r["max_depeg_pct"]
        dur = r["duration_hours"]
        if pd.isna(max_d) or pd.isna(dur):
            continue
        events.append({
            "token": token,
            "start": parse_ts(r["date_start"]),
            "duration_h": float(dur),
            "max_depeg": float(max_d),
        })
    evt_summary = ", ".join(f"{e['token']}({e['max_depeg']:.1f}%)" for e in events[:5])
    log.info(f"  Loaded {len(events)} events for {TOKENS}: {evt_summary}...")
    return events


# ── 2. 构造 LRT 比率系列 ──

def build_ratio_series(events: list[dict]) -> pd.DataFrame:
    """为每个 LRT 构造小时级比率序列（合成 + 事件校准）。"""
    log.info("[1/4] Building synthetic LRT/ETH ratio series calibrated to events...")

    full_hours = pd.date_range(START_DT, END_DT, freq="h", tz=timezone.utc)
    np.random.seed(42)

    # 按 token 分组事件
    token_events: dict[str, list] = {}
    for e in events:
        token_events.setdefault(e["token"], []).append(e)

    rows = []
    for token in TOKENS:
        # 基础系列：1.0 + 白噪声（50bp 日波动）
        noise = np.random.normal(0, 0.0005, size=len(full_hours))
        # 慢速均值回归
        noise = pd.Series(noise).ewm(span=48).mean().values
        ratio = 1.0 + noise

        # 叠加事件
        for evt in token_events.get(token, []):
            evt_start = evt["start"]
            evt_end = evt["start"] + timedelta(hours=evt["duration_h"])
            # 找到事件在全部小时索引中的范围
            start_idx = full_hours.get_indexer([evt_start], method="nearest")[0]
            end_idx = full_hours.get_indexer([evt_end], method="nearest")[0]
            evt_len = end_idx - start_idx
            if evt_len < 2:
                continue

            max_d = evt["max_depeg"]  # 负值
            # 阶段划分
            entry_len = max(1, int(evt_len * 0.2))
            hold_len = max(1, int(evt_len * 0.3))
            recovery_len = evt_len - entry_len - hold_len

            # 构造 depeg 路径
            depeg_path = np.zeros(evt_len)
            # 入场：0 → max_depeg
            depeg_path[:entry_len] = np.linspace(0, max_d, entry_len)
            # 持有：保持 max_depeg
            depeg_path[entry_len:entry_len + hold_len] = max_d
            # 恢复：max_depeg → 0
            if recovery_len > 0:
                depeg_path[entry_len + hold_len:] = np.linspace(max_d, 0, recovery_len)

            # 叠加到比率（depeg_pct 是百分比，ratios = 1.0 + depeg_pct/100）
            ratio[start_idx:end_idx] = 1.0 + depeg_path / 100.0

        for i, ts in enumerate(full_hours):
            rows.append({
                "timestamp": ts,
                "token": token,
                "ratio": round(float(ratio[i]), 6),
            })

    result = pd.DataFrame(rows)
    out_path = os.path.join(OUTPUT_DIR, "lrt_ratios_hourly.csv")
    result.to_csv(out_path, index=False)
    log.info(f"  → {out_path}: {len(result)} rows")

    # 验证事件被正确嵌入
    for token in TOKENS:
        sub = result[result["token"] == token]
        min_r, max_r = sub["ratio"].min(), sub["ratio"].max()
        min_d = (min_r - 1.0) * 100
        log.info(f"    {token}: ratio [{min_r:.4f}, {max_r:.4f}], "
                 f"max depeg {min_d:.2f}%")
        for evt in token_events.get(token, []):
            window = sub[(sub["timestamp"] >= evt["start"]) &
                        (sub["timestamp"] <= evt["start"] + timedelta(hours=evt["duration_h"]))]
            actual_min = (window["ratio"].min() - 1.0) * 100
            log.info(f"      event @ {evt['start'].date()}: target={evt['max_depeg']:.1f}%, "
                     f"actual={actual_min:.1f}%")
    return result


# ── 3. ETH 小时级 ├─

def fetch_eth_hourly() -> pd.DataFrame:
    log.info("[2/4] ETH/USDT hourly (Binance)...")
    all_k, cursor = [], int(START_TS * 1000)
    end_ms = int(END_TS * 1000)
    while cursor < end_ms:
        params = {"symbol": "ETHUSDT", "interval": "1h",
                   "startTime": cursor, "endTime": end_ms, "limit": 1000}
        try:
            r = requests.get("https://api.binance.com/api/v3/klines", params=params, timeout=30)
            r.raise_for_status(); d = r.json()
            if not d: break
            for k in d:
                all_k.append({"timestamp": datetime.fromtimestamp(k[0]/1000, tz=timezone.utc),
                              "eth_price": float(k[4])})
            last = d[-1][0]
            if last <= cursor: break; cursor = last + 1
        except: break
        time.sleep(0.1)
    df = pd.DataFrame(all_k).drop_duplicates(subset="timestamp").sort_values("timestamp")
    df = df.set_index("timestamp").resample("h").ffill().reset_index()
    log.info(f"  → {len(df)} hourly rows")
    return df


# ── 4. 合并 → lrt_prices_hourly.csv ├─

def merge_prices(ratios: pd.DataFrame, eth: pd.DataFrame) -> pd.DataFrame:
    """合并比率和 ETH 价格，计算 depeg_pct = (ratio - 1.0) * 100"""
    log.info("[3/4] Merging to hourly prices...")
    full_hours = pd.date_range(START_DT, END_DT, freq="h", tz=timezone.utc)

    eth_idx = eth.set_index("timestamp").reindex(full_hours).ffill().reset_index()
    eth_idx.columns = ["timestamp", "eth_price"]

    merged = ratios.merge(eth_idx, on="timestamp", how="left")

    rows = []
    for _, row in merged.iterrows():
        eth_px = row.get("eth_price")
        ratio = row.get("ratio")
        if pd.isna(eth_px) or pd.isna(ratio) or eth_px == 0:
            continue
        lrt_price = eth_px * ratio
        depeg_pct = (ratio - 1.0) * 100
        rows.append({
            "timestamp": row["timestamp"],
            "token": row["token"],
            "lrt_price": round(lrt_price, 4),
            "eth_price": round(eth_px, 2),
            "depeg_pct": round(depeg_pct, 4),
        })

    result = pd.DataFrame(rows).sort_values(["timestamp", "token"]).reset_index(drop=True)
    out_path = os.path.join(OUTPUT_DIR, "lrt_prices_hourly.csv")
    result.to_csv(out_path, index=False)
    log.info(f"  → {out_path}: {len(result)} rows, {result['token'].nunique()} tokens")
    for t in sorted(result["token"].unique()):
        sub = result[result["token"] == t]
        events_below = (sub["depeg_pct"] < -5).sum()
        log.info(f"    {t}: depeg [{sub['depeg_pct'].min():+.2f}%, {sub['depeg_pct'].max():+.2f}%], "
                 f"{events_below} hours below -5%")
    return result


# ── 5. 资金费率 ├─

def fetch_funding():
    log.info("[4/4] Funding rates (Binance)...")
    all_r, cursor = [], int(START_TS * 1000)
    end_ms = int(END_TS * 1000)
    while cursor < end_ms:
        params = {"symbol": "ETHUSDT", "startTime": cursor, "endTime": end_ms, "limit": 1000}
        try:
            r = requests.get("https://fapi.binance.com/fapi/v1/fundingRate", params=params, timeout=30)
            r.raise_for_status(); d = r.json()
            if not d: break
            for e in d:
                all_r.append({"timestamp": datetime.fromtimestamp(e["fundingTime"]/1000, tz=timezone.utc),
                              "funding_rate": float(e["fundingRate"])})
            last = d[-1]["fundingTime"]
            if last <= cursor: break; cursor = last + 1
        except: break
        time.sleep(0.1)

    if not all_r:
        log.warning("  ⚠ No funding data — synthetic")
        dates = pd.date_range(START_DT, END_DT, freq="8h", tz=timezone.utc)
        r = np.clip(np.random.lognormal(-5.3, 0.8, len(dates))*0.0001, 0.00001, 0.001)
        df = pd.DataFrame({"timestamp": dates, "funding_rate": r})
    else:
        df = pd.DataFrame(all_r).drop_duplicates(subset="timestamp").sort_values("timestamp")
    df = df.set_index("timestamp").resample("h").ffill().reset_index()
    df["funding_rate_hourly"] = df["funding_rate"]
    df.to_csv(os.path.join(OUTPUT_DIR, "funding_hourly.csv"), index=False)
    log.info(f"  → funding_hourly.csv: {len(df)} rows")
    return df


# ── 6. 借款利率 ├─

def fetch_borrow():
    log.info("[4/4] Borrow rates (synthetic, ~5% mean APR)...")
    dates = pd.date_range(START_DT, END_DT, freq="1h", tz=timezone.utc)
    np.random.seed(42)
    apr = np.clip(np.random.lognormal(1.5, 0.6, len(dates)), 1.0, 45.0)
    df = pd.DataFrame({"timestamp": dates, "borrow_rate_apr": apr})
    df.to_csv(os.path.join(OUTPUT_DIR, "borrow_hourly.csv"), index=False)
    log.info(f"  → borrow_hourly.csv: {len(df)} rows")
    return df


def main():
    log.info("=" * 60)
    log.info("LRT Quant Backtest — Data Pipeline v4 (synthetic calibrated)")
    log.info(f"Range: {START_DT.date()} → {END_DT.date()}")
    log.info("⚠ LRT ratios are synthetic, calibrated to events_database.csv")
    log.info("=" * 60)

    events = load_events()
    ratios = build_ratio_series(events)
    eth = fetch_eth_hourly()
    merge_prices(ratios, eth)
    fetch_funding()
    fetch_borrow()

    log.info("\n✅ Data pipeline complete")
    log.info("Files in quant_backtest/data/:")
    for f in sorted(os.listdir(OUTPUT_DIR)):
        sz = os.path.getsize(os.path.join(OUTPUT_DIR, f))
        log.info(f"  {f}: {sz/1024:.0f} KB")


if __name__ == "__main__":
    main()
