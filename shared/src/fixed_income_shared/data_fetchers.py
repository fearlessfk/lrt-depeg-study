"""Unified data fetching clients for market data sources.

Consolidates patterns from:
  - archive/btc_backtest/fetch_data.py     (Binance BTC price + funding)
  - archive/stablecoin_backtest/fetch_data.py (Pendle API, synthetic data fallback)
  - archive/quant_backtest/fetch_data.py    (Binance ETH, funding, borrow)
  - archive/scripts/pendle_data.py          (Pendle market search)
  - archive/scripts/collect_data.py          (DeFiLlama price API)
  - archive/scripts/build_database.py       (Deribit IV, CoinGecko)
"""

import time
from datetime import datetime, timedelta
from typing import Optional

import pandas as pd
import requests

from .logging_setup import setup_logging

log = setup_logging(__name__)


class BinanceFetcher:
    """Binance REST API client for spot and futures data."""

    BASE_SPOT = "https://api.binance.com"
    BASE_FUTURES = "https://fapi.binance.com"

    def fetch_klines(self, symbol: str, interval: str = "1h",
                     start: Optional[datetime] = None,
                     end: Optional[datetime] = None) -> pd.DataFrame:
        """Fetch hourly klines. Handles pagination via 500-limit batches.

        Args:
            symbol: Trading pair, e.g. "ETHUSDT"
            interval: "1h", "1d", etc.
            start: Start time (default: 2 years ago)
            end: End time (default: now)

        Returns:
            DataFrame with columns: timestamp, open, high, low, close, volume
        """
        if start is None:
            start = datetime.now() - timedelta(days=730)
        if end is None:
            end = datetime.now()

        url = f"{self.BASE_SPOT}/api/v3/klines"
        start_ms = int(start.timestamp() * 1000)
        end_ms = int(end.timestamp() * 1000)
        limit = 500

        rows = []
        current_start = start_ms
        while current_start < end_ms:
            params = {"symbol": symbol, "interval": interval,
                      "startTime": current_start, "limit": limit}
            try:
                resp = requests.get(url, params=params, timeout=15)
                resp.raise_for_status()
                data = resp.json()
            except requests.RequestException as e:
                log.warning("Binance klines fetch failed at %s: %s", current_start, e)
                break
            if not data:
                break
            rows.extend(data)
            current_start = data[-1][0] + 1
            # Rate limit: ~1200 requests/min, sleep 50ms between calls
            time.sleep(0.05)

        if not rows:
            log.warning("No klines data returned for %s", symbol)
            return pd.DataFrame()

        df = pd.DataFrame(rows, columns=[
            "timestamp", "open", "high", "low", "close", "volume",
            "close_time", "quote_vol", "trades", "taker_buy_vol",
            "taker_buy_quote", "ignore",
        ])
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
        df["close"] = df["close"].astype(float)
        df["open"] = df["open"].astype(float)
        df["high"] = df["high"].astype(float)
        df["low"] = df["low"].astype(float)
        df["volume"] = df["volume"].astype(float)
        df = df[(df["timestamp"] >= pd.Timestamp(start)) &
                (df["timestamp"] <= pd.Timestamp(end))]
        return df[["timestamp", "open", "high", "low", "close", "volume"]].reset_index(drop=True)

    def fetch_funding_rates(self, symbol: str,
                            start: Optional[datetime] = None,
                            end: Optional[datetime] = None) -> pd.DataFrame:
        """Fetch perpetual funding rates from Binance Futures.

        Args:
            symbol: e.g., "ETHUSDT"
            start, end: datetime range

        Returns:
            DataFrame with columns: timestamp, funding_rate
        """
        if start is None:
            start = datetime.now() - timedelta(days=730)
        if end is None:
            end = datetime.now()

        url = f"{self.BASE_FUTURES}/fapi/v1/fundingRate"
        start_ms = int(start.timestamp() * 1000)
        end_ms = int(end.timestamp() * 1000)
        limit = 1000

        rows = []
        current_start = start_ms
        while current_start < end_ms:
            params = {"symbol": symbol, "startTime": current_start, "limit": limit}
            try:
                resp = requests.get(url, params=params, timeout=15)
                resp.raise_for_status()
                data = resp.json()
            except requests.RequestException as e:
                log.warning("Funding rate fetch failed at %s: %s", current_start, e)
                break
            if not data:
                break
            rows.extend(data)
            current_start = data[-1]["fundingTime"] + 1
            time.sleep(0.05)

        if not rows:
            return pd.DataFrame()

        df = pd.DataFrame(rows, columns=["symbol", "fundingTime", "fundingRate"])
        df["timestamp"] = pd.to_datetime(df["fundingTime"], unit="ms")
        df["funding_rate"] = df["fundingRate"].astype(float)
        return df[["timestamp", "funding_rate"]].sort_values("timestamp").reset_index(drop=True)


