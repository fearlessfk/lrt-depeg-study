"""
LRT Depeg 策略 — 鲁棒性测试

1. 样本外测试（2025-11 切分）
2. 敏感性分析（滑点、费率、资金费率）
3. 参数稳定性测试
4. 蒙特卡洛 bootstrap 路径模拟
"""
import logging, os, copy, itertools, time
from dataclasses import dataclass
import pandas as pd
import numpy as np
from backtest_engine import (
    BacktestEngine, TradeConfig, calculate_portfolio_metrics, trades_to_df,
    compute_drawdown, compute_sharpe_from_hourly,
)

log = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(__file__)
DATA_DIR = os.path.join(BASE_DIR, "data")
RESULT_DIR = os.path.join(BASE_DIR, "results")

# 最优参数（来自 optimization_results.csv Top）
BEST_CONFIG = TradeConfig(
    entry_threshold=-0.12,
    exit_threshold=-0.01,
    max_holding_hours=168,
    batch_ratios=(0.4, 0.3, 0.3),
    leverage=1.5,
)

# ── 1. 样本外测试 ──

def run_sample_split(split_date: str = "2025-11-01", config: TradeConfig = BEST_CONFIG):
    """按时间切分：in-sample vs out-of-sample"""
    log.info("=" * 60)
    log.info("1. Sample Split Test")
    log.info(f"Split: {split_date}")
    log.info("=" * 60)

    full = pd.read_csv(os.path.join(DATA_DIR, "lrt_prices_hourly.csv"), parse_dates=["timestamp"])
    in_sample = full[full["timestamp"] < split_date]
    out_sample = full[full["timestamp"] >= split_date]

    log.info(f"  In-sample:  {in_sample['timestamp'].min().date()} → {in_sample['timestamp'].max().date()} "
             f"({len(in_sample)} rows)")
    log.info(f"  Out-of-sample: {out_sample['timestamp'].min().date()} → {out_sample['timestamp'].max().date()} "
             f"({len(out_sample)} rows)")

    results = {}
    for label, subset in [("in_sample", in_sample), ("out_of_sample", out_sample)]:
        fname = f"lrt_prices_{label}.csv"
        tmp_path = os.path.join(RESULT_DIR, fname)
        subset.to_csv(tmp_path, index=False)

        eng = BacktestEngine(config)
        eng.load_data(prices_path=tmp_path)
        eng.run()

        metrics = calculate_portfolio_metrics(eng.results)
        eq = eng.compute_equity_curve()
        dd = compute_drawdown(eq["equity_eth"]) if not eq.empty else 0
        sharpe = compute_sharpe_from_hourly(eq["equity_eth"]) if not eq.empty else 0

        results[label] = {
            "trades": len(eng.results),
            "closed": metrics.get("closed_trades", 0),
            "pnl_usd": round(metrics.get("total_pnl_usd", 0), 2),
            "win_rate": round(metrics.get("win_rate_pct", 0), 1),
            "sharpe": round(sharpe, 4),
            "max_dd_pct": round(dd, 2),
            "exit_tp": metrics.get("exit_reasons", {}).get("take_profit", 0),
            "exit_ts": metrics.get("exit_reasons", {}).get("time_stop", 0),
        }
        log.info(f"  {label}: {results[label]}")

    os.remove(tmp_path)  # cleanup
    return results


# ── 2. 敏感性分析 ──

SENSITIVITY_SCENARIOS = {
    "baseline": {},
    "slippage_2x": {"slippage": 0.004},
    "slippage_5x": {"slippage": 0.010},
    "dex_fee_2x": {"dex_fee": 0.006},
    "gas_3x": {"gas_usd": 45.0},
    "max_hold_120h": {"max_holding_hours": 120},
    "max_hold_72h": {"max_holding_hours": 72},
}


