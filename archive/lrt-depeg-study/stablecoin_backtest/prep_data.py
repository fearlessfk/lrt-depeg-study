"""
稳定币 PT（sUSDe）— 数据清洗与脱锚事件识别

功能：
  1. 加载 susde_prices_hourly.csv，数据清洗
  2. 计算 PT Implied APY（校验 fetch_data 已算的）
  3. 自动扫描脱锚事件（3 条件）
  4. 输出 susde_depeg_events.csv
"""

import logging, os
from datetime import datetime, timedelta, timezone
import pandas as pd
import numpy as np

log = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "stablecoin_backtest", "data")
RESULT_DIR = os.path.join(BASE_DIR, "stablecoin_backtest", "results")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(RESULT_DIR, exist_ok=True)

# 脱锚检测阈值
USDE_DEVIATION_THRESHOLD = 0.01        # 1% 偏离
USDE_DEVIATION_MIN_HOURS = 1           # 持续至少 1 小时（对齐小时级数据）
APY_CHANGE_THRESHOLD = 0.50            # Implied APY 单日变动 > 50%
APY_CHANGE_WINDOW = 24                 # 窗口小时数
MERGE_GAP_HOURS = 6                    # 6 小时内的事件合并为一个


def load_and_clean() -> pd.DataFrame:
    """加载数据、清洗、计算衍生字段"""
    path = os.path.join(DATA_DIR, "susde_prices_hourly.csv")
    df = pd.read_csv(path, parse_dates=["timestamp"])
    log.info(f"Loaded {len(df)} rows from {path}")

    # 1. 排序
    df = df.sort_values("timestamp").reset_index(drop=True)

    # 2. 缺失值前向填充（≤2h）
    null_count = df["usde_usd_price"].isna().sum()
    if null_count > 0:
        log.warning(f"  {null_count} null usde prices, forward-filling...")
    df["usde_usd_price"] = df["usde_usd_price"].ffill(limit=2)
    df["pt_price"] = df["pt_price"].ffill(limit=2)

    # 3. 剔除单笔闪崩（偏离 > 20% 且立即恢复）
    usde_chg = df["usde_usd_price"].pct_change()
    flash_idx = usde_chg[usde_chg.abs() > 0.20].index
    for idx in flash_idx:
        if idx + 1 < len(df):
            recovery_chg = abs(df["usde_usd_price"].iloc[idx + 1] - df["usde_usd_price"].iloc[idx])
            if recovery_chg < 0.01:
                df.loc[idx, "usde_usd_price"] = df.loc[idx - 1, "usde_usd_price"]
                log.info(f"  Fixed flash crash at {df['timestamp'].iloc[idx]}")

    # 4. 校验 / 重算 Implied APY
    # PT 价格 -> APY = (1/pt - 1) * 365 / days_to_expiry
    df["implied_apy"] = df.apply(
        lambda r: (1.0 / r["pt_price"] - 1.0) * 365.0 / max(r["days_to_expiry"], 1)
        if r["pt_price"] > 0 else 0.0, axis=1
    )
    df["implied_apy"] = np.clip(df["implied_apy"], 0, 2.0)

    # 5. 计算 USDe 偏离百分比
    df["usde_deviation_pct"] = (df["usde_usd_price"] - 1.0) * 100

    log.info(f"  USDe/USD deviation: [{df['usde_deviation_pct'].min():+.2f}%, "
             f"{df['usde_deviation_pct'].max():+.2f}%]")
    log.info(f"  Implied APY: [{df['implied_apy'].min()*100:.1f}%, "
             f"{df['implied_apy'].max()*100:.1f}%] mean={df['implied_apy'].mean()*100:.1f}%")

    return df


