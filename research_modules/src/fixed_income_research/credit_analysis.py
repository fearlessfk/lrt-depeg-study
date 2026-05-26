"""Credit spread decomposition and default probability estimation.

Extends the credit_spread_analysis() function from shared/ with:
  - Merton model calibration
  - Historical spread backtesting
  - Protocol risk scoring

Based on conception-learn/12_PT_定价与固定收益风险因子_FRM_微积分_概率统计.md
"""

import numpy as np
from scipy.stats import norm

from fixed_income_shared.pt_pricing import credit_spread_analysis


def merton_default_probability(equity_value: float, debt_value: float,
                               equity_vol: float, time_horizon: float,
                               risk_free_rate: float = 0.045) -> dict:
    """Estimate default probability using a simplified Merton model.

    The firm defaults if asset value < debt at maturity.

    Args:
        equity_value: Market value of protocol equity / TVL buffer
        debt_value: Face value of outstanding PTs
        equity_vol: Annualized volatility of equity/TVL
        time_horizon: Time to debt maturity in years
        risk_free_rate: Annual risk-free rate

    Returns:
        dict with distance_to_default, default_probability, credit_spread
    """
    if debt_value <= 0 or equity_vol <= 0:
        return {"distance_to_default": None, "default_probability_pct": 0.0, "merton_spread_pct": 0.0}

    A = equity_value + debt_value  # Asset value
    D = debt_value
    sigma_A = equity_vol * equity_value / A  # Approximate asset vol

    # Distance to default
    numerator = np.log(A / D) + (risk_free_rate - 0.5 * sigma_A ** 2) * time_horizon
    denominator = sigma_A * np.sqrt(time_horizon)
    dd = numerator / denominator if denominator > 0 else 0

    # Risk-neutral default probability
    pd_merton = norm.cdf(-dd)

    # Credit spread from Merton
    if pd_merton > 0 and pd_merton < 1:
        spread = -np.log(1 - pd_merton) / time_horizon - risk_free_rate
    else:
        spread = 0.0

    return {
        "distance_to_default": round(dd, 4),
        "default_probability_pct": round(pd_merton * 100, 4),
        "merton_spread_pct": round(max(spread, 0) * 100, 4),
    }


def spread_decomposition_over_time(pt_prices: list[float],
                                    dtes: list[float],
                                    risk_free_rate: float = 0.045) -> list[dict]:
    """Decompose credit spreads over a time series of PT prices.

    Returns a list of decomposition dicts (one per price point).
    """
    results = []
    for price, dte in zip(pt_prices, dtes):
        dec = credit_spread_analysis(price, dte, risk_free_rate)
        dec["pt_price"] = price
        dec["dte"] = dte
        results.append(dec)
    return results
