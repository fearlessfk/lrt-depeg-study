"""
LRT Depeg 策略 — 参数优化（网格搜索）

两阶段：
  Phase 1 — 全网格搜索：PnL / Win Rate（无权益曲线，~0.3s/组合）
  Phase 2 — Top 20 精细排序：权益曲线 → Drawdown + Sharpe
"""
import logging, os, itertools, time
import pandas as pd
import numpy as np
from backtest_engine import (
    BacktestEngine, TradeConfig, calculate_portfolio_metrics, trades_to_df,
    compute_drawdown, compute_sharpe_from_hourly,
)

log = logging.getLogger(__name__)
BASE_DIR = os.path.dirname(__file__)
RESULT_DIR = os.path.join(BASE_DIR, "results")
DATA_DIR = os.path.join(BASE_DIR, "data")

SEARCH_SPACE = {
    "entry_threshold": [-0.03, -0.05, -0.08, -0.10, -0.12],
    "exit_threshold": [-0.01, -0.02, -0.03],
    "max_holding_hours": [120, 168, 240],
    "batch_ratios": [(1.0,), (0.5, 0.5), (0.4, 0.3, 0.3)],
    "leverage": [1.0, 1.5, 2.0],
}


def _engine_for(cfg: TradeConfig) -> BacktestEngine:
    eng = BacktestEngine(cfg)
    eng.load_data()
    return eng


def _fast_metrics(eng: BacktestEngine) -> dict:
    """Phase 1: 快速指标（无权益曲线）"""
    trades = eng.results
    closed = [t for t in trades if t.exit_reason != "open"]
    wins = [t for t in closed if t.net_pnl_usd > 0]
    losses = [t for t in closed if t.net_pnl_usd <= 0]

    total_pnl = sum(t.net_pnl_usd for t in closed) if closed else 0
    max_single_loss = min((t.net_pnl_usd for t in closed), default=0)

    return {
        "total_trades": len(closed),
        "win_rate_pct": round(len(wins) / len(closed) * 100, 1) if closed else 0,
        "total_pnl_usd": round(total_pnl, 2),
        "max_single_loss_usd": round(max_single_loss, 2),
        "avg_holding_hours": round(sum(t.holding_hours for t in closed) / len(closed), 1) if closed else 0,
        "exit_take_profit": sum(1 for t in closed if t.exit_reason == "take_profit"),
        "exit_time_stop": sum(1 for t in closed if t.exit_reason == "time_stop"),
        "profit_factor": round(
            abs(sum(t.net_pnl_usd for t in wins) / sum(abs(t.net_pnl_usd) for t in losses)), 2
        ) if losses and sum(abs(t.net_pnl_usd) for t in losses) > 0 else float("inf") if wins else 0,
    }


def _full_metrics(eng: BacktestEngine) -> dict:
    """Phase 2: 带权益曲线的完整指标"""
    m = _fast_metrics(eng)
    eq = eng.compute_equity_curve()
    if not eq.empty:
        m["max_drawdown_pct"] = round(compute_drawdown(eq["equity_eth"]), 2)
        m["sharpe_annual"] = round(compute_sharpe_from_hourly(eq["equity_eth"]), 4)
        start_eq = eq["equity_eth"].iloc[0]
        end_eq = eq["equity_eth"].iloc[-1]
        m["total_return_pct"] = round((end_eq / start_eq - 1) * 100, 2) if start_eq > 0 else 0
    else:
        m["max_drawdown_pct"] = 0
        m["sharpe_annual"] = 0
        m["total_return_pct"] = 0
    return m


def phase1_grid() -> pd.DataFrame:
    """Phase 1: 网格搜索（快速指标）"""
    space = SEARCH_SPACE
    keys = list(space.keys())
    combos = list(itertools.product(*space.values()))
    log.info(f"Phase 1: {len(combos)} combos")

    rows = []
    start = time.time()
    for i, vals in enumerate(combos):
        params = dict(zip(keys, vals))
        cfg = TradeConfig(**params)
        try:
            eng = _engine_for(cfg)
            eng.run()
            m = _fast_metrics(eng)
        except Exception as e:
            log.warning(f"  SKIP [{i+1}]: {params} — {e}")
            continue
        m.update(params)
        m["entry_pct"] = round(params["entry_threshold"] * 100, 1)
        m["exit_pct"] = round(params["exit_threshold"] * 100, 1)
        m["batch_scheme"] = str(params["batch_ratios"])
        rows.append(m)
        if (i + 1) % 60 == 0:
            log.info(f"  [{i+1}/{len(combos)}] {time.time()-start:.0f}s")

    df = pd.DataFrame(rows)
    return df


