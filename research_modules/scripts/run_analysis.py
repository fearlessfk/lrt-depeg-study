#!/usr/bin/env python3
"""Run all research modules on a given PT position.

Usage:
    python scripts/run_analysis.py --pt-price 0.95 --dte 90
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from fixed_income_research.credit_analysis import credit_spread_analysis
from fixed_income_research.pt_pricing import breakeven_analysis, pt_duration_convexity
from fixed_income_research.mdd_simulation import simulate_mdd
from fixed_income_research.stress_testing import run_all_scenarios
from fixed_income_shared.logging_setup import setup_logging

log = setup_logging("run_analysis")


def main():
    parser = argparse.ArgumentParser(description="PT Research Analysis")
    parser.add_argument("--pt-price", type=float, required=True, help="Current PT price")
    parser.add_argument("--dte", type=float, required=True, help="Days to expiry")
    parser.add_argument("--notional", type=float, default=10000.0, help="Position notional (USD)")
    parser.add_argument("--output", type=str, default="", help="Output JSON path")
    args = parser.parse_args()

    results = {}

    # PT pricing basics
    dc = pt_duration_convexity(args.pt_price, args.dte)
    results["duration_convexity"] = dc
    print(f"\nDuration: {dc.get('modified_duration', 'N/A')}")
    print(f"Convexity: {dc.get('convexity', 'N/A')}")

    # Credit analysis
    ca = credit_spread_analysis(args.pt_price, args.dte)
    results["credit_analysis"] = ca
    print(f"\nCredit spread: {ca.get('credit_spread_pct', 'N/A')}%")
    print(f"Implied PD: {ca.get('implied_PD_pct', 'N/A')}%")

    # Stress tests
    st = run_all_scenarios(args.pt_price, args.dte, args.notional)
    results["stress_test"] = st.to_dict("records")
    print(f"\nStress test scenarios:")
    for _, row in st.iterrows():
        print(f"  {row['scenario']}: {row['loss_pct']:.2f}% loss ($ {row['loss_usd']:.2f})")

    # Output
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w") as f:
            json.dump(results, f, indent=2, default=str)
        print(f"\nResults saved to {out_path}")


if __name__ == "__main__":
    main()
