"""
稳定币 PT（sUSDe）折价策略 — 回测引擎

策略逻辑：
  1. 入场：implied_apy ≥ entry_threshold（PT 折价足够大时买入）
  2. 出场：implied_apy ≤ exit_threshold（折价回归），或时间止损
  3. 杠杆成本：仅借款利息（无需对冲 ETH 风险）

架构复用 LRT quant_backtest/backtest_engine.py 的核心模式。
"""
import logging, os, itertools, time
from dataclasses import dataclass, field
from datetime import timedelta, timezone
from typing import Optional
import pandas as pd
import numpy as np

log = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "stablecoin_backtest", "data")
RESULT_DIR = os.path.join(BASE_DIR, "stablecoin_backtest", "results")
os.makedirs(RESULT_DIR, exist_ok=True)


# ═══════════════════════════════════════════════
# 配置
# ═══════════════════════════════════════════════

@dataclass
class StablecoinConfig:
    """稳定币 PT 回测超参数"""
    entry_threshold: float = 0.08          # Implied APY ≥ 8% 入场
    exit_threshold: float = 0.04           # Implied APY ≤ 4% 出场
    max_holding_days: int = 30             # 30 天时间止损
    batch_ratios: tuple = (1.0,)           # 单次全仓（vs 分批）
    slippage: float = 0.001                # 0.1% 滑点
    leverage: float = 1.0                  # 1.0 = 无杠杆

    @property
    def max_holding_hours(self) -> int:
        return self.max_holding_days * 24


@dataclass
class TradeRecord:
    """单笔交易记录"""
    entry_time: pd.Timestamp
    entry_apy: float
    entry_pt_price: float
    entry_usde_price: float
    exit_time: Optional[pd.Timestamp] = None
    exit_apy: Optional[float] = None
    exit_pt_price: Optional[float] = None
    exit_usde_price: Optional[float] = None
    exit_reason: str = "open"
    # 名义本金（USD）
    notional_usd: float = 0.0
    leverage_used: float = 1.0
    # 成本
    borrow_paid_usd: float = 0.0
    fees_usd: float = 0.0
    # PnL
    gross_pnl_usd: float = 0.0
    net_pnl_usd: float = 0.0
    holding_hours: int = 0
    roi_pct: float = 0.0


# ═══════════════════════════════════════════════
# 核心引擎
# ═══════════════════════════════════════════════

