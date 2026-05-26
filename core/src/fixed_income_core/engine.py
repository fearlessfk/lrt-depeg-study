"""PT hold-to-maturity backtest engine.

Architecture derived from:
  - btc_backtest/run_backtest.py:BTCEngine        (primary — it's a PT engine)
  - stablecoin_backtest/run_backtest.py:StablecoinEngine  (simpler PT engine)
  - quant_backtest/backtest_engine.py:BacktestEngine       (multi-token state machine)

Key improvements over old engines:
  1. Config-driven paths (no hardcoded DATA_DIR)
  2. Strategy-agnostic: signal functions injected rather than hardcoded
  3. Portfolio-aware: manages multiple simultaneous positions
  4. Proper logging
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

import numpy as np
import pandas as pd

from fixed_income_shared.pt_pricing import compute_implied_apy
from fixed_income_shared.logging_setup import setup_logging
from fixed_income_shared.utils import get_data_dir, get_results_dir
from .config import PTStrategyConfig

log = setup_logging(__name__)


@dataclass
class PTPosition:
    """A single PT hold-to-maturity position."""
    token: str
    entry_time: pd.Timestamp
    entry_pt_price: float
    entry_apy: float
    maturity_date: pd.Timestamp
    notional_usd: float
    fees_usd: float = 0.0
    exit_time: Optional[pd.Timestamp] = None
    exit_pt_price: Optional[float] = None
    exit_reason: str = "open"
    gross_pnl_usd: float = 0.0
    net_pnl_usd: float = 0.0
    roi_pct: float = 0.0


class PTEngine:
    """PT hold-to-maturity backtest engine.

    Strategy flow:
      1. Monitor multiple PT markets for discount signals (Implied APY)
      2. When discount >= min_discount_apy, enter position
      3. Hold until maturity, stop-loss, or time-stop
      4. Track portfolio-level metrics

    The signal function can be overridden to incorporate macro signals,
    volatility filters, or any other entry gates.
    """

    def __init__(self, config: Optional[PTStrategyConfig] = None,
                 signal_fn: Optional[Callable] = None):
        self.config = config or PTStrategyConfig()
        self.config.validate()
        self.signal_fn = signal_fn or self._default_signal

        self.data: dict[str, pd.DataFrame] = {}
        self.metadata: dict[str, pd.Timestamp] = {}
        self.positions: list[PTPosition] = []
        self.capital_usd: float = 100_000.0

    # ── Public API ──

    def load_market_data(self, data_dir: str = ""):
        """Load PT market data for all tracked tokens.

        Expects a directory of CSVs, each with columns:
          timestamp, token, pt_price, implied_apy (optional, computed if absent),
          days_to_expiry, maturity_date

        If data_dir is empty, uses config.data_dir or the default shared path.
        """
        data_path = Path(data_dir) if data_dir else get_data_dir()
        csv_files = list(data_path.glob("**/*_prices_hourly.csv"))
        csv_files += list(data_path.glob("**/*.csv"))

        loaded = 0
        for f in csv_files:
            try:
                df = pd.read_csv(f, parse_dates=["timestamp"])
            except (ValueError, KeyError):
                df = pd.read_csv(f)
                if "timestamp" in df.columns:
                    df["timestamp"] = pd.to_datetime(df["timestamp"])
                else:
                    continue

            if "timestamp" not in df.columns:
                continue
            df = df.sort_values("timestamp").reset_index(drop=True)

            token = Path(f).stem.replace("_prices_hourly", "")
            if "token" in df.columns:
                for t in df["token"].unique():
                    self.data[t] = df[df["token"] == t].copy()
                    self._enrich(self.data[t])
                    loaded += 1
            else:
                self.data[token] = df.copy()
                self._enrich(self.data[token])
                loaded += 1

        if loaded == 0:
            log.warning("No market data loaded from %s", data_path)
        else:
            log.info("Loaded %d market data series from %s", loaded, data_path)

    def run(self) -> list[PTPosition]:
        """Run the backtest over all loaded data."""
        self.positions = []
        active: dict[str, PTPosition] = {}

        tokens = sorted(self.data.keys())
        log.info("Running backtest for %d tokens", len(tokens))

        for token in tokens:
            df = self.data[token]
            capital = self.capital_usd / max(len(tokens), 1)
            for idx, row in df.iterrows():
                self._process_bar(token, row, active, capital)

        log.info("Backtest complete: %d total positions", len(self.positions))
        return self.positions

    def compute_equity_curve(self) -> pd.DataFrame:
        """Build hourly equity curve from all positions."""
        if not self.positions:
            return pd.DataFrame()

        records = []
        for pos in self.positions:
            records.append({
                "timestamp": pos.entry_time,
                "pnl_usd": pos.net_pnl_usd,
                "token": pos.token,
                "notional": pos.notional_usd,
            })

        df = pd.DataFrame(records)
        if df.empty:
            return df

        df = df.sort_values("timestamp")
        df["cumulative_pnl"] = df["pnl_usd"].cumsum()
        df["equity"] = self.capital_usd + df["cumulative_pnl"]
        return df[["timestamp", "equity", "cumulative_pnl", "token", "notional"]]

    # ── Internal ──

    def _enrich(self, df: pd.DataFrame):
        """Add implied_apy and days_to_expiry if missing."""
        if "implied_apy" not in df.columns and "pt_price" in df.columns and "days_to_expiry" in df.columns:
            df["implied_apy"] = df.apply(
                lambda r: compute_implied_apy(r["pt_price"], r["days_to_expiry"]), axis=1)

    def _default_signal(self, row: pd.Series) -> float:
        """Default entry signal: Implied APY - threshold.

        Positive = enter, larger = stronger signal.
        """
        return row.get("implied_apy", 0) - self.config.min_discount_apy

    def _process_bar(self, token: str, row: pd.Series,
                     active: dict, capital: float):
        """Process a single hourly bar for a single token."""
        pos = active.get(token)
        signal = self.signal_fn(row)

        if pos is None:
            if signal > 0:
                active[token] = self._enter_position(token, row, capital)
        else:
            reason = self._check_exit(pos, row)
            if reason:
                self._close_position(pos, row, reason)
                del active[token]

    def _enter_position(self, token: str, row: pd.Series,
                        capital: float) -> PTPosition:
        """Open a new PT position."""
        notional = capital * self.config.max_position_pct
        fees = notional * self.config.slippage
        maturity = pd.Timestamp(row.get("maturity_date", row["timestamp"]))
        maturity += pd.Timedelta(days=self.config.max_hold_days)

        pos = PTPosition(
            token=token,
            entry_time=row["timestamp"],
            entry_pt_price=row.get("pt_price", 1.0),
            entry_apy=row.get("implied_apy", 0.0),
            maturity_date=maturity,
            notional_usd=notional,
            fees_usd=fees,
        )
        self.positions.append(pos)
        log.debug("Enter %s @ %.4f (APY=%.2f%%)", token,
                  pos.entry_pt_price, pos.entry_apy * 100)
        return pos

    def _check_exit(self, pos: PTPosition, row: pd.Series) -> Optional[str]:
        """Check exit conditions: maturity, stop-loss, time-stop.

        Returns exit reason string, or None if no exit triggered.
        """
        elapsed = (row["timestamp"] - pos.entry_time).total_seconds() / 3600

        if elapsed > self.config.max_hold_days * 24:
            return "time_stop"

        if pos.entry_pt_price > 0:
            pt_return = (row.get("pt_price", pos.entry_pt_price) / pos.entry_pt_price) - 1
            if pt_return < -self.config.stop_loss_pct:
                return "stop_loss"

        return None

    def _close_position(self, pos: PTPosition, row: pd.Series,
                        reason: str):
        """Close a position and compute PnL."""
        exit_price = row.get("pt_price", pos.entry_pt_price)
        gross_return = (exit_price / pos.entry_pt_price - 1) if pos.entry_pt_price > 0 else 0
        gross_pnl = pos.notional_usd * gross_return
        net_pnl = gross_pnl - pos.fees_usd

        pos.exit_time = row["timestamp"]
        pos.exit_pt_price = exit_price
        pos.exit_reason = reason
        pos.gross_pnl_usd = round(gross_pnl, 2)
        pos.net_pnl_usd = round(net_pnl, 2)
        pos.roi_pct = round(net_pnl / pos.notional_usd * 100, 2) if pos.notional_usd > 0 else 0.0

        log.debug("Exit %s: %s | PnL=%.2f | ROI=%.2f%%",
                  pos.token, reason, pos.net_pnl_usd, pos.roi_pct)


# ── Standalone helpers ──

def compute_drawdown(equity_series: pd.Series) -> float:
    """Maximum drawdown from equity curve (as fraction, e.g. 0.05 = 5%)."""
    if len(equity_series) < 2:
        return 0.0
    rolling_max = equity_series.expanding().max()
    dd = (equity_series - rolling_max) / rolling_max
    return float(abs(dd.min()))


def compute_sharpe_from_hourly(equity_series: pd.Series,
                               periods_per_year: int = 8766) -> float:
    """Annualized Sharpe ratio from hourly equity curve."""
    if len(equity_series) < 2:
        return 0.0
    returns = equity_series.pct_change().dropna()
    if returns.std() == 0:
        return 0.0
    return float(np.sqrt(periods_per_year) * returns.mean() / returns.std())
