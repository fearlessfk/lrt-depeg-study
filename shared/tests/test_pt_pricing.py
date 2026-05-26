"""Tests for shared PT pricing module."""
from fixed_income_shared.pt_pricing import compute_implied_apy, compute_pt_price, pt_duration_convexity, credit_spread_analysis


def test_compute_implied_apy():
    apy = compute_implied_apy(0.95, 90)
    assert apy > 0


def test_compute_implied_apy_invalid():
    assert compute_implied_apy(0, 90) == 0.0
    assert compute_implied_apy(0.95, 0) == 0.0


def test_roundtrip():
    apy = compute_implied_apy(0.95, 90)
    price = compute_pt_price(apy, 90)
    assert abs(price - 0.95) < 0.001


def test_duration_convexity():
    result = pt_duration_convexity(0.95, 90)
    assert "modified_duration" in result
    assert "convexity" in result
    assert result["modified_duration"] > 0


def test_credit_spread():
    result = credit_spread_analysis(0.95, 90)
    assert "credit_spread_pct" in result