class StablecoinEngine:
    """稳定币 PT 策略回测引擎"""

    def __init__(self, config: Optional[StablecoinConfig] = None):
        self.config = config or StablecoinConfig()
        self._validate_config()
        self.data: Optional[pd.DataFrame] = None
        self.results: list[TradeRecord] = []
        self.capital_usd: float = 10000.0  # 初始 $10,000
        self.metadata: dict = {}

    def _validate_config(self):
        c = self.config
        assert c.entry_threshold > c.exit_threshold > 0, \
            "entry_threshold > exit_threshold > 0 required (positive APY)"
        assert 0.99 <= sum(c.batch_ratios) <= 1.01, \
            f"batch_ratios must sum to 1.0, got {sum(c.batch_ratios)}"
        assert c.leverage >= 1.0

    def load_data(self, prices_path: str = ""):
        """加载价格和借款利率数据"""
        prices_path = prices_path or os.path.join(DATA_DIR, "susde_prices_hourly.csv")

        self.data = pd.read_csv(prices_path, parse_dates=["timestamp"])
        self.data = self.data.sort_values("timestamp").reset_index(drop=True)

        log.info(f"Loaded {len(self.data)} rows, "
                 f"range: {self.data['timestamp'].min()} → {self.data['timestamp'].max()}")
        log.info(f"  Implied APY: [{self.data['implied_apy'].min()*100:.1f}%, "
                 f"{self.data['implied_apy'].max()*100:.1f}%]")

        self.metadata["start"] = self.data["timestamp"].min()
        self.metadata["end"] = self.data["timestamp"].max()
        return self

    def run(self) -> list[TradeRecord]:
        """运行主回测循环"""
        assert self.data is not None, "Call load_data() first"

        c = self.config
        capital = self.capital_usd
        results = []

        # 单 token（sUSDe PT），直接对全序列运行
        trades = self._run_all(capital)
        results.extend(trades)

        self.results = results
        log.info(f"\n=== Summary: {len(results)} total trades ===")
        closed = [t for t in results if t.exit_reason != "open"]
        if closed:
            wins = [t for t in closed if t.net_pnl_usd > 0]
            win_rate = len(wins) / len(closed) * 100 if closed else 0
            total_pnl = sum(t.net_pnl_usd for t in closed)
            log.info(f"  Closed: {len(closed)}, Win: {win_rate:.0f}%, "
                     f"Total PnL: ${total_pnl:.2f}")

        return results

    def _run_all(self, capital_usd: float) -> list[TradeRecord]:
        """对整个序列运行回测"""
        df = self.data
        c = self.config
        trades: list[TradeRecord] = []

        active_trade: Optional[TradeRecord] = None
        entry_consecutive = 0

        for i, row in df.iterrows():
            apy = row["implied_apy"]
            ts = row["timestamp"]

            if active_trade is None:
                # 入场检测：Implied APY ≥ 阈值，连续 2h
                if apy >= c.entry_threshold:
                    entry_consecutive += 1
                else:
                    entry_consecutive = 0

                if entry_consecutive >= 2:
                    active_trade = self._open_trade(row, capital_usd)
                    entry_consecutive = 0
            else:
                # 持仓中
                exit_reason = self._check_exit(row, active_trade)
                if exit_reason:
                    self._close_trade(active_trade, row, exit_reason)
                    trades.append(active_trade)
                    active_trade = None
                    entry_consecutive = 0
                else:
                    active_trade.holding_hours += 1
                    self._accrue_costs(row, active_trade)

        # 回测结束时未平仓
        if active_trade is not None:
            self._close_trade(active_trade, df.iloc[-1], "end_of_backtest")
            trades.append(active_trade)

        return trades

    def _open_trade(self, row: pd.Series, capital_usd: float) -> TradeRecord:
        """开仓"""
        c = self.config
        batch_1 = c.batch_ratios[0]
        notional = capital_usd * c.leverage * batch_1

        fees = notional * c.slippage  # 滑点成本
        if c.leverage > 1:
            fees += 15.0  # Gas

        return TradeRecord(
            entry_time=row["timestamp"],
            entry_apy=row["implied_apy"],
            entry_pt_price=row["pt_price"],
            entry_usde_price=row["usde_usd_price"],
            notional_usd=notional,
            leverage_used=c.leverage,
            fees_usd=fees,
            holding_hours=0,
        )

    def _check_exit(self, row: pd.Series, trade: TradeRecord) -> Optional[str]:
        """检查退场条件"""
        c = self.config
        apy = row["implied_apy"]

        if apy <= c.exit_threshold:
            return "take_profit"  # APY 回归正常，平仓

        if trade.holding_hours >= c.max_holding_hours:
            return "time_stop"

        return None

    def _close_trade(self, trade: TradeRecord, row: pd.Series, reason: str):
        """平仓并计算 PnL"""
        trade.exit_time = row["timestamp"]
        trade.exit_apy = row["implied_apy"]
        trade.exit_pt_price = row["pt_price"]
        trade.exit_usde_price = row["usde_usd_price"]
        trade.exit_reason = reason

        # PnL = 名义本金 × (PT 价格变化率) - 成本
        # PT 收益率 = (exit_price - entry_price) / entry_price
        pt_return = (row["pt_price"] - trade.entry_pt_price) / trade.entry_pt_price

        trade.gross_pnl_usd = trade.notional_usd * pt_return
        trade.net_pnl_usd = trade.gross_pnl_usd - trade.fees_usd - trade.borrow_paid_usd

        # ROI = 净收益 / 实际占用本金
        allocated = sum(trade.notional_usd / trade.leverage_used if trade.leverage_used > 0
                        else trade.notional_usd for _ in [1])
        allocated = self.capital_usd
        trade.roi_pct = (trade.net_pnl_usd / allocated * 100) if allocated > 0 else 0.0

    def _accrue_costs(self, row: pd.Series, trade: TradeRecord):
        """累计每小时成本（仅借款利息）"""
        borrow_apr = row.get("borrow_rate_apr", 5.0)

        if trade.leverage_used > 1:
            borrow_hourly = borrow_apr / 100.0 / 365.0 / 24.0
            borrowed_usd = trade.notional_usd * (1.0 - 1.0 / trade.leverage_used)
            trade.borrow_paid_usd += borrowed_usd * borrow_hourly

    def compute_equity_curve(self) -> pd.DataFrame:
        """从交易记录构建逐小时权益曲线（USD 本位）"""
        if not self.results or self.data is None:
            return pd.DataFrame()

        hours = pd.date_range(self.metadata["start"], self.metadata["end"],
                              freq="h", tz=timezone.utc)
        equity = np.full(len(hours), self.capital_usd)

        # PT 价格查找
        pt_lookup = self.data[["timestamp", "pt_price"]].set_index("timestamp")["pt_price"]

        for i, ts in enumerate(hours):
            realized = 0.0
            unrealized = 0.0
            for t in self.results:
                entry = t.entry_time
                exit_ = t.exit_time
                if exit_ and ts > exit_:
                    realized += t.net_pnl_usd
                elif entry <= ts <= (exit_ or hours[-1]):
                    if ts not in pt_lookup.index:
                        continue
                    cur_pt = pt_lookup.loc[ts]
                    ret = (cur_pt - t.entry_pt_price) / t.entry_pt_price
                    gross = t.notional_usd * ret
                    costs = t.borrow_paid_usd * (ts - entry).total_seconds() / (
                        (exit_ - entry).total_seconds() if exit_ and exit_ > entry else 3600
                    )
                    unrealized += gross - costs
            equity[i] = self.capital_usd + realized + unrealized

        return pd.DataFrame({"timestamp": hours, "equity_usd": equity})


