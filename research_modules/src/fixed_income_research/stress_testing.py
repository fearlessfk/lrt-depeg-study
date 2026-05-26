"""Stress testing module for PT strategies.

Generalizes stress tests from:
  - stablecoin_backtest/run_backtest.py:write_stress_test()
  - quant_backtest/qualitative.py (liquidity, pause, rate scenarios)
  - quant_backtest/robustness.py (sensitivity analysis)
"""

from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import pandas as pd

from fixed_income_shared.pt_pricing import compute_pt_price
from fixed_income_shared.logging_setup import setup_logging

log = setup_logging(__name__)


@dataclass
class StressScenario:
    """A single stress scenario definition."""
    name: str
    apy_shock: float = 0.0           # How much APY jumps (e.g., 0.10 = +10%)
    price_impact_pct: float = 0.0    # Direct PT price impact
    borrow_rate_shock: float = 0.0   # Additional borrow cost
    redemption_halt: bool = False    # Whether redemptions are paused
    recovery_days: int = 0           # Days to recover from shock


DEFAULT_SCENARIOS = [
    StressScenario(name="base_case", apy_shock=0.0, price_impact_pct=0.0),
    StressScenario(name="moderate_depeg", apy_shock=0.05, price_impact_pct=-0.02, recovery_days=7),
    StressScenario(name="severe_depeg", apy_shock=0.15, price_impact_pct=-0.05, recovery_days=14),
    StressScenario(name="protocol_pause", apy_shock=0.10, price_impact_pct=-0.03,
                   redemption_halt=True, recovery_days=30),
    StressScenario(name="liquidity_crisis", apy_shock=0.20, price_impact_pct=-0.08,
                   borrow_rate_shock=0.05, recovery_days=21),
]


def run_stress_test_scenario(pt_price: float, days_to_expiry: float,
                             scenario: StressScenario,
                             notional_usd: float = 10000.0) -> dict:
    """Run a single stress scenario on a PT position.

    Args:
        pt_price: Current PT price
        days_to_expiry: Days to expiry
        scenario: Stress scenario definition
        notional_usd: Position size

    Returns:
        dict with scenario results (loss_pct, loss_usd, recovery_price, notes)
    """
    base_apy = compute_pt_price(pt_price, days_to_expiry)  # not used for APY extraction
    apy = 0.0
    if pt_price > 0 and days_to_expiry > 0:
        from fixed_income_shared.pt_pricing import compute_implied_apy
        apy = compute_implied_apy(pt_price, days_to_expiry)

    shocked_apy = apy + scenario.apy_shock
    remaining_dte = max(days_to_expiry - 1, 1)
    stressed_price = compute_pt_price(shocked_apy, remaining_dte)
    stressed_price *= (1 + scenario.price_impact_pct)

    loss_pct = (stressed_price / pt_price - 1)
    loss_usd = notional_usd * loss_pct

    # Recovery price after shock subsides
    recovery_apy = apy + scenario.apy_shock * 0.3  # partial mean reversion
    rec_dte = max(days_to_expiry - scenario.recovery_days, 1)
    recovery_price = compute_pt_price(recovery_apy, rec_dte)

    return {
        "scenario": scenario.name,
        "stressed_price": round(stressed_price, 6),
        "loss_pct": round(loss_pct * 100, 2),
        "loss_usd": round(loss_usd, 2),
        "recovery_price": round(recovery_price, 6),
        "recovery_loss_pct": round((recovery_price / pt_price - 1) * 100, 2),
        "redemption_halted": scenario.redemption_halt,
        "borrow_rate_shock_pct": round(scenario.borrow_rate_shock * 100, 2),
    }


def run_all_scenarios(pt_price: float, days_to_expiry: float,
                      notional_usd: float = 10000.0) -> pd.DataFrame:
    """Run all default stress scenarios and return as DataFrame."""
    results = []
    for scenario in DEFAULT_SCENARIOS:
        result = run_stress_test_scenario(pt_price, days_to_expiry, scenario, notional_usd)
        results.append(result)
    return pd.DataFrame(results)