def detect_deviation_events(df: pd.DataFrame) -> list[dict]:
    """条件 1：USDe/USD 偏离 > 1%（持续 ≥ 1 小时）"""
    log.info("Detecting USDe depeg events (deviation > 1%%)...")
    deviated = df["usde_deviation_pct"] < -USDE_DEVIATION_THRESHOLD
    # 找到连续偏离区间
    changes = deviated.astype(int).diff().fillna(0)
    starts = np.where(changes == 1)[0]
    ends = np.where(changes == -1)[0]

    events = []
    for s in starts:
        # 找第一个结束点
        possible_ends = ends[ends > s]
        if len(possible_ends) == 0:
            e = len(df) - 1
        else:
            e = possible_ends[0] - 1

        duration = (df["timestamp"].iloc[e] - df["timestamp"].iloc[s]).total_seconds() / 3600
        if duration < USDE_DEVIATION_MIN_HOURS:
            continue

        segment = df.iloc[s:e + 1]
        events.append({
            "event_id": f"DEV-{len(events) + 1:03d}",
            "trigger": "usde_deviation",
            "start_idx": s,
            "end_idx": e,
            "start_time": df["timestamp"].iloc[s],
            "end_time": df["timestamp"].iloc[e],
            "duration_hours": duration,
            "max_deviation_pct": segment["usde_deviation_pct"].min(),
            "min_pt_price": segment["pt_price"].min(),
            "max_implied_apy": segment["implied_apy"].max(),
        })

    log.info(f"  Found {len(events)} USDe deviation events")
    return events


def detect_apy_spike_events(df: pd.DataFrame) -> list[dict]:
    """条件 2：PT Implied APY 单日变动 > 50%（相对前 24h 均值）"""
    log.info("Detecting APY spike events (daily change > 50%%)...")

    # 滚动均值
    df["apy_ma24"] = df["implied_apy"].rolling(window=APY_CHANGE_WINDOW, min_periods=12).mean()
    # APY 变动比率
    df["apy_change_ratio"] = df["implied_apy"] / df["apy_ma24"] - 1.0
    df["apy_change_ratio"] = df["apy_change_ratio"].fillna(0)

    spiked = df["apy_change_ratio"] > APY_CHANGE_THRESHOLD
    changes = spiked.astype(int).diff().fillna(0)
    starts = np.where(changes == 1)[0]
    ends = np.where(changes == -1)[0]

    events = []
    for s in starts:
        possible_ends = ends[ends > s]
        e = possible_ends[0] - 1 if len(possible_ends) > 0 else len(df) - 1
        segment = df.iloc[s:e + 1]

        events.append({
            "event_id": f"APY-{len(events) + 1:03d}",
            "trigger": "apy_spike",
            "start_idx": s,
            "end_idx": e,
            "start_time": df["timestamp"].iloc[s],
            "end_time": df["timestamp"].iloc[e],
            "duration_hours": (df["timestamp"].iloc[e] - df["timestamp"].iloc[s]).total_seconds() / 3600,
            "max_deviation_pct": segment["usde_deviation_pct"].min(),
            "min_pt_price": segment["pt_price"].min(),
            "max_implied_apy": segment["implied_apy"].max(),
        })

    log.info(f"  Found {len(events)} APY spike events")
    return events


def merge_overlapping_events(all_events: list[dict]) -> list[dict]:
    """合并 6 小时内的重叠事件"""
    if not all_events:
        return []

    sorted_ev = sorted(all_events, key=lambda e: e["start_time"])
    merged = [sorted_ev[0]]

    for ev in sorted_ev[1:]:
        last = merged[-1]
        gap = (ev["start_time"] - last["end_time"]).total_seconds() / 3600
        if gap <= MERGE_GAP_HOURS and \
           (abs(ev["start_idx"] - last["end_idx"]) < MERGE_GAP_HOURS):
            # 合并
            last["end_time"] = max(last["end_time"], ev["end_time"])
            last["end_idx"] = max(last["end_idx"], ev["end_idx"])
            last["duration_hours"] = (last["end_time"] - last["start_time"]).total_seconds() / 3600
            last["max_deviation_pct"] = min(last["max_deviation_pct"], ev["max_deviation_pct"])
            last["min_pt_price"] = min(last["min_pt_price"], ev["min_pt_price"])
            last["max_implied_apy"] = max(last["max_implied_apy"], ev["max_implied_apy"])
            last["trigger"] = last["trigger"] + "+" + ev["trigger"]
        else:
            merged.append(ev)

    # 重新编号
    for i, ev in enumerate(merged):
        ev["event_id"] = f"E{i + 1:03d}"

    return merged