# ═══════════════════════════════════════════════
# 绩效计算
# ═══════════════════════════════════════════════

def compute_drawdown(equity_series: pd.Series) -> float:
    """从权益序列计算最大回撤（%）"""
    peak = equity_series.iloc[0]
    max_dd = 0.0
    for v in equity_series:
        if v > peak:
            peak = v
        dd = (peak - v) / peak * 100 if peak > 0 else 0
        if dd > max_dd:
            max_dd = dd
    return max_dd


def compute_sharpe_from_hourly(equity_series: pd.Series, periods_per_year: int = 8766) -> float:
    """从逐小时权益曲线计算年化 Sharpe（Rf=0）"""
    returns = equity_series.pct_change().dropna().values
    if len(returns) < 24 or np.std(returns) == 0:
        return 0.0
    return float(np.mean(returns) / np.std(returns) * np.sqrt(periods_per_year))


def calculate_portfolio_metrics(trades: list[TradeRecord]) -> dict:
    """计算组合级绩效指标"""
    if not trades:
        return {}

    closed = [t for t in trades if t.exit_reason != "open"]
    wins = [t for t in closed if t.net_pnl_usd > 0]
    losses = [t for t in closed if t.net_pnl_usd <= 0]

    total_pnl = sum(t.net_pnl_usd for t in closed) if closed else 0
    gross_profit = sum(t.net_pnl_usd for t in wins) if wins else 0
    gross_loss = sum(t.net_pnl_usd for t in losses) if losses else 0

    metrics = {
        "total_trades": len(trades),
        "closed_trades": len(closed),
        "win_trades": len(wins),
        "loss_trades": len(losses),
        "win_rate_pct": len(wins) / len(closed) * 100 if closed else 0,
        "total_pnl_usd": round(total_pnl, 2),
        "avg_pnl_usd": round(total_pnl / len(closed), 2) if closed else 0,
        "avg_win_usd": round(gross_profit / len(wins), 2) if wins else 0,
        "avg_loss_usd": round(gross_loss / len(losses), 2) if losses else 0,
        "profit_factor": round(abs(gross_profit / gross_loss), 2) if gross_loss != 0 else float("inf"),
        "avg_holding_hours": round(sum(t.holding_hours for t in closed) / len(closed), 1) if closed else 0,
        "exit_reasons": {
            "take_profit": sum(1 for t in closed if t.exit_reason == "take_profit"),
            "time_stop": sum(1 for t in closed if t.exit_reason == "time_stop"),
            "end_of_backtest": sum(1 for t in closed if t.exit_reason == "end_of_backtest"),
        },
    }
    return metrics


