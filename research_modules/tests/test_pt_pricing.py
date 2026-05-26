"""Tests for research PT pricing module."""
from fixed_income_research.pt_pricing import build_yield_curve, breakeven_analysis


def test_build_yield_curve():
    result = build_yield_curve([0.98, 0.95, 0.92], [30, 60, 90])
    assert len(result["dte"]) == 3
    assert len(result["apy"]) == 3
    assert all(a > 0 for a in result["apy"])


def test_breakeven_analysis():
    result = breakeven_analysis(entry_apy=0.10, exit_apy=0.05,
                                 days_held=45, days_to_expiry=90)
    assert "pnl_pct" in result
    assert "breakeven_exit_apy" in result
