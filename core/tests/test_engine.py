"""Tests for PTEngine."""
import pandas as pd
import pytest

from fixed_income_core.engine import PTEngine, PTStrategyConfig, PTPosition, compute_drawdown, compute_sharpe_from_hourly


def test_engine_initialization():
    config = PTStrategyConfig(min_discount_apy=0.05)
    engine = PTEngine(config)
    assert engine.config.min_discount_apy == 0.05
    assert engine.capital_usd == 100_000.0
    assert engine.positions == []


def test_empty_data_returns_no_positions():
    engine = PTEngine()
    positions = engine.run()
    assert positions == []


def test_compute_drawdown():
    series = pd.Series([100, 110, 105, 95, 108, 120])
    dd = compute_drawdown(series)
    assert 0.0 < dd < 1.0


def test_compute_sharpe():
    series = pd.Series([100, 101, 102, 103, 104])
    sharpe = compute_sharpe_from_hourly(series)
    assert sharpe > 0