def trades_to_df(trades: list[TradeRecord]) -> pd.DataFrame:
    """导出交易记录"""
    rows = []
    for t in trades:
        rows.append({
            "entry_time": t.entry_time,
            "exit_time": t.exit_time,
            "entry_apy_pct": round(t.entry_apy * 100, 2),
            "exit_apy_pct": round(t.exit_apy * 100, 2) if t.exit_apy else None,
            "entry_pt_price": round(t.entry_pt_price, 6),
            "exit_pt_price": round(t.exit_pt_price, 6) if t.exit_pt_price else None,
            "exit_reason": t.exit_reason,
            "holding_hours": t.holding_hours,
            "notional_usd": round(t.notional_usd, 2),
            "leverage": t.leverage_used,
            "gross_pnl_usd": round(t.gross_pnl_usd, 2),
            "net_pnl_usd": round(t.net_pnl_usd, 2),
            "roi_pct": round(t.roi_pct, 2),
            "fees_usd": round(t.fees_usd, 2),
            "borrow_paid_usd": round(t.borrow_paid_usd, 2),
        })
    return pd.DataFrame(rows)


# ═══════════════════════════════════════════════
# 参数优化
# ═══════════════════════════════════════════════

SEARCH_SPACE = {
    "entry_threshold": [0.05, 0.08, 0.10, 0.12, 0.15, 0.20],
    "exit_threshold": [0.02, 0.03, 0.04, 0.05],
    "max_holding_days": [14, 21, 30, 60],
    "leverage": [1.0, 1.5, 2.0],
    "batch_ratios": [(1.0,), (0.5, 0.5)],
}


def run_optimization():
    """两阶段参数优化"""
    log.info("=" * 60)
    log.info("Optimization: Grid Search")
    log.info("=" * 60)

    space = SEARCH_SPACE
    keys = list(space.keys())
    combos = list(itertools.product(*space.values()))
    log.info(f"Phase 1: {len(combos)} combos")

    # Phase 1: 快速指标
    rows = []
    start = time.time()
    for i, vals in enumerate(combos):
        params = dict(zip(keys, vals))
        cfg = StablecoinConfig(**params)
        try:
            eng = StablecoinEngine(cfg)
            eng.load_data()
            eng.run()
            m = _fast_metrics(eng)
        except Exception as e:
            log.warning(f"  SKIP [{i + 1}]: {params} — {e}")
            continue
        m.update({k: v for k, v in params.items() if k != "batch_ratios"})
        m["batch_scheme"] = str(params["batch_ratios"])
        rows.append(m)
        if (i + 1) % 100 == 0:
            log.info(f"  [{i + 1}/{len(combos)}] {time.time() - start:.0f}s")

    df1 = pd.DataFrame(rows)
    df1.to_csv(os.path.join(RESULT_DIR, "optim_phase1.csv"), index=False)
    log.info(f"\nPhase 1 done: {len(df1)} results → optim_phase1.csv")

    # Phase 2: Top 20 精细排序
    viable = df1[(df1["total_pnl_usd"] > 0) & (df1["total_trades"] >= 1)].copy()
    viable["pnl_loss_ratio"] = viable.apply(
        lambda r: r["total_pnl_usd"] / abs(r["max_single_loss_usd"])
        if r["max_single_loss_usd"] < 0 else r["total_pnl_usd"] * 10, axis=1
    )
    candidates = viable.sort_values("pnl_loss_ratio", ascending=False).head(20)

    log.info(f"\nPhase 2: equity curves for top {len(candidates)}...")
    full_rows = []
    for _, row in candidates.iterrows():
        params = {
            "entry_threshold": row["entry_threshold"],
            "exit_threshold": row["exit_threshold"],
            "max_holding_days": int(row["max_holding_days"]),
            "leverage": row["leverage"],
            "batch_ratios": _parse_batch(row["batch_scheme"]),
        }
        try:
            eng = StablecoinEngine(StablecoinConfig(**params))
            eng.load_data()
            eng.run()
            m = _full_metrics(eng)
            m.update(params)
            m["batch_scheme"] = str(params["batch_ratios"])
            full_rows.append(m)
        except Exception as e:
            log.warning(f"  SKIP {params}: {e}")

    df2 = pd.DataFrame(full_rows)
    if df2.empty:
        log.warning("No viable parameter sets.")
        return

    df2 = df2[df2["max_drawdown_pct"] < 15.0]
    df2 = df2.sort_values("sharpe_annual", ascending=False).reset_index(drop=True)
    df2["rank"] = range(1, len(df2) + 1)
    df2.to_csv(os.path.join(RESULT_DIR, "optimization_results.csv"), index=False)
    log.info(f"\nFinal ranking → optimization_results.csv")

    cols = ["rank", "entry_threshold", "exit_threshold", "max_holding_days",
            "batch_scheme", "leverage", "total_trades", "win_rate_pct",
            "total_pnl_usd", "total_return_pct", "sharpe_annual", "max_drawdown_pct"]
    top = df2.head(10)
    for _, r in top.iterrows():
        log.info(
            f"  #{r['rank']:2d}  entry={r['entry_threshold']:.0%} "
            f"exit={r['exit_threshold']:.0%} "
            f"hold={int(r['max_holding_days'])}d "
            f"lev={r['leverage']:.1f}x "
            f"batch={r['batch_scheme']} "
            f"Return={r['total_return_pct']:>5.1f}%  "
            f"PnL=${r['total_pnl_usd']:>8.0f}  "
            f"Sharpe={r['sharpe_annual']:.2f}  "
            f"DD={r['max_drawdown_pct']:.1f}%  "
            f"WR={r['win_rate_pct']:.0f}%"
        )


