"""Tests for PTStrategyConfig."""
import pytest
from fixed_income_core.config import PTStrategyConfig


def test_default_config_valid():
    config = PTStrategyConfig()
    config.validate()  # should not raise


def test_invalid_position_pct():
    with pytest.raises(ValueError):
        PTStrategyConfig(max_position_pct=0.0).validate()


def test_correlated_exposure_less_than_position():
    with pytest.raises(ValueError):
        PTStrategyConfig(max_position_pct=0.5, max_correlated_exposure=0.3).validate()
