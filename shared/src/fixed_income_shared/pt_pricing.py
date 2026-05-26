"""Principal Token pricing utilities.

PTs are zero-coupon bonds: they trade at a discount and converge to
1 unit of underlying at maturity.  The fundamental pricing equation is:

    PT_price = 1 / (1 + r * DTE / 365)

where r = Implied APY (equivalent to Yield-to-Maturity) and DTE = days-to-expiry.

This module provides the single canonical implementation of all PT pricing math,
consolidating code that was duplicated across the old btc_backtest, stablecoin_backtest,
and conception-learn/12_PT_定价....
"""

import numpy as np


def compute_implied_apy(pt_price: float, days_to_expiry: float) -> float:
    """Derive Implied APY from a PT price.

    APY = (1 / pt_price - 1) * 365 / days_to_expiry

    Returns 0.0 for invalid inputs (price <= 0, days <= 0).
    """
    if pt_price <= 0 or days_to_expiry <= 0:
        return 0.0
    return max((1.0 / pt_price - 1.0) * 365.0 / days_to_expiry, 0.0)


def compute_pt_price(implied_apy: float, days_to_expiry: float) -> float:
    """Compute PT price from Implied APY (inverse of compute_implied_apy).

    PT_price = 1 / (1 + apy * days_to_expiry / 365)
    """
    if implied_apy <= 0 or days_to_expiry <= 0:
        return 1.0
    return 1.0 / (1.0 + implied_apy * days_to_expiry / 365.0)


def pt_duration_convexity(pt_price: float, dte: float) -> dict:
    """Calculate modified duration and convexity for a PT.

    Under the simple-interest convention:
      - Modified Duration = (DTE/365) / (1 + r * DTE/365)
      - Convexity = 2 * (DTE/365)^2 / (1 + r * DTE/365)^3 / P

    Returns a dict with keys:
      implied_apy_pct, modified_duration, convexity,
      price_change_linear_pct, price_change_with_convexity_pct,
      convexity_benefit_pct

    Note: the price_change entries show the effect of a +1% APY move.
    """
    if pt_price <= 0 or dte <= 0:
        return {}

    apy = compute_implied_apy(pt_price, dte)
    r = apy
    t = dte / 365.0

    denom = 1.0 + r * t
    mod_dur = t / denom
    convexity = 2.0 * t ** 2 / denom ** 3 / pt_price

    dr = 0.01  # +1% APY shock
    linear = -mod_dur * dr * 100
    with_cvx = (-mod_dur * dr + 0.5 * convexity * dr ** 2) * 100

    return {
        "implied_apy_pct": apy * 100,
        "modified_duration": round(mod_dur, 6),
        "convexity": round(convexity, 6),
        "price_change_linear_pct": round(linear, 4),
        "price_change_with_convexity_pct": round(with_cvx, 4),
        "convexity_benefit_pct": round(with_cvx - linear, 4),
    }


def credit_spread_analysis(pt_price: float, dte: float,
                           risk_free_rate: float = 0.045) -> dict:
    """Decompose Implied APY into risk-free, liquidity premium, and credit spread.

    Decomposition:
      r_implied = r_f + s_liquidity + s_credit

    Where s_liquidity is estimated as 10% of the total spread for PTs
    (based on typical Pendle market depth), and s_credit is the residual.

    Implied PD (simplified Merton): PD ≈ 1 - exp(-s_credit * DTE/365 / LGD)
    Using LGD = 0.6 (standard senior unsecured assumption).

    Returns dict:
      implied_apy_pct, risk_free_pct, liquidity_premium_pct,
      credit_spread_pct, implied_PD_pct, risk_share_pct
    """
    if pt_price <= 0 or dte <= 0:
        return {}

    apy = compute_implied_apy(pt_price, dte)
    if apy <= risk_free_rate:
        return {
            "implied_apy_pct": apy * 100,
            "risk_free_pct": risk_free_rate * 100,
            "liquidity_premium_pct": 0.0,
            "credit_spread_pct": 0.0,
            "implied_PD_pct": 0.0,
            "risk_share_pct": 0.0,
        }

    total_spread = apy - risk_free_rate
    liquidity_premium = total_spread * 0.1
    credit_spread = total_spread - liquidity_premium

    lgd = 0.6
    implied_pd = 1.0 - np.exp(-credit_spread * dte / 365.0 / lgd)
    risk_share = credit_spread / apy if apy > 0 else 0.0

    return {
        "implied_apy_pct": round(apy * 100, 4),
        "risk_free_pct": round(risk_free_rate * 100, 2),
        "liquidity_premium_pct": round(liquidity_premium * 100, 4),
        "credit_spread_pct": round(credit_spread * 100, 4),
        "implied_PD_pct": round(implied_pd * 100, 4),
        "risk_share_pct": round(risk_share * 100, 2),
    }