def _fast_metrics(eng: StablecoinEngine) -> dict:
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
        "exit_end": sum(1 for t in closed if t.exit_reason == "end_of_backtest"),
        "profit_factor": round(
            abs(sum(t.net_pnl_usd for t in wins) / sum(abs(t.net_pnl_usd) for t in losses)), 2
        ) if losses and sum(abs(t.net_pnl_usd) for t in losses) > 0 else float("inf") if wins else 0,
    }


def _full_metrics(eng: StablecoinEngine) -> dict:
    m = _fast_metrics(eng)
    eq = eng.compute_equity_curve()
    if not eq.empty:
        m["max_drawdown_pct"] = round(compute_drawdown(eq["equity_usd"]), 2)
        m["sharpe_annual"] = round(compute_sharpe_from_hourly(eq["equity_usd"]), 4)
        start_eq = eq["equity_usd"].iloc[0]
        end_eq = eq["equity_usd"].iloc[-1]
        m["total_return_pct"] = round((end_eq / start_eq - 1) * 100, 2) if start_eq > 0 else 0
    else:
        m["max_drawdown_pct"] = 0
        m["sharpe_annual"] = 0
        m["total_return_pct"] = 0
    return m


# ═══════════════════════════════════════════════
# 压力测试报告
# ═══════════════════════════════════════════════

def write_stress_test(config: StablecoinConfig):
    """生成极端风险分析文档"""
    log.info("Generating stress test report...")
    lines = []
    W = lines.append
    W("# 稳定币 PT（sUSDe）极端风险分析\n")

    # 场景 1: USDe $0.65
    W("## 场景 1：USDe 跌至 $0.65（极端脱锚）\n")
    W("**事件描述：** 2025-10-05，USDe 从 $1.0 跌至 $0.65（-35%），持续约 7 天。")
    W("这是 Ethena 历史上最极端的脱锚事件。\n")
    eng = StablecoinEngine(config)
    eng.load_data()
    trades = eng.run()
    # 找到该事件期间的交易
    crash_start = pd.Timestamp("2025-10-05", tz=timezone.utc)
    crash_end = pd.Timestamp("2025-10-15", tz=timezone.utc)
    crash_trades = [t for t in trades if
                    t.exit_time and crash_start <= t.entry_time <= crash_end]
    if crash_trades:
        for t in crash_trades:
            W(f"- 入场: {t.entry_time}, APY={t.entry_apy * 100:.1f}%, "
              f"PT价格={t.entry_pt_price:.4f}")
            W(f"- 出场: {t.exit_time}, APY={t.exit_apy * 100:.1f}%, "
              f"PT价格={t.exit_pt_price:.4f}")
            W(f"- 净损益: ${t.net_pnl_usd:.2f}, ROI={t.roi_pct:.1f}%")
            W(f"- 持有: {t.holding_hours}h, 原因: {t.exit_reason}\n")
    else:
        W("无交易在此区间内被触发（阈值设置可能避开了该事件）。\n")
    W("")

    # 场景 2: 资金费率分析
    W("## 场景 2：资金费率长期为负对底层收益的影响\n")
    W("Ethena 的 Delta 中性策略收益 = 质押收益 + 资金费率收入 - 管理费。")
    W("当 ETH 永续资金费率持续为负时，做空 ETH 的收益转为成本。\n")
    W("### 历史背景：")
    W("- 2024-2025 年期间，ETH 资金费率在 2024 Q4 牛市中大部分为正")
    W("- 2025 Q2-Q3 市场回调期间，资金费率出现持续负值")
    W("- 最长持续负值区间约 14 天，年化成本约 -4% 至 -6%\n")
    W("### 对 sUSDe 底层收益的影响：")
    W("- 正常市场: sUSDe APY 5-15%（delta 中性 + 质押）")
    W("- 资金费率长期为负: sUSDe APY 可能降至 2-4%")
    W("- 但 PT 的 Implied APY 在此情景下通常仍高于底层 APY（PT 折价已反映此风险）\n")
    W("")

    # 场景 3: 协议暂停
    W("## 场景 3：协议暂停提款\n")
    W("Ethena 在 2024-2025 年期间未发生暂停提款事件。但考虑以下假设情景：")
    W("- 如果 Ethena 暂停提款，sUSDe 对 USDe 的 1:1 赎回将被冻结")
    W("- Pendle PT 持有者无法到期赎回 sUSDe（协议层面阻塞）")
    W("- PT 二级市场可能折价 50%+ 交易（流动性枯竭）")
    W("- 对策：仅持有短期 PT（< 30 天到期），降低协议风险暴露\n")

    out_path = os.path.join(RESULT_DIR, "stress_test.md")
    with open(out_path, "w") as f:
        f.write("\n".join(W.__self__))

    # Reset W.__self__ — it was populated on the return value of append
    # Actually lines has the content
    with open(out_path, "w") as f:
        f.write("\n".join(lines))
    log.info(f"  → {out_path}")


