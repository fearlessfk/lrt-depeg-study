"""Advanced PT pricing research module.

Extends the core PT pricing math with:
  - Macaulay / Modified duration
  - Convexity adjustment
  - Yield curve construction from multiple PT expiries
  - Breakeven analysis

Based on conception-learn/12_PT_定价与固定收益风险因子_FRM_微积分_概率统计.md
"""

import numpy as np
from scipy import optimize

from fixed_income_shared.pt_pricing import compute_implied_apy, compute_pt_price, pt_duration_convexity


def build_yield_curve(pt_prices: list[float], days_to_expiry: list[float]) -> dict:
    """Build a simple yield curve from multiple PT expiry points.

    Uses linear interpolation of Implied APY between known points.

    Args:
        pt_prices: List of PT prices for different maturities
        days_to_expiry: Corresponding days to expiry for each price

    Returns:
        dict with "dte" (array) and "apy" (array) for plotting/interpolation
    """
    pairs = sorted(zip(days_to_expiry, pt_prices))
    dte = np.array([p[0] for p in pairs])
    apy = np.array([compute_implied_apy(p[1], p[0]) for p in pairs])
    return {"dte": dte, "apy": apy}


def interpolate_apy(target_dte: float, pt_prices: list[float],
                    days_to_expiry: list[float]) -> float:
    """Interpolate Implied APY at a target days-to-expiry.

    Uses linear interpolation. Falls back to nearest neighbor for extrapolation.
    """
    curve = build_yield_curve(pt_prices, days_to_expiry)
    if len(curve["dte"]) == 0:
        return 0.0
    if len(curve["dte"]) == 1:
        return float(curve["apy"][0])
    return float(np.interp(target_dte, curve["dte"], curve["apy"]))


def breakeven_analysis(entry_apy: float, exit_apy: float,
                       days_held: float, days_to_expiry: float) -> dict:
    """Compute breakeven conditions for a PT trade.

    Determines the exit APY at which the trade breaks even
    (zero PnL after all costs).

    Args:
        entry_apy: Implied APY at entry
        exit_apy: Implied APY at exit (for actual PnL, use this;
                  for breakeven search, pass None)
        days_held: Number of days the position was held
        days_to_expiry: Days to expiry at entry

    Returns:
        dict with pnl_pct, breakeven_exit_apy, annualized_return
    """
    entry_price = compute_pt_price(entry_apy, days_to_expiry)
    remaining_dte = max(days_to_expiry - days_held, 1)
    exit_price = compute_pt_price(exit_apy, remaining_dte)
    pnl_pct = (exit_price / entry_price - 1) * 100

    # Breakeven: entry_price == exit_price
    # => compute_pt_price(be_apy, remaining_dte) == entry_price
    def _zero(apy):
        return compute_pt_price(apy, remaining_dte) - entry_price

    try:
        be_apy = optimize.brentq(_zero, 0.0, 2.0)
    except (ValueError, RuntimeError):
        be_apy = None

    annualized = pnl_pct * (365 / max(days_held, 1)) if days_held > 0 else 0.0

    return {
        "pnl_pct": round(pnl_pct, 4),
        "breakeven_exit_apy": round(be_apy, 4) if be_apy else None,
        "annualized_return_pct": round(annualized, 4),
    }