def run_sensitivity(config: TradeConfig = BEST_CONFIG):
    """敏感性分析：逐个调整参数"""
    log.info("=" * 60)
    log.info("2. Sensitivity Analysis")
    log.info("=" * 60)

    results = []
    for scenario, overrides in SENSITIVITY_SCENARIOS.items():
        cfg = copy.deepcopy(config)
        for k, v in overrides.items():
            setattr(cfg, k, v)

        eng = BacktestEngine(cfg)
        eng.load_data()
        eng.run()
        metrics = calculate_portfolio_metrics(eng.results)
        eq = eng.compute_equity_curve()
        dd = compute_drawdown(eq["equity_eth"]) if not eq.empty else 0

        results.append({
            "scenario": scenario,
            "total_pnl_usd": round(metrics.get("total_pnl_usd", 0), 2),
            "trades": metrics.get("closed_trades", 0),
            "win_rate": round(metrics.get("win_rate_pct", 0), 1),
            "max_dd_pct": round(dd, 2),
            "avg_hold_hours": round(metrics.get("avg_holding_hours", 0), 1),
        })
        log.info(f"  {scenario:20s}  PnL=${results[-1]['total_pnl_usd']:>8.0f}  "
                 f"DD={results[-1]['max_dd_pct']:.1f}%  "
                 f"WR={results[-1]['win_rate']:.0f}%  "
                 f"Trades={results[-1]['trades']}")

    return pd.DataFrame(results)


# ── 3. 参数稳定性 ──

def run_param_stability(config: TradeConfig = BEST_CONFIG):
    """围绕最优参数做局部参数扰动测试"""
    log.info("=" * 60)
    log.info("3. Parameter Stability (local perturbation)")
    log.info("=" * 60)

    variants = [
        ("entry_+1%",  {"entry_threshold": config.entry_threshold + 0.01}),
        ("entry_-1%",  {"entry_threshold": config.entry_threshold - 0.01}),
        ("exit_+0.5%", {"exit_threshold": config.exit_threshold + 0.005}),
        ("exit_-0.5%", {"exit_threshold": config.exit_threshold - 0.005}),
        ("hold_-24h",  {"max_holding_hours": config.max_holding_hours - 24}),
        ("hold_+24h",  {"max_holding_hours": config.max_holding_hours + 24}),
        ("lev_1.0x",   {"leverage": 1.0}),
        ("lev_2.0x",   {"leverage": 2.0}),
        ("batch_single", {"batch_ratios": (1.0,)}),
        ("batch_2part",  {"batch_ratios": (0.5, 0.5)}),
    ]

    results = []
    for label, overrides in variants:
        cfg = copy.deepcopy(config)
        for k, v in overrides.items():
            setattr(cfg, k, v)

        eng = BacktestEngine(cfg)
        eng.load_data()
        eng.run()
        metrics = calculate_portfolio_metrics(eng.results)
        eq = eng.compute_equity_curve()
        dd = compute_drawdown(eq["equity_eth"]) if not eq.empty else 0
        sharpe = compute_sharpe_from_hourly(eq["equity_eth"]) if not eq.empty else 0

        results.append({
            "variant": label,
            "total_pnl_usd": round(metrics.get("total_pnl_usd", 0), 2),
            "sharpe": round(sharpe, 4),
            "max_dd_pct": round(dd, 2),
            "trades": metrics.get("closed_trades", 0),
            "win_rate": round(metrics.get("win_rate_pct", 0), 1),
            "return_pct": round((eq["equity_eth"].iloc[-1] / eq["equity_eth"].iloc[0] - 1) * 100, 2)
            if not eq.empty else 0,
        })
        log.info(f"  {label:20s}  PnL=${results[-1]['total_pnl_usd']:>8.0f}  "
                 f"Sharpe={results[-1]['sharpe']:.2f}  "
                 f"DD={results[-1]['max_dd_pct']:.1f}%  "
                 f"Ret={results[-1]['return_pct']:.1f}%")

    return pd.DataFrame(results)


# ── 4. 蒙特卡洛 Bootstrap ──

