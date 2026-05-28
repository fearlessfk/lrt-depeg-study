"""Generalized macro regime framework for PT HTM entry gating.

Abstracts event patterns from the LRT depeg study (18 events across 6 LRTs)
into asset-agnostic macro event categories. Any PT HTM strategy can use
these as higher-order entry gates, regardless of underlying protocol.

Source patterns: intern_A_outputs/events_database_summary.md
                  intern_A_outputs/monitoring_signals.md
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

import numpy as np

from fixed_income_shared.logging_setup import setup_logging

log = setup_logging(__name__)


# ── General macro event categories ──


class MacroEventType(Enum):
    """Seven general macro event categories, abstracted from LRT depeg study.

    Each maps to observable indicators rather than a specific protocol event,
    so the same framework works for any PT market (LRT, stablecoin, RWA, etc.).
    """

    # ── Broad market stress ──
    MACRO_SHOCK = "macro_shock"
    """Systematic risk event: rate shock, geopolitical, carry trade unwind, flash crash.

    LRT patterns: 2024-08-05 yen carry trade unwind hit all 3 listed LRTs simultaneously.
    Observable: VIX spike, cross-asset correlation >0.8, central bank emergency action.
    Entry impact: BLOCK entry — correlation risk makes PT discount unreliable signal.
    """

    # ── Liquidity / redemption pressure ──
    LIQUIDITY_CRISIS = "liquidity_crisis"
    """Primary market stress: DEX pool imbalance, withdrawal queue buildup.

    LRT patterns: rswETH 7 episodes, deepest -12.84%. Dominant depeg trigger.
    Observable: DEX pool single-asset share >90%, withdrawal queue >7d, bid-ask >2%.
    Entry impact: FAVOR entry if asset fundamentals intact — discount is real, HTM waits it out.
    """

    # ── Security / protocol failure ──
    SECURITY_INCIDENT = "security_incident"
    """Smart contract exploit, bridge hack, governance attack.

    LRT patterns: KelpDAO $292M bridge hack → rsETH -16.24%, 204h recovery.
    Observable: abnormal tx volume, protocol pause, security advisory, TVL >30% drop.
    Entry impact: BLOCK entry — principal loss risk dominates yield.
    """

    # ── Counterparty / credit event ──
    CREDIT_EVENT = "credit_event"
    """Issuer insolvency, collateral default, liquidation cascade.

    LRT patterns: Aave $200M+ bad debt during KelpDAO hack (E014).
    Observable: lending market health factor <1.1, CDS/credit spread blowout, oracle insolvency flag.
    Entry impact: BLOCK entry — credit risk incompatible with HTM safety assumption.
    """

    # ── Tokenomics / flow shock ──
    TOKENOMICS_SHOCK = "tokenomics_shock"
    """Airdrop dump, large unlock, emissions schedule mismatch.

    LRT patterns: ezETH REZ airdrop flash crash -77.6% (E017), 10d distribution selloff (E001).
    Observable: known unlock >1% circulating supply within 7d, exchange inflow spike >5x norm.
    Entry impact: CAUTIOUS entry — short-lived but deep; wait for sell-side exhaustion.
    """

    # ── Infrastructure / oracle failure ──
    INFRASTRUCTURE_FAILURE = "infrastructure_failure"
    """Oracle price feed halt, chain reorg, bridge downtime.

    LRT patterns: mETH Bybit event paused cmETH withdrawals (E016).
    Observable: oracle staleness >30min, sequencer downtime, bridge finality delay.
    Entry impact: BLOCK entry — pricing is unreliable; no entry until infrastructure confirmed healthy.
    """

    # ── Cross-asset contagion ──
    CONTAGION = "contagion"
    """Spillover from correlated asset stress.

    LRT patterns: ezETH depeg spread to weETH (E015), 216h recovery.
    Observable: asset A depeg → asset B (low correlation to A) depegs within 24h,
               cross-pool arbitrage failing.
    Entry impact: BLOCK entry — correlation breakdown means risk is underpriced.
    """


# ── Regime state ──


@dataclass
class MacroRegime:
    """Current macro regime snapshot — identifies which events are active."""

    active_events: list[MacroEventType] = field(default_factory=list)
    """Macro event types currently detected."""

    composite_severity: float = 0.0
    """Aggregate severity in [0, 1]. 0 = benign, 1 = extreme stress."""

    entry_gate_open: bool = True
    """Whether the macro regime permits PT entry.

    False when any BLOCK-level event is active.
    """


# ── Observable indicator mapping ──


@dataclass
class MacroIndicator:
    """A concrete observable that feeds into macro event detection."""

    name: str
    value: float
    threshold: float
    direction: str = "above"  # "above" or "below" — which side of threshold triggers

    def is_triggered(self) -> bool:
        if self.direction == "above":
            return self.value >= self.threshold
        return self.value <= self.threshold


# ── Detector ──


class MacroRegimeDetector:
    """Detect current macro regime from observable indicators.

    Usage:
        detector = MacroRegimeDetector()
        indicators = {
            "vix_change_1d": 0.25,          # +25% daily change
            "pool_share_max": 0.95,          # 95% single-asset DEX pool
            "tvl_drop_7d": 0.35,             # 35% TVL drop in 7 days
            ...
        }
        regime = detector.evaluate(indicators)
        if not regime.entry_gate_open:
            log.warning("Entry blocked by macro regime: %s", regime.active_events)
    """

    # Each event type maps to one or more indicator checks.
    # An event is considered "active" if ANY of its indicators trigger.
    _EVENT_SIGNATURES: dict[MacroEventType, list[dict]] = {
        MacroEventType.MACRO_SHOCK: [
            {"indicator": "vix_change_1d", "threshold": 0.20, "direction": "above"},
            {"indicator": "cross_asset_corr_7d", "threshold": 0.80, "direction": "above"},
            {"indicator": "rate_move_bps_1d", "threshold": 50, "direction": "above"},
        ],
        MacroEventType.LIQUIDITY_CRISIS: [
            {"indicator": "pool_share_max", "threshold": 0.90, "direction": "above"},
            {"indicator": "withdrawal_queue_days", "threshold": 7, "direction": "above"},
            {"indicator": "bid_ask_spread_pct", "threshold": 0.02, "direction": "above"},
        ],
        MacroEventType.SECURITY_INCIDENT: [
            {"indicator": "tvl_drop_1d", "threshold": 0.30, "direction": "above"},
            {"indicator": "protocol_paused", "threshold": 0.5, "direction": "above"},
            {"indicator": "tx_volume_anomaly_zscore", "threshold": 5.0, "direction": "above"},
        ],
        MacroEventType.CREDIT_EVENT: [
            {"indicator": "lending_health_factor_min", "threshold": 1.1, "direction": "below"},
            {"indicator": "liquidation_volume_ratio", "threshold": 5.0, "direction": "above"},
        ],
        MacroEventType.TOKENOMICS_SHOCK: [
            {"indicator": "unlock_pct_7d", "threshold": 0.01, "direction": "above"},
            {"indicator": "exchange_inflow_ratio", "threshold": 5.0, "direction": "above"},
        ],
        MacroEventType.INFRASTRUCTURE_FAILURE: [
            {"indicator": "oracle_staleness_min", "threshold": 30, "direction": "above"},
            {"indicator": "bridge_finality_delay_hours", "threshold": 2, "direction": "above"},
        ],
        MacroEventType.CONTAGION: [
            {"indicator": "cross_asset_depeg_breadth", "threshold": 2, "direction": "above"},
            {"indicator": "arb_failure_count_24h", "threshold": 3, "direction": "above"},
        ],
    }

    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}

    def evaluate(self, indicators: dict[str, float]) -> MacroRegime:
        """Evaluate macro regime from a flat dictionary of observable indicators.

        Args:
            indicators: {indicator_name: current_value, ...}
                        Only supplied indicators are checked; missing ones are skipped.

        Returns:
            MacroRegime with active events, severity, and entry gate status.
        """
        if not indicators:
            return MacroRegime()

        active: list[MacroEventType] = []

        for event_type, checks in self._EVENT_SIGNATURES.items():
            for check in checks:
                ind_name = check["indicator"]
                if ind_name not in indicators:
                    continue
                mi = MacroIndicator(
                    name=ind_name,
                    value=indicators[ind_name],
                    threshold=check["threshold"],
                    direction=check.get("direction", "above"),
                )
                if mi.is_triggered():
                    active.append(event_type)
                    break  # one trigger per event type is enough

        # Severity: fraction of event types triggered
        severity = len(active) / len(self._EVENT_SIGNATURES) if self._EVENT_SIGNATURES else 0.0

        # Entry gate: closed if any BLOCK-level event is active
        block_events = {
            MacroEventType.MACRO_SHOCK,
            MacroEventType.SECURITY_INCIDENT,
            MacroEventType.CREDIT_EVENT,
            MacroEventType.INFRASTRUCTURE_FAILURE,
            MacroEventType.CONTAGION,
        }
        gate_open = not any(e in active for e in block_events)

        regime = MacroRegime(
            active_events=active,
            composite_severity=round(severity, 4),
            entry_gate_open=gate_open,
        )

        if active:
            log.info("Macro regime: active=%s severity=%.2f gate_open=%s",
                     [e.value for e in active], severity, gate_open)

        return regime

    def score_entry_amplifier(self, regime: MacroRegime) -> float:
        """Return a multiplier for entry signal scores based on macro regime.

        In DISTRESS_OPPORTUNITY regimes (liquidity_crisis, tokenomics_shock),
        amplify entry signals — these are exactly the moments HTM thrives.
        """
        if not regime.entry_gate_open:
            return 0.0  # block entry

        amp = 1.0
        for event in regime.active_events:
            if event == MacroEventType.LIQUIDITY_CRISIS:
                amp *= 1.3  # discount is real, HTM waits it out
            elif event == MacroEventType.TOKENOMICS_SHOCK:
                amp *= 1.1  # short-lived flow shock, mild amplification

        return amp