class PendleFetcher:
    """Pendle API V2 client for market data.

    Note: The free Pendle API v2 only returns currently-active markets.
    Historical market data requires:
      - Pendle Subgraph (The Graph) — URL may be stale
      - Dune Analytics queries
      - CoinGecko (rarely covers PT tokens)
    """

    BASE_URL = "https://api-v2.pendle.finance"

    def search_markets(self, keyword: str = "",
                       chain: int = 1,
                       include_expired: bool = True) -> list[dict]:
        """Search Pendle markets by keyword.

        Args:
            keyword: Token symbol or market name to search
            chain: Chain ID (1 = Ethereum mainnet)
            include_expired: If True, include expired markets

        Returns:
            List of market dicts with keys like: address, name, SY, PT, YT,
            expiry, impliedApy, totalSy, totalPt
        """
        url = f"{self.BASE_URL}/core/v1/{chain}/markets"
        params = {"keyword": keyword}
        if include_expired:
            params["include_expired"] = "true"

        try:
            resp = requests.get(url, params=params, timeout=15)
            resp.raise_for_status()
            return resp.json().get("markets", [])
        except requests.RequestException as e:
            log.warning("Pendle market search failed: %s", e)
            return []


class DefiLlamaFetcher:
    """DeFiLlama price and TVL API client."""

    PRICE_URL = "https://coins.llama.fi"
    PROTOCOL_URL = "https://api.llama.fi/protocol"
    YIELDS_URL = "https://yields.llama.fi"

    def fetch_historical_prices(self, tokens: dict,
                                start: datetime, end: datetime,
                                interval_hours: int = 24) -> pd.DataFrame:
        """Batch fetch historical prices from DeFiLlama.

        Args:
            tokens: dict of {token_address: token_symbol, ...} in
                    "ethereum:0x..." format
            start, end: datetime range
            interval_hours: price sampling interval (default 24h)

        Returns:
            DataFrame with columns: timestamp, token, price
        """
        url = f"{self.PRICE_URL}/prices/historical"
        token_str = ",".join(tokens.keys())
        start_ts = int(start.timestamp())
        end_ts = int(end.timestamp())

        results = []
        current = start_ts
        step = interval_hours * 3600
        max_batch = 500  # max timestamps per request

        while current < end_ts:
            batch_end = min(current + step * max_batch, end_ts)
            params = {"tokens": token_str,
                      "start": current, "end": batch_end}
            try:
                resp = requests.get(url, params=params, timeout=30)
                resp.raise_for_status()
                data = resp.json()
            except requests.RequestException as e:
                log.warning("DeFiLlama fetch failed: %s", e)
                break
            for address, history in data.get("coins", {}).items():
                symbol = tokens.get(address, address)
                for ts_str, price in history.get("prices", {}).items():
                    results.append({
                        "timestamp": pd.Timestamp(int(ts_str), unit="s"),
                        "token": symbol,
                        "price": price,
                    })
            current = batch_end
            time.sleep(0.3)

        if not results:
            return pd.DataFrame()
        return pd.DataFrame(results).sort_values("timestamp").reset_index(drop=True)
