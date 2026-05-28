"""
Pendle PT/YT 历史 APR 数据采集
尝试从 Pendle API 和 The Graph 子图获取 LRT 系 PT 的历史价格 / APR
"""

import requests
import json
import logging
import pandas as pd
from datetime import datetime, timezone
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

OUTPUT_DIR = Path(__file__).parent.parent / "intern_A_outputs"

# ── Pendle API V2 ──────────────────────────────────────
PENDLE_BASE = "https://api-v2.pendle.finance"

# LRT 代币地址（Ethereum mainnet）
LRT_TOKENS = {
    "weETH": "0xCd5fE23C85820F7B72D0926FC9b05b43E359b7ee",
    "ezETH": "0xbf5495Efe5DB9ce00f80364C8B423567e58d2110",
    "pufETH": "0xD9A442856C234a39a81a089C06451EBAa4306a72",
    "rsETH": "0xA1290d69c65A6Fe4DF752f95823fae25cB99e5A7",
    "rswETH": "0xFAe103DC9cf190eD75350761e95403b7b8aFa6c0",
    "mETH": "0x9f0c013016e8656bc256f948cd4b79ab25c7b94d",
}


def search_pendle_markets():
    """搜索 Pendle 上与 LRT 相关的市场（包括已过期）"""
    lrt_addrs_lower = {k: v.lower() for k, v in LRT_TOKENS.items()}
    found = []

    for page in range(0, 5):  # 最多 5 页
        try:
            r = requests.get(
                f"{PENDLE_BASE}/core/v1/1/markets",
                params={"limit": 500, "skip": page * 500, "includeExpired": "true"},
                timeout=15,
            )
            if r.status_code != 200:
                break
            data = r.json()
            results = data.get("results", [])
            if not results:
                break

            for m in results:
                sy = m.get("sy", {})
                sy_addr = sy.get("address", "").lower()
                # SY = 底层资产，如果 SY 地址匹配 LRT 地址 → 这个市场是该 LRT 的 PT/YT 市场
                for name, addr in lrt_addrs_lower.items():
                    if addr in sy_addr:
                        expiry = m.get("expiry", "")[:10]
                        pt_sym = m.get("pt", {}).get("symbol", "")
                        yt_sym = m.get("yt", {}).get("symbol", "")
                        pt_addr = m.get("pt", {}).get("address", "")
                        found.append({
                            "lrt_token": name,
                            "market_symbol": m.get("symbol", ""),
                            "market_address": m.get("address", ""),
                            "expiry": expiry,
                            "pt_symbol": pt_sym,
                            "pt_address": pt_addr,
                            "yt_symbol": yt_sym,
                            "yt_address": m.get("yt", {}).get("address", ""),
                        })
                        log.info(f"  ✓ {name} → {pt_sym} (exp {expiry})")
        except Exception as e:
            log.error(f"Page {page}: {e}")

    return found


