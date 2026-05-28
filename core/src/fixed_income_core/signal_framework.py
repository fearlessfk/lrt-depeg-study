"""Macro signal processing for PT discount strategy.

Combines multiple signals (funding rates, volatility, TVL changes,
redemption queue length) into a composite entry signal, then applies
a macro regime gate for higher-order risk filtering.

Patterns derived from:
  - intern_A_outputs/monitoring_signals.md  (7 monitoring signals)
  - quant_backtest/qualitative.py           (qualitative risk assessment)
"""

from typing import Optional

import numpy as np
import pandas as pd

from fixed_income_shared.logging_setup import setup_logging
from .config import SignalConfig
from .macro_regime import MacroRegime, MacroRegimeDetector

log = setup_logging(__name__)


class SignalDetector:
    """Composite signal detector for PT discount entry gates.

    Each signal method returns a score in [-1, 1]:
      > 0  = favorable for entry
      < 0  = unfavorable (filter out)

    The composite score is the product of all active signals,
    so any single veto (score = -1) blocks entry.

    After signal aggregation, the MacroRegimeDetector applies a
    higher-order gate: certain regimes (macro_shock, security_incident, etc.)
    block entry regardless of signal scores.
    """

    def __init__(self, config: Optional[SignalConfig] = None):
        self.config = config or SignalConfig()
        self.macro_detector = MacroRegimeDetector()

    def dex_pool_imbalance(self, pt_pool_share: float) -> float:
        """Detect DEX pool imbalance.

        If PT share of the pool is very high (> threshold), it suggests
        selling pressure — a discount may widen further.
        """
        if pt_pool_share > self.config.dex_pool_imbalance_threshold:
            return -0.5  # caution: imbalance
        return 0.2

    def price_deviation_7d(self, current_price: float, ma7_price: float) -> float:
        """7-day price deviation signal.

        When current price is significantly below 7d MA, it may indicate
        a buying opportunity (discount is real, not just noise).
        """
        if ma7_price <= 0:
            return 0.0
        deviation = (current_price / ma7_price) - 1
        if deviation < self.config.deviation_7d_threshold:
            return 0.5  # discount confirmed
        elif deviation > abs(self.config.deviation_7d_threshold):
            return -0.3  # premium, no entry
        return 0.0

    def apy_spike(self, current_apy: float, prev_apy: float) -> float:
        """Detect sudden APY spikes (potential discount widening event)."""
        if prev_apy <= 0:
            return 0.0
        jump = (current_apy - prev_apy) / prev_apy
        if jump > self.config.apy_spike_threshold:
            return 0.3  # spike detected, could mean opportunity
        return 0.0

    def tvl_drop(self, tvl_7d_ago: float, tvl_now: float) -> float:
        """Detect TVL drop as risk signal."""
        if tvl_7d_ago <= 0:
            return 0.0
        drop = 1 - (tvl_now / tvl_7d_ago)
        if drop > self.config.tvl_drop_7d_threshold:
            return -0.7  # significant TVL drop, elevate risk
        return 0.1

    def composite_score(self, signals: dict[str, float]) -> float:
        """Combine multiple signals into a single composite score.

        Args:
            signals: dict of signal_name -> score in [-1, 1]

        Returns:
            Composite score in [-1, 1]. Negative means "do not enter."
        """
        if not signals:
            return 0.0
        # Multiplicative: any veto (negative) dampens the composite
        product = np.prod(list(signals.values()))
        # Mean of non-zero signals for magnitude
        non_zero = [v for v in signals.values() if v != 0]
        mean_val = np.mean(non_zero) if non_zero else 0.0
        # Blend: product captures veto, mean captures overall direction
        return float(0.7 * product + 0.3 * mean_val)

    def composite_with_macro(self,
                             signals: dict[str, float],
                             macro_indicators: dict[str, float]) -> tuple[float, MacroRegime]:
        """Evaluate entry signal with macro regime gating.

        Args:
            signals: micro-level entry signals (pool imbalance, deviation, etc.)
            macro_indicators: macro-level observables (vix, tvl_drop, etc.)

        Returns:
            (final_score, regime) where final_score = 0 if macro regime blocks entry,
            otherwise the standard composite score amplified by regime conditions.
        """
        regime = self.macro_detector.evaluate(macro_indicators)

        if not regime.entry_gate_open:
            log.warning("Entry blocked by macro regime: %s",
                        [e.value for e in regime.active_events])
            return 0.0, regime

        base = self.composite_score(signals)
        amp = self.macro_detector.score_entry_amplifier(regime)
        final = base * amp

        log.info("Macro gated: base=%.3f amp=%.2f final=%.3f active=%s",
                 base, amp, final,
                 [e.value for e in regime.active_events])
        return float(np.clip(final, -1.0, 1.0)), regime
