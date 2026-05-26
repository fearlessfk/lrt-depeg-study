#!/usr/bin/env python3
"""Grid search optimization for PT strategy parameters.

Pattern from the old project's multi-phase grid search (btc_backtest/run_backtest.py).
"""

import argparse
import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import pandas as pd

from fixed_income_core.config import PTStrategyConfig
from fixed_income_core.engine import PTEngine
from fixed_income_core.metrics import fast_metrics
from fixed_income_shared.logging_setup import setup_logging
from fixed_income_shared.utils import get_data_dir, get_results_dir

log = setup_logging("run_optimization")


# Default search space: (min, max, steps)
SEARCH_SPACE = {
    "min_discount_apy": (0.03, 0.20, 6),      # 3% to 20%, 6 steps
    "max_hold_days": (30, 180, 5),              # 30 to 180 days, 5 steps
    "max_position_pct": (0.10, 0.50, 4),        # 10% to 50%, 4 steps
    "stop_loss_pct": (0.03, 0.15, 4),           # 3% to 15%, 4 steps
}


def _lin_space(start, stop, steps):
    return [round(start + (stop - start) * i / (steps - 1), 4) for i in range(steps)]


def run_optimization(data_dir: str = "") -> pd.DataFrame:
    """Two-phase grid search: fast metrics first, then full for top candidates."""
    param_names = list(SEARCH_SPACE.keys())
    grids = [_lin_space(*SEARCH_SPACE[k]) for k in param_names]
    combinations = list(itertools.product(*grids))

    log.info("Phase 1: scanning %d combinations", len(combinations))
    phase1 = []

    for i, combo in enumerate(combinations):
        config = PTStrategyConfig(**dict(zip(param_names, combo)))
        engine = PTEngine(config)
        if data_dir:
            engine.load_market_data(data_dir)
        else:
            engine.load_market_data(str(get_data_dir()))
        engine.run()
        m = fast_metrics(engine)
        phase1.append({**dict(zip(param_names, combo)), **m})

        if (i + 1) % 50 == 0:
            log.info("  Phase 1: %d / %d complete", i + 1, len(combinations))

    df1 = pd.DataFrame(phase1)
    df1 = df1.sort_values("total_pnl", ascending=False)
    return df1


def main():
    parser = argparse.ArgumentParser(description="PT Strategy Optimization")
    parser.add_argument("--data-dir", type=str, default="")
    parser.add_argument("--output", type=str, default="")
    args = parser.parse_args()

    results = run_optimization(args.data_dir)

    out_path = Path(args.output) if args.output else get_results_dir("optimizations") / "optimization_results.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    results.to_csv(out_path, index=False)

    print(f"\n=== Optimization Complete ===")
    print(f"Top 5 by PnL:")
    print(results.head(5).to_string(index=False))
    print(f"\nResults saved to {out_path}")


if __name__ == "__main__":
    main()