def phase2_rank(df: pd.DataFrame, top_n: int = 20) -> pd.DataFrame:
    """Phase 2: Top N 组合的精细排序"""
    # 初筛：有正 PnL 且至少 1 笔交易
    viable = df[(df["total_pnl_usd"] > 0) & (df["total_trades"] >= 1)].copy()
    # PnL/|max_loss| 作为初排指标
    viable["pnl_loss_ratio"] = viable.apply(
        lambda r: r["total_pnl_usd"] / abs(r["max_single_loss_usd"])
        if r["max_single_loss_usd"] < 0 else r["total_pnl_usd"] * 10, axis=1
    )
    viable = viable.sort_values("pnl_loss_ratio", ascending=False)
    candidates = viable.head(top_n)

    log.info(f"\nPhase 2: computing equity curves for top {len(candidates)}...")
    full_rows = []
    for idx, row in candidates.iterrows():
        params = {
            "entry_threshold": row["entry_threshold"],
            "exit_threshold": row["exit_threshold"],
            "max_holding_hours": int(row["max_holding_hours"]),
            "batch_ratios": row["batch_ratios"],
            "leverage": row["leverage"],
        }
        try:
            eng = _engine_for(TradeConfig(**params))
            eng.run()
            m = _full_metrics(eng)
            m.update(params)
            m["entry_pct"] = row["entry_pct"]
            m["exit_pct"] = row["exit_pct"]
            m["batch_scheme"] = row["batch_scheme"]
            full_rows.append(m)
        except Exception as e:
            log.warning(f"  SKIP {params}: {e}")

    full = pd.DataFrame(full_rows)
    if full.empty:
        return full

    # 约束过滤
    full = full[full["max_drawdown_pct"] < 30.0]
    full = full.sort_values("sharpe_annual", ascending=False).reset_index(drop=True)
    full["rank"] = range(1, len(full) + 1)
    return full


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    log.info("=" * 60)
    log.info("LRT Depeg — Grid Search Optimization")
    log.info("=" * 60)

    # Phase 1
    df1 = phase1_grid()
    df1.to_csv(os.path.join(RESULT_DIR, "optim_phase1.csv"), index=False)
    log.info(f"\nPhase 1 done: {len(df1)} results → optim_phase1.csv")

    # Phase 2
    df2 = phase2_rank(df1, top_n=30)
    if df2.empty:
        log.warning("No viable parameter sets passed constraints.")
        return

    df2.to_csv(os.path.join(RESULT_DIR, "optimization_results.csv"), index=False)
    log.info(f"\nFinal ranking → optimization_results.csv")

    cols = ["rank", "entry_pct", "exit_pct", "max_holding_hours",
            "batch_scheme", "leverage", "total_trades", "win_rate_pct",
            "total_pnl_usd", "total_return_pct", "sharpe_annual", "max_drawdown_pct"]
    top = df2.head(10)[cols]
    log.info("\nTop 10 (by Sharpe, DD < 30%):")
    for _, r in top.iterrows():
        log.info(
            f"  #{r['rank']:2d}  entry={r['entry_pct']:+.0f}% "
            f"exit={r['exit_pct']:+.0f}% "
            f"hold={int(r['max_holding_hours'])}h "
            f"lev={r['leverage']:.1f}x "
            f"batch={r['batch_scheme']} "
            f"Return={r['total_return_pct']:>5.1f}%  "
            f"PnL=${r['total_pnl_usd']:>8.0f}  "
            f"Sharpe={r['sharpe_annual']:.2f}  "
            f"DD={r['max_drawdown_pct']:.1f}%  "
            f"WR={r['win_rate_pct']:.0f}%"
        )


if __name__ == "__main__":
    main()
