"""Real-time discount monitoring framework.

Generalizes the signal framework from:
  - intern_A_outputs/monitoring_signals.md  (7 monitoring signals)
  - stablecoin_backtest/prep_data.py        (depeg detection logic)

Produces alerts when PT discounts exceed configured thresholds, and
can trigger research_modules for deeper analysis.
"""

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd

from fixed_income_shared.logging_setup import setup_logging
from fixed_income_shared.utils import get_data_dir, get_results_dir
from .config import PTStrategyConfig

log = setup_logging(__name__)


@dataclass
class DiscountAlert:
    """An alert generated when a PT discount exceeds the threshold."""
    token: str
    market_address: str = ""
    timestamp: datetime = field(default_factory=datetime.now)
    implied_apy: float = 0.0
    pt_price: float = 0.0
    discount_vs_threshold: float = 0.0
    days_to_expiry: float = 0.0
    composite_signal: float = 0.0


class DiscountMonitor:
    """Monitor PT markets for discount opportunities.

    Scans configured markets, evaluates entry signals, and generates
    alerts when a discount exceeds the strategy threshold.
    """

    def __init__(self, config: Optional[PTStrategyConfig] = None):
        self.config = config or PTStrategyConfig()
        self.alerts: list[DiscountAlert] = []
        self._alert_ids: set[str] = set()

    def scan_market_data(self, df: pd.DataFrame, market_address: str = "") -> list[DiscountAlert]:
        """Scan a single market's data for discount opportunities.

        Args:
            df: DataFrame with columns: timestamp, pt_price, implied_apy,
                days_to_expiry (optional)
            market_address: Pendle market address for identification

        Returns:
            List of new DiscountAlert objects for this scan.
        """
        if df.empty:
            return []

        latest = df.iloc[-1]
        apy = latest.get("implied_apy", 0)
        pt_price = latest.get("pt_price", 1.0)
        dte = latest.get("days_to_expiry", 0)
        token = market_address or str(latest.get("token", "unknown"))

        if apy <= 0:
            return []

        discount_vs_threshold = apy - self.config.min_discount_apy
        if discount_vs_threshold <= 0:
            return []

        alert_key = f"{token}_{latest['timestamp']}"
        if alert_key in self._alert_ids:
            return []

        alert = DiscountAlert(
            token=token,
            market_address=market_address,
            timestamp=latest["timestamp"],
            implied_apy=round(apy, 4),
            pt_price=round(pt_price, 6),
            discount_vs_threshold=round(discount_vs_threshold, 4),
            days_to_expiry=round(dte, 1),
        )
        self.alerts.append(alert)
        self._alert_ids.add(alert_key)
        log.info("ALERT: %s APY=%.2f%% (threshold=%.2f%%)",
                 token, apy * 100, self.config.min_discount_apy * 100)
        return [alert]

    def get_recent_alerts(self, n: int = 10) -> list[DiscountAlert]:
        """Return the n most recent alerts."""
        return sorted(self.alerts, key=lambda a: a.timestamp, reverse=True)[:n]

    def export_alerts(self, path: Optional[Path] = None) -> str:
        """Export alerts to JSON file. Returns the file path."""
        if path is None:
            path = get_results_dir("monitor") / "alerts.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        data = [asdict(a) for a in self.alerts]
        with open(path, "w") as f:
            json.dump(data, f, indent=2, default=str)
        log.info("Exported %d alerts to %s", len(self.alerts), path)
        return str(path)