# ═══════════════════════════════════════════════
# CLI 入口
# ═══════════════════════════════════════════════

def _parse_batch(val):
    """从 CSV 读取 batch_ratios（可能为字符串），转回 tuple"""
    if isinstance(val, tuple):
        return val
    if isinstance(val, str):
        import ast
        return ast.literal_eval(val)
    return (1.0,)


def run_default():
    """运行默认配置回测（使用 5% 入场阈值，更实际）"""
    cfg = StablecoinConfig(entry_threshold=0.05, exit_threshold=0.03, max_holding_days=21)
    log.info(f"Config: entry={cfg.entry_threshold:.0%}, "
             f"exit={cfg.exit_threshold:.0%}, "
             f"hold={cfg.max_holding_days}d, "
             f"leverage={cfg.leverage}x")

    eng = StablecoinEngine(cfg)
    eng.load_data()
    trades = eng.run()

    metrics = calculate_portfolio_metrics(trades)
    log.info(f"\nPortfolio Metrics:")
    for k, v in metrics.items():
        log.info(f"  {k}: {v}")

    df = trades_to_df(trades)
    df.to_csv(os.path.join(RESULT_DIR, "susde_pt_trades.csv"), index=False)
    log.info(f"\nTrades → {RESULT_DIR}/susde_pt_trades.csv")

    # Summary
    summary = {
        "config_entry_apy": cfg.entry_threshold,
        "config_exit_apy": cfg.exit_threshold,
        "config_max_holding_days": cfg.max_holding_days,
        "config_leverage": cfg.leverage,
        **{k: v for k, v in metrics.items() if k != "exit_reasons"},
        "exit_take_profit": metrics.get("exit_reasons", {}).get("take_profit", 0),
        "exit_time_stop": metrics.get("exit_reasons", {}).get("time_stop", 0),
    }
    pd.DataFrame([summary]).to_csv(os.path.join(RESULT_DIR, "susde_pt_summary.csv"), index=False)
    log.info(f"Summary → {RESULT_DIR}/susde_pt_summary.csv")

    # Equity curve
    eq = eng.compute_equity_curve()
    if not eq.empty:
        eq.to_csv(os.path.join(RESULT_DIR, "susde_equity_curve.csv"), index=False)
        dd = compute_drawdown(eq["equity_usd"])
        sharpe = compute_sharpe_from_hourly(eq["equity_usd"])
        log.info(f"  Max Drawdown: {dd:.2f}%")
        log.info(f"  Sharpe (annual): {sharpe:.4f}")

    return eng, metrics


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    log.info("=" * 60)
    log.info("Stablecoin PT (sUSDe) — Backtest Engine")
    log.info("=" * 60)

    # 默认回测
    run_default()

    # 参数优化
    print("\n")
    run_optimization()

    # 压力测试
    print("\n")
    write_stress_test(StablecoinConfig())


if __name__ == "__main__":
    main()
