"""
LRT Depeg 事件库 — 数据采集脚本
基于 DeFiLlama API 采集 LRT 历史价格并检测 depeg 事件
"""

import requests
import pandas as pd
import numpy as np
import time
import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ── 配置 ────────────────────────────────────────────────
BASE_URL = "https://coins.llama.fi"
ETH_REF = "coingecko:ethereum"

TOKENS: Dict[str, str] = {
    "weETH": "ethereum:0xCd5fE23C85820F7B72D0926FC9b05b43E359b7ee",
    "ezETH": "ethereum:0xbf5495Efe5DB9ce00f80364C8B423567e58d2110",
    "pufETH": "ethereum:0xD9A442856C234a39a81a089C06451EBAa4306a72",
    "rsETH": "ethereum:0xA1290d69c65A6Fe4DF752f95823fae25cB99e5A7",
    "rswETH": "ethereum:0xFAe103DC9cf190eD75350761e95403b7b8aFa6c0",
    "mETH": "ethereum:0x9f0c013016e8656bc256f948cd4b79ab25c7b94d",
}

TIME_START = datetime(2024, 5, 1, tzinfo=timezone.utc)
TIME_END = datetime(2026, 5, 1, tzinfo=timezone.utc)
INTERVAL_HOURS = 24  # daily snapshots for first pass

OUTPUT_DIR = Path(__file__).parent.parent / "intern_A_outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ── API 调用 ─────────────────────────────────────────────
def fetch_prices(timestamp: int, tokens: Dict[str, str]) -> Optional[Dict]:
    """Query DeFiLlama for prices at a specific timestamp."""
    addresses = [ETH_REF] + list(tokens.values())
    addresses_str = ",".join(addresses)
    url = f"{BASE_URL}/prices/historical/{timestamp}/{addresses_str}"
    try:
        resp = requests.get(url, timeout=15)
        if resp.status_code != 200:
            log.warning(f"HTTP {resp.status_code} @ {timestamp}")
            return None
        data = resp.json()
        return data.get("coins", {})
    except Exception as e:
        log.error(f"Request failed @ {timestamp}: {e}")
        return None


def batch_fetch_prices(
    timestamps: List[int], tokens: Dict[str, str], delay: float = 0.15
) -> pd.DataFrame:
    """Fetch prices at multiple timestamps and return a DataFrame."""
    rows = []
    total = len(timestamps)
    for i, ts in enumerate(timestamps):
        coins = fetch_prices(ts, tokens)
        if coins is None:
            continue

        # Extract ETH price
        eth_coin = coins.get(ETH_REF)
        eth_price = eth_coin["price"] if eth_coin else None
        if eth_price is None:
            continue

        row = {"timestamp": ts}
        for name, addr in tokens.items():
            coin = coins.get(addr)
            if coin:
                row[f"{name}_usd"] = coin["price"]
                row[f"{name}_ratio"] = coin["price"] / eth_price
            else:
                row[f"{name}_usd"] = None
                row[f"{name}_ratio"] = None

        rows.append(row)

        if (i + 1) % 50 == 0:
            log.info(f"  Progress: {i+1}/{total}")

        time.sleep(delay)

    df = pd.DataFrame(rows)
    df["datetime"] = pd.to_datetime(df["timestamp"], unit="s", utc=True)
    return df.sort_values("timestamp").reset_index(drop=True)


