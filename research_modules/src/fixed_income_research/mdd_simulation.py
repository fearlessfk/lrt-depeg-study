"""Maximum drawdown distribution simulation using extreme value theory.

Full implementation based on conception-learn/12_PT_定价... :
  - Monte Carlo simulation of equity curves
  - Gumbel distribution fitting to MDD
  - VaR and CVaR estimation from simulated distribution
"""

import numpy as np
from scipy import stats
from scipy.optimize import minimize


def simulate_mdd(annual_return: float, annual_vol: float,
                 n_years: float, n_simulations: int = 10000,
                 n_samples_per_day: int = 24) -> dict:
    """Simulate maximum drawdown distribution.

    Generates n_simulations random equity curves and records the max
    drawdown for each, then fits a Gumbel distribution.

    Args:
        annual_return: Expected annual return (fraction)
        annual_vol: Expected annual volatility (fraction)
        n_years: Simulation horizon in years
        n_simulations: Number of Monte Carlo runs
        n_samples_per_day: Sub-daily sampling (default 24 for hourly)

    Returns:
        dict with:
          - mdd_values: array of all simulated MDDs
          - mean_mdd, median_mdd, std_mdd, max_mdd
          - var_95, var_99: VaR at 95/99 percentiles
          - cvar_95, cvar_99: CVaR at 95/99 percentiles
          - gumbel_loc, gumbel_scale: fitted Gumbel parameters
    """
    n_steps = int(n_years * 365 * n_samples_per_day)
    dt = 1.0 / (365 * n_samples_per_day)
    mu = annual_return * dt
    sigma = annual_vol * np.sqrt(dt)

    mdd_values = np.zeros(n_simulations)
    for i in range(n_simulations):
        returns = np.random.normal(mu, sigma, n_steps)
        equity = np.cumprod(1 + returns)
        peak = np.maximum.accumulate(equity)
        dd = (equity - peak) / peak
        mdd_values[i] = abs(dd.min())

    # Fit Gumbel (type-I) distribution for maxima = -min(drawdown)
    # Since Gumbel for minima: we negate and fit
    neg_mdd = -mdd_values
    try:
        gumbel_params = stats.gumbel_r.fit(neg_mdd)
        gumbel_loc = float(gumbel_params[0])
        gumbel_scale = float(gumbel_params[1])
    except Exception:
        gumbel_loc, gumbel_scale = None, None

    return {
        "mdd_values": mdd_values,
        "mean_mdd": round(float(np.mean(mdd_values)) * 100, 2),
        "median_mdd": round(float(np.median(mdd_values)) * 100, 2),
        "std_mdd": round(float(np.std(mdd_values)) * 100, 2),
        "max_mdd": round(float(np.max(mdd_values)) * 100, 2),
        "var_95": round(float(np.percentile(mdd_values, 95)) * 100, 2),
        "var_99": round(float(np.percentile(mdd_values, 99)) * 100, 2),
        "cvar_95": round(float(np.mean(mdd_values[mdd_values >= np.percentile(mdd_values, 95)])) * 100, 2),
        "cvar_99": round(float(np.mean(mdd_values[mdd_values >= np.percentile(mdd_values, 99)])) * 100, 2),
        "gumbel_loc": round(gumbel_loc, 6) if gumbel_loc is not None else None,
        "gumbel_scale": round(gumbel_scale, 6) if gumbel_scale is not None else None,
    }