def categorize_event(row: dict) -> str:
    """按偏离幅度分类事件类型"""
    deviation = abs(row["max_deviation_pct"])
    if deviation < 1.5:
        return "mild"
    elif deviation < 5:
        return "moderate"
    elif deviation < 20:
        return "severe"
    else:
        return "extreme"


def output_events(events: list[dict]):
    """输出 susde_depeg_events.csv（过滤掉噪音事件）"""
    # 过滤：max_deviation_pct < -0.5%（排除白噪音）
    MIN_MEANINGFUL_DEVIATION = -0.5
    filtered = [ev for ev in events if ev["max_deviation_pct"] <= MIN_MEANINGFUL_DEVIATION]
    log.info(f"  Filtered out {len(events) - len(filtered)} noise events "
             f"(deviation < {MIN_MEANINGFUL_DEVIATION}%)")
    events = filtered
    rows = []
    for ev in events:
        rows.append({
            "event_id": ev["event_id"],
            "date_start": ev["start_time"].strftime("%Y-%m-%d %H:%M"),
            "date_recovery": ev["end_time"].strftime("%Y-%m-%d %H:%M"),
            "duration_hours": round(ev["duration_hours"], 1),
            "max_deviation_pct": round(ev["max_deviation_pct"], 2),
            "min_pt_price": round(ev["min_pt_price"], 6),
            "max_implied_apy_pct": round(ev["max_implied_apy"] * 100, 2),
            "trigger_type": ev["trigger"],
            "severity": categorize_event(ev),
        })

    out_df = pd.DataFrame(rows)
    out_path = os.path.join(DATA_DIR, "susde_depeg_events.csv")
    out_df.to_csv(out_path, index=False)
    log.info(f"  → {out_path}: {len(out_df)} events")

    log.info(f"\n  {'ID':8s} {'Start':20s} {'Duration':10s} {'MaxDev%':8s} {'Trigger':25s}")
    log.info(f"  {'-'*8} {'-'*20} {'-'*10} {'-'*8} {'-'*25}")
    for _, r in out_df.iterrows():
        log.info(f"  {r['event_id']:8s} {r['date_start']:20s} "
                 f"{r['duration_hours']:>6.1f}h  {r['max_deviation_pct']:>+7.2f}%  "
                 f"{r['trigger_type']:25s}")

    return out_df


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    log.info("=" * 60)
    log.info("Stablecoin PT (sUSDe) — Event Detection")
    log.info("=" * 60)

    # Step 1: Load and clean
    df = load_and_clean()

    # Step 2: Detect deviation events
    dev_events = detect_deviation_events(df)

    # Step 3: Detect APY spike events
    apy_events = detect_apy_spike_events(df)

    # Step 4: Merge overlapping
    all_raw = dev_events + apy_events
    merged = merge_overlapping_events(all_raw)
    log.info(f"\n  Raw events: {len(all_raw)}, Merged: {len(merged)}")

    # Step 5: Output
    output_events(merged)

    log.info(f"\n  Data files in {DATA_DIR}/:")
    for f in sorted(os.listdir(DATA_DIR)):
        if f.endswith(".csv"):
            sz = os.path.getsize(os.path.join(DATA_DIR, f))
            log.info(f"    {f}: {sz/1024:.0f} KB")


if __name__ == "__main__":
    main()