# ── Depeg 检测 ───────────────────────────────────────────
def detect_depeg_events(
    df: pd.DataFrame, threshold: float = 0.015, min_consecutive: int = 2
) -> pd.DataFrame:
    """
    检测 LRT/ETH 比率偏离事件。

    Parameters
    ----------
    df : DataFrame with '_ratio' columns for each token
    threshold : 偏离阈值（默认 1.5%）
    min_consecutive : 最少连续多少采样点算 1 个事件（默认 2 = 4h)

    Returns
    -------
    events DataFrame
    """
    all_events = []
    tokens = [c.replace("_ratio", "") for c in df.columns if c.endswith("_ratio")]

    for token in tokens:
        ratio_col = f"{token}_ratio"
        if ratio_col not in df.columns:
            continue

        # 计算滚动中位数作为"预期"价格基准
        rolling_median = df[ratio_col].rolling(window=15, center=True, min_periods=5).median()

        # 偏离 = (实际 - 预期) / 预期
        deviation = (df[ratio_col] - rolling_median) / rolling_median

        # 标记偏离 > threshold
        is_deviating = deviation.abs() > threshold

        # 合并连续偏离
        groups = (is_deviating != is_deviating.shift()).cumsum()

        for _, group_df in df[is_deviating].groupby(groups):
            if len(group_df) < min_consecutive:
                continue

            start_ts = group_df["timestamp"].iloc[0]
            end_ts = group_df["timestamp"].iloc[-1]
            max_dev = deviation.loc[group_df.index].abs().max()
            mean_dev = deviation.loc[group_df.index].mean()

            start_ratio = group_df[ratio_col].iloc[0]
            min_ratio = group_df[ratio_col].min()
            max_ratio = group_df[ratio_col].max()

            all_events.append(
                {
                    "lrt_token": token,
                    "date_start": datetime.fromtimestamp(start_ts, tz=timezone.utc).strftime(
                        "%Y-%m-%d %H:%M"
                    ),
                    "date_end": datetime.fromtimestamp(end_ts, tz=timezone.utc).strftime(
                        "%Y-%m-%d %H:%M"
                    ),
                    "duration_hours": (end_ts - start_ts) / 3600,
                    "max_deviation_pct": round(max_dev * 100, 2),
                    "mean_deviation_pct": round(mean_dev * 100, 2),
                    "start_ratio": round(start_ratio, 6),
                    "min_ratio": round(min_ratio, 6),
                    "max_ratio": round(max_ratio, 6),
                    "num_samples": len(group_df),
                }
            )

    return pd.DataFrame(all_events).sort_values("date_start").reset_index(drop=True)


# ── 主流程 ───────────────────────────────────────────────
def generate_timestamps() -> List[int]:
    """生成 UTC 时间戳列表（从 TIME_START 到 TIME_END，间隔 INTERVAL_HOURS 小时）。"""
    timestamps = []
    current = TIME_START
    while current < TIME_END:
        timestamps.append(int(current.timestamp()))
        current += timedelta(hours=INTERVAL_HOURS)
    return timestamps


def main():
    log.info("=" * 50)
    log.info("LRT Depeg 事件数据采集")
    log.info(f"时间范围: {TIME_START.date()} → {TIME_END.date()}")
    log.info(f"采样间隔: {INTERVAL_HOURS}h")
    log.info(f"跟踪代币: {', '.join(TOKENS.keys())}")
    log.info("=" * 50)

    # Step 1: 生成时间戳
    timestamps = generate_timestamps()
    log.info(f"生成 {len(timestamps)} 个采样点")

    # Step 2: 获取价格数据
    log.info("开始数据采集（这可能需要几分钟）...")
    df_prices = batch_fetch_prices(timestamps, TOKENS)

    # 保存原始数据
    csv_path = OUTPUT_DIR / "raw_prices.csv"
    df_prices.to_csv(csv_path, index=False)
    log.info(f"原始价格数据已保存: {csv_path}")
    log.info(f"共 {len(df_prices)} 行, {len(df_prices.columns)} 列")

    # 输出统计摘要
    ratio_cols = [c for c in df_prices.columns if c.endswith("_ratio")]
    if ratio_cols:
        log.info("\nLRT/ETH 比率统计:")
        log.info(df_prices[ratio_cols].describe().to_string())

    # Step 3: 检测 depeg 事件
    log.info("\n开始 depeg 事件检测...")
    df_events = detect_depeg_events(df_prices)

    if len(df_events) > 0:
        log.info(f"检测到 {len(df_events)} 个潜在 depeg 事件")

        events_csv = OUTPUT_DIR / "detected_events_raw.csv"
        df_events.to_csv(events_csv, index=False)
        log.info(f"检测结果已保存: {events_csv}")

        # 按 token 分布
        log.info("\n按代币分布:")
        print(df_events["lrt_token"].value_counts().to_string())
    else:
        log.info("未检测到 depeg 事件（可能需要调整阈值）")

    log.info("\n✅ 数据采集完成")


if __name__ == "__main__":
    main()