def run_monte_carlo(n_simulations: int = 200, config: TradeConfig = BEST_CONFIG):
    """蒙特卡洛：对合成比率做随机种子扰动，模拟不同市场路径"""
    log.info("=" * 60)
    log.info(f"4. Monte Carlo ({n_simulations} simulations)")
    log.info("=" * 60)

    np.random.seed(42)
    base_ratios = pd.read_csv(os.path.join(DATA_DIR, "lrt_ratios_hourly.csv"),
                               parse_dates=["timestamp"])

    # 提取非事件期间的噪声统计量
    pnl_results = []
    seeds = np.random.randint(0, 10000, n_simulations)

    for i, seed in enumerate(seeds):
        # 用不同种子扰动比率（保持事件结构不变，只加噪声）
        noise = np.random.normal(0, 0.0005, size=len(base_ratios))
        perturbed = base_ratios["ratio"].values * (1.0 + noise * 0.3)  # 30% 噪声幅度

        df = base_ratios.copy()
        df["ratio"] = perturbed
        tmp_ratios = os.path.join(RESULT_DIR, "_mc_ratios.csv")
        df.to_csv(tmp_ratios, index=False)

        # 用扰动后的比率运行回测
        # 需要重建 lrt_prices_hourly.csv → 直接加载原始数据然后替换比率
        full = pd.read_csv(os.path.join(DATA_DIR, "lrt_prices_hourly.csv"), parse_dates=["timestamp"])
        mc = full.copy()
        # 合并扰动比率
        ratio_map = df.set_index(["timestamp", "token"])["ratio"]
        mc["ratio"] = mc.apply(lambda r: ratio_map.loc[(r["timestamp"], r["token"])], axis=1)
        mc["lrt_price"] = (mc["eth_price"] * mc["ratio"]).round(4)
        mc["depeg_pct"] = ((mc["ratio"] - 1.0) * 100).round(4)

        tmp_prices = os.path.join(RESULT_DIR, "_mc_prices.csv")
        mc.to_csv(tmp_prices, index=False)

        eng = BacktestEngine(config)
        eng.load_data(prices_path=tmp_prices)
        eng.run()
        metrics = calculate_portfolio_metrics(eng.results)
        eq = eng.compute_equity_curve()
        dd = compute_drawdown(eq["equity_eth"]) if not eq.empty else 0
        ret = (eq["equity_eth"].iloc[-1] / eq["equity_eth"].iloc[0] - 1) * 100 if not eq.empty else 0

        pnl_results.append({
            "seed": int(seed),
            "return_pct": round(ret, 2),
            "max_dd_pct": round(dd, 2),
            "trades": metrics.get("closed_trades", 0),
        })

        if (i + 1) % 40 == 0:
            log.info(f"  [{i+1}/{n_simulations}]")

    # 清理临时文件
    for f in ["_mc_ratios.csv", "_mc_prices.csv"]:
        p = os.path.join(RESULT_DIR, f)
        if os.path.exists(p):
            os.remove(p)

    df = pd.DataFrame(pnl_results)
    if not df.empty:
        log.info(f"\n  MC Results ({n_simulations} sims):")
        log.info(f"    Return: mean={df['return_pct'].mean():.2f}%, "
                 f"median={df['return_pct'].median():.2f}%, "
                 f"std={df['return_pct'].std():.2f}%")
        log.info(f"    DD: mean={df['max_dd_pct'].mean():.2f}%, "
                 f"p95={df['max_dd_pct'].quantile(0.95):.2f}%")
        log.info(f"    Trades: mean={df['trades'].mean():.1f}")

    return df


# ── 主入口 ──

def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    log.info("LRT Depeg — Robustness Tests")
    log.info(f"Config: entry={BEST_CONFIG.entry_threshold:.0%}, "
             f"exit={BEST_CONFIG.exit_threshold:.0%}, "
             f"hold={BEST_CONFIG.max_holding_hours}h, "
             f"lev={BEST_CONFIG.leverage:.1f}x")

    # 1. Sample split
    split = run_sample_split()
    pd.DataFrame([split]).to_csv(os.path.join(RESULT_DIR, "robust_sample_split.csv"), index=False)

    # 2. Sensitivity
    sensitivity = run_sensitivity()
    sensitivity.to_csv(os.path.join(RESULT_DIR, "robust_sensitivity.csv"), index=False)

    # 3. Parameter stability
    stability = run_param_stability()
    stability.to_csv(os.path.join(RESULT_DIR, "robust_stability.csv"), index=False)

    # 4. Monte Carlo
    mc = run_monte_carlo(n_simulations=100)
    mc.to_csv(os.path.join(RESULT_DIR, "robust_monte_carlo.csv"), index=False)

    log.info("\nAll robustness tests complete → results/")


if __name__ == "__main__":
    main()
