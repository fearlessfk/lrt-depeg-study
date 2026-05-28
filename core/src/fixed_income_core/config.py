"""PT hold-to-maturity strategy configuration.

Replaces hardcoded dataclass patterns from the old project
(BTCConfig / StablecoinConfig / TradeConfig) with a unified,
YAML-driven configuration system.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml


@dataclass
class PTStrategyConfig:
    """Hold-to-maturity PT strategy configuration.

    Core logic:
      - Monitor PT markets for Implied APY >= min_discount_apy
      - Enter at discount, hold until maturity (or stop-loss / time-stop)
      - Pursue absolute safety — no directional speculation on the underlying
    """

    # ── Entry signals ──
    min_discount_apy: float = 0.08          # Min Implied APY to enter (8%)
    confirmation_hours: int = 2             # Consecutive hours signal must hold

    # ── Exit conditions ──
    max_hold_days: int = 90                 # Max hold before time-stop
    stop_loss_pct: float = 0.05             # -5% stop on PT price

    # ── Risk controls ──
    max_position_pct: float = 0.30          # Max portfolio per single position
    max_correlated_exposure: float = 0.60   # Max all-PT exposure

    # ── Execution ──
    slippage: float = 0.001
    gas_usd: float = 15.0

    # ── Paths (overridable) ──
    data_dir: str = ""
    results_dir: str = ""

    @classmethod
    def from_yaml(cls, path: Path) -> "PTStrategyConfig":
        """Load config from YAML file."""
        if not path.exists():
            raise FileNotFoundError(f"Config not found: {path}")
        with open(path) as f:
            raw = yaml.safe_load(f)
        return cls(**{k: v for k, v in raw.items() if hasattr(cls, k)})

    def validate(self):
        """Cross-field validation. Raises ValueError on invalid combinations."""
        if self.min_discount_apy < 0:
            raise ValueError("min_discount_apy must be non-negative")
        if self.max_hold_days < 1:
            raise ValueError("max_hold_days must be >= 1")
        if self.max_position_pct <= 0 or self.max_position_pct > 1:
            raise ValueError("max_position_pct must be in (0, 1]")
        if self.max_correlated_exposure <= 0 or self.max_correlated_exposure > 1:
            raise ValueError("max_correlated_exposure must be in (0, 1]")
        if self.max_correlated_exposure < self.max_position_pct:
            raise ValueError("max_correlated_exposure must be >= max_position_pct")


@dataclass
class MacroRegimeConfig:
    """Configuration for macro regime detection thresholds.

    Each threshold corresponds to an indicator in macro_regime.py _EVENT_SIGNATURES.
    Override via YAML to adjust sensitivity per strategy.
    """
    vix_change_1d: float = 0.20
    cross_asset_corr_7d: float = 0.80
    rate_move_bps_1d: float = 50.0
    pool_share_max: float = 0.90
    withdrawal_queue_days: float = 7.0
    bid_ask_spread_pct: float = 0.02
    tvl_drop_1d: float = 0.30
    protocol_paused: float = 0.5
    tx_volume_anomaly_zscore: float = 5.0
    lending_health_factor_min: float = 1.1
    liquidation_volume_ratio: float = 5.0
    unlock_pct_7d: float = 0.01
    exchange_inflow_ratio: float = 5.0
    oracle_staleness_min: float = 30.0
    bridge_finality_delay_hours: float = 2.0
    cross_asset_depeg_breadth: float = 2.0
    arb_failure_count_24h: float = 3.0


@dataclass
class SignalConfig:
    """Configuration for macro / on-chain signal detection.

    Thresholds derived from monitoring_signals.md patterns.
    """
    # DEX pool imbalance signal
    dex_pool_imbalance_threshold: float = 0.90
    # 7-day ratio / price deviation
    deviation_7d_threshold: float = -0.015
    # Pendle implied APR spike (daily jump)
    apy_spike_threshold: float = 0.20
    # Aave health factor drop ratio (x times normal)
    health_factor_drop_ratio: float = 5.0
    # TVL drop threshold (fraction in 7 days)
    tvl_drop_7d_threshold: float = 0.20
    # IV spike threshold (absolute change)
    iv_spike_threshold: float = 0.15
