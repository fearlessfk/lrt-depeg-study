#!/usr/bin/env python3
"""CLI entry point for running PT hold-to-maturity backtest.

Usage:
    python scripts/run_backtest.py --config config.yaml
    python scripts/run_backtest.py --data-dir shared/data/btc
"""

import argparse
import sys
from pathlib import Path

# Ensure the package is importable from the project root
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from fixed_income_core.config import PTStrategyConfig
from fixed_income_core.engine import PTEngine
from fixed_income_core.metrics import positions_to_df, calculate_portfolio_metrics, full_metrics
from fixed_income_shared.logging_setup import setup_logging
from fixed_income_shared.utils import get_data_dir, get_results_dir

log = setup_logging("run_backtest")


def main():
    parser = argparse.ArgumentParser(description="PT HTM Backtest")
    parser.add_argument("--config", type=str, default="", help="Path to YAML config")
    parser.add_argument("--data-dir", type=str, default="", help="Data directory override")
    parser.add_argument("--results-dir", type=str, default="", help="Results directory override")
    parser.add_argument("--capital", type=float, default=100000.0, help="Starting capital (USD)")
    args = parser.parse_args()

    # Load config
    if args.config:
        config = PTStrategyConfig.from_yaml(Path(args.config))
    else:
        config = PTStrategyConfig()
    log.info("Config: min_discount_apy=%.2f%%, max_hold=%dd",
             config.min_discount_apy * 100, config.max_hold_days)

    # Build engine
    engine = PTEngine(config)
    engine.capital_usd = args.capital

    # Load data
    data_dir = args.data_dir or str(get_data_dir())
    engine.load_market_data(data_dir)

    # Run
    positions = engine.run()
    metrics = calculate_portfolio_metrics(positions)
    full = full_metrics(engine)

    # Report
    print(f"\n=== Backtest Results ===")
    print(f"Total positions: {metrics['total_positions']}")
    print(f"Win rate: {metrics['win_rate']:.1f}%")
    print(f"Total PnL: ${metrics['total_pnl_usd']:.2f}")
    print(f"Avg ROI: {metrics['avg_roi_pct']:.2f}%")
    print(f"Profit factor: {metrics['profit_factor']:.2f}")
    print(f"Max drawdown: {full['max_drawdown_pct']:.2f}%")
    print(f"Sharpe: {full['sharpe_ratio']:.3f}")

    # Export trades
    trades_df = positions_to_df(positions)
    results_dir = Path(args.results_dir) if args.results_dir else get_results_dir("backtests")
    results_dir.mkdir(parents=True, exist_ok=True)
    out_path = results_dir / "trades.csv"
    trades_df.to_csv(out_path, index=False)
    log.info("Trades exported to %s", out_path)


if __name__ == "__main__":
    main()
