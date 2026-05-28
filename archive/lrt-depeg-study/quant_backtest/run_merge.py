"""
合并 lrt_ratios_hourly.csv + Binance ETH 小时价 → lrt_prices_hourly.csv
"""
import logging, os, requests, time
from datetime import datetime, timezone
import pandas as pd
import numpy as np

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

BASE = os.path.dirname(os.path.dirname(__file__))
DATA = os.path.join(BASE, "quant_backtest", "data")
START_DT = datetime(2024, 5, 1, tzinfo=timezone.utc)
END_DT = datetime(2026, 5, 1, tzinfo=timezone.utc)

# 1. 加载合成比率
log.info("Loading ratios...")
ratios = pd.read_csv(os.path.join(DATA, "lrt_ratios_hourly.csv"), parse_dates=["timestamp"])
log.info(f"  {len(ratios)} rows, tokens: {ratios['token'].nunique()}")

# 2. 拉取 Binance ETH 小时价
log.info("Fetching ETH/USDT hourly from Binance...")
start_ms = int(START_DT.timestamp() * 1000)
end_ms = int(END_DT.timestamp() * 1000)
klines = []
cursor = start_ms
while cursor < end_ms:
    r = requests.get("https://api.binance.com/api/v3/klines", params={
        "symbol": "ETHUSDT", "interval": "1h",
        "startTime": cursor, "endTime": end_ms, "limit": 1000
    }, timeout=30)
    r.raise_for_status()
    d = r.json()
    if not d:
        break
    for k in d:
        klines.append({
            "timestamp": datetime.fromtimestamp(k[0] / 1000, tz=timezone.utc),
            "eth_price": float(k[4]),
        })
    last = d[-1][0]
    if last <= cursor:
        break
    cursor = last + 1
    time.sleep(0.1)

eth = pd.DataFrame(klines).drop_duplicates(subset="timestamp").sort_values("timestamp")
log.info(f"  Got {len(eth)} ETH hourly rows")

# 3. 合并
log.info("Merging...")
full_hours = pd.date_range(START_DT, END_DT, freq="h", tz=timezone.utc)
eth_idx = eth.set_index("timestamp").reindex(full_hours).ffill().reset_index()
eth_idx.columns = ["timestamp", "eth_price"]

merged = ratios.merge(eth_idx, on="timestamp", how="left")
merged["lrt_price"] = (merged["eth_price"] * merged["ratio"]).round(4)
merged["depeg_pct"] = ((merged["ratio"] - 1.0) * 100).round(4)
merged["eth_price"] = merged["eth_price"].round(2)

result = merged[["timestamp", "token", "lrt_price", "eth_price", "depeg_pct"]].copy()
result = result.sort_values(["timestamp", "token"]).reset_index(drop=True)

out = os.path.join(DATA, "lrt_prices_hourly.csv")
result.to_csv(out, index=False)
log.info(f"  → {out}: {len(result)} rows")

# 4. 验证 depeg 范围
log.info("\nDepeg validation:")
for t in sorted(result["token"].unique()):
    sub = result[result["token"] == t]
    log.info(f"  {t}: depeg [{sub['depeg_pct'].min():+.2f}%, {sub['depeg_pct'].max():+.2f}%]")

log.info("\nDone.")
