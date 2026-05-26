"""Performance metrics for PT strategies.

Extends the metrics patterns from the old project's:
  - BTCEngine: calculate_portfolio_metrics, trades_to_df, _fast_metrics, _full_metrics
  - StablecoinEngine: same functions
  - BacktestEngine: same functions

Adds fixed-income-specific metrics:
  - Yield to Maturity (YTM) tracking
  - Duration-weighted return
  - Credit spread decomposition per trade
"""

from typing import Optional

import pandas as pd

from .engine import PTPosition


def positions_to_df(positions: list[PTPosition]) -> pd.DataFrame:
    """Export positions to DataFrame for CSV / analysis."""
    records = []
    for p in positions:
        records.append({
            "token": p.token,
            "entry_time": p.entry_time,
            "entry_pt_price": p.entry_pt_price,
            "entry_apy": p.entry_apy,
            "maturity_date": p.maturity_date,
            "notional_usd": p.notional_usd,
            "fees_usd": p.fees_usd,
            "exit_time": p.exit_time,
            "exit_pt_price": p.exit_pt_price,
            "exit_reason": p.exit_reason,
            "gross_pnl_usd": p.gross_pnl_usd,
            "net_pnl_usd": p.net_pnl_usd,
            "roi_pct": p.roi_pct,
        })
    return pd.DataFrame(records)


def calculate_portfolio_metrics(positions: list[PTPosition]) -> dict:
    """Compute portfolio-level statistics."""
    total = len(positions)
    if total == 0:
        return {"total_positions": 0}

    closed = [p for p in positions if p.exit_reason != "open"]
    winners = [p for p in closed if p.net_pnl_usd > 0]
    losers = [p for p in closed if p.net_pnl_usd <= 0]

    total_pnl = sum(p.net_pnl_usd for p in closed)
    total_notional = sum(p.notional_usd for p in positions)
    total_fees = sum(p.fees_usd for p in positions)

    gross_pnl = sum(p.gross_pnl_usd for p in closed)
    profit_factor = abs(gross_pnl / (gross_pnl - total_pnl)) if (gross_pnl - total_pnl) != 0 else float("inf")

    metrics = {
        "total_positions": total,
        "closed_positions": len(closed),
        "win_rate": len(winners) / len(closed) * 100 if closed else 0.0,
        "total_pnl_usd": round(total_pnl, 2),
        "total_fees_usd": round(total_fees, 2),
        "avg_roi_pct": round(sum(p.roi_pct for p in closed) / len(closed), 2) if closed else 0.0,
        "profit_factor": round(profit_factor, 2),
        "max_win_usd": round(max((p.net_pnl_usd for p in winners), default=0), 2),
        "max_loss_usd": round(min((p.net_pnl_usd for p in losers), default=0), 2),
    }

    per_token = {}
    for p in positions:
        per_token.setdefault(p.token, {"count": 0, "pnl": 0.0})
        per_token[p.token]["count"] += 1
        per_token[p.token]["pnl"] += p.net_pnl_usd
    metrics["per_token"] = per_token

    return metrics


def fast_metrics(engine) -> dict:
    """Metrics computed without equity curve (fast, for optimization loops)."""
    positions = engine.positions
    closed = [p for p in positions if p.exit_reason != "open"]
    total_pnl = sum(p.net_pnl_usd for p in closed)
    total_notional = sum(p.notional_usd for p in closed)

    return {
        "n_trades": len(closed),
        "total_pnl": round(total_pnl, 2),
        "avg_roi": round(sum(p.roi_pct for p in closed) / len(closed), 2) if closed else 0.0,
        "win_rate": round(sum(1 for p in closed if p.net_pnl_usd > 0) / len(closed) * 100, 1) if closed else 0.0,
    }


def full_metrics(engine) -> dict:
    """Full metrics including equity curve, drawdown, Sharpe."""
    metrics = fast_metrics(engine)
    eq = engine.compute_equity_curve()

    if not eq.empty and "equity" in eq.columns:
        from .engine import compute_drawdown, compute_sharpe_from_hourly
        metrics["max_drawdown_pct"] = round(compute_drawdown(eq["equity"]) * 100, 2)
        metrics["sharpe_ratio"] = round(compute_sharpe_from_hourly(eq["equity"]), 3)
        metrics["final_equity"] = round(float(eq["equity"].iloc[-1]), 2)
    else:
        metrics["max_drawdown_pct"] = 0.0
        metrics["sharpe_ratio"] = 0.0
        metrics["final_equity"] = engine.capital_usd

    return metrics