def get_pt_historical_prices(pt_address: str, days: int = 730):
    """通过 CoinGecko 获取 PT token 的历史价格（如果 CG 收录了）"""
    if not pt_address:
        return None
    try:
        # CoinGecko 通过合约地址找币
        url = f"https://api.coingecko.com/api/v3/coins/ethereum/contract/{pt_address}"
        r = requests.get(url, timeout=15)
        if r.status_code != 200:
            return None
        data = r.json()
        cg_id = data.get("id")
        if not cg_id:
            return None

        # 获取历史 OHLC
        vs_currency = "eth"
        url2 = f"https://api.coingecko.com/api/v3/coins/{cg_id}/ohlc"
        params2 = {"vs_currency": vs_currency, "days": days}
        r2 = requests.get(url2, timeout=15)
        if r2.status_code != 200:
            return None
        ohlc = r2.json()
        # ohlc = [[timestamp_ms, open, high, low, close], ...]
        df = pd.DataFrame(ohlc, columns=["timestamp", "open", "high", "low", "close"])
        df["date"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
        return df
    except Exception as e:
        log.warning(f"CoinGecko PT price failed: {e}")
        return None


def try_subgraph_query():
    """尝试 Pendle 子图查询（The Graph 去中心化网络）"""
    # Pendle V2 subgraph endpoint
    subgraph_url = (
        "https://gateway-arbitrum.network.thegraph.com/api/"
        "deployments/id/QmbWVQQSX7NRzSKy4oD8nW6KWVohMrFLXLCsFGjmAwN2s"
    )
    # 这个 subgraph URL 可能已经过时，需要最新的
    log.info("尝试 Pendle subgraph 查询...")

    # 查询最近的市场
    query = """
    {
      markets(first: 100, orderBy: createdAt, orderDirection: desc) {
        id
        address
        totalValueLocked
        pt {
          id
          symbol
          name
        }
        yt {
          id
          symbol
          name
        }
        createdAt
        expiry
      }
    }
    """
    try:
        r = requests.post(subgraph_url, json={"query": query}, timeout=15)
        if r.status_code == 200:
            data = r.json()
            return data
        else:
            log.warning(f"Subgraph HTTP {r.status_code}")
            return None
    except Exception as e:
        log.warning(f"Subgraph failed: {e}")
        return None


def fetch_pendle_history_v2():
    """Pendle V2 API — 历史数据端点探索"""
    endpoints = [
        "/core/v2/1/markets",
        "/core/v2/1/historical",
        "/core/v2/1/pools",
    ]
    for ep in endpoints:
        try:
            r = requests.get(f"{PENDLE_BASE}{ep}", params={"limit": 5}, timeout=10)
            log.info(f"  {ep}: HTTP {r.status_code}")
            if r.status_code == 200:
                data = r.json()
                log.info(f"    keys: {list(data.keys())[:5]}")
        except Exception as e:
            log.warning(f"  {ep}: {e}")


def main():
    log.info("=" * 50)
    log.info("Pendle PT/YT 历史数据采集")
    log.info("=" * 50)

    # Step 1: 搜索 LRT 相关市场
    log.info("\n[1/3] 搜索 Pendle 上 LRT 系市场...")
    markets = search_pendle_markets()
    if markets:
        df_m = pd.DataFrame(markets)
        print(df_m.to_string(index=False))
        df_m.to_csv(OUTPUT_DIR / "pendle_lrt_markets.csv", index=False)
        log.info(f"  找到 {len(markets)} 个 LRT 系市场")

        # Step 2: 尝试获取 PT 历史价格
        log.info("\n[2/3] 尝试获取 PT 历史价格（CoinGecko）...")
        for m in markets:
            if m.get("pt_address"):
                df_hist = get_pt_historical_prices(m["pt_address"])
                if df_hist is not None and len(df_hist) > 0:
                    fname = f"pt_{m['lrt_token']}_{m['expiry']}.csv"
                    df_hist.to_csv(OUTPUT_DIR / fname, index=False)
                    log.info(f"  {fname}: {len(df_hist)} 行历史数据")
                else:
                    log.info(f"  {m['pt_symbol']}: CoinGecko 未收录或免费 API 无历史")
    else:
        log.info("  未找到 LRT 系市场（可能已全量过期，Pendle API 未索引历史）")

    # Step 3: 尝试子图
    log.info("\n[3/3] 尝试 Pendle Subgraph 查询...")
    sg = try_subgraph_query()
    if sg and "data" in sg:
        markets2 = sg["data"].get("markets", [])
        log.info(f"  子图返回 {len(markets2)} 个市场")
        # 过滤 LRT 相关的
        for m in markets2:
            pt_sym = m.get("pt", {}).get("symbol", "")
            if any(x in pt_sym.upper() for x in ["WEETH", "EZETH", "PUFETH", "RSETH", "RSWETH", "EETH"]):
                log.info(f"  LRT market: {pt_sym}")
    else:
        log.info("  子图查询失败（subgraph URL 可能已过时）")

    log.info("\n✅ 完成")


if __name__ == "__main__":
    main()
