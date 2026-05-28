"""
LRT Depeg 收敛策略 — 量化回测引擎

策略逻辑：
  1. 入场：depeg_pct ≤ entry_threshold 连续 2h，当前无持仓
  2. 加仓：depeg 继续加深超过 add_level_1 / add_level_2
  3. 出场：止盈（depeg_pct ≥ exit_threshold）、时间止损（≥ max_holding_hours）

执行假设：
  - 用足额 ETH 买入折价 LRT（现货）
  - 做空等值 ETH 永续合约对冲 ETH 价格风险
  - 净收益 = depeg 收敛收益 - 资金费率 - 借款利率 - 手续费
"""
import logging, os
from dataclasses import dataclass, field
from datetime import timedelta, timezone
from typing import Optional
import pandas as pd
import numpy as np

log = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "quant_backtest", "data")
RESULT_DIR = os.path.join(BASE_DIR, "quant_backtest", "results")
os.makedirs(RESULT_DIR, exist_ok=True)


# ═══════════════════════════════════════════════
# 配置
# ═══════════════════════════════════════════════

@dataclass
class TradeConfig:
    """回测超参数"""
    # 信号阈值（负值 = depeg 折价）
    entry_threshold: float = -0.05        # -5%，入场
    exit_threshold: float = -0.02         # -2%，止盈出场
    max_holding_hours: int = 168          # 7 天时间止损
    # 加仓（相对入场 depeg 继续加深的百分点）
    add_level_1: float = -0.03            # 一级加仓
    add_level_2: float = -0.07            # 二级加仓
    batch_ratios: tuple = (0.4, 0.3, 0.3) # 40/30/30 分批
    # 交易成本
    slippage: float = 0.002               # 0.2% 滑点
    dex_fee: float = 0.003                # 0.3% DEX 手续费
    gas_usd: float = 15.0                 # Gas 每笔
    # 杠杆
    leverage: float = 1.0                 # 1.0 = 无杠杆
    # 持仓限制
    max_position_pct: float = 0.50        # 单币种仓位 ≤ 50%


@dataclass
class TradeRecord:
    """单笔交易记录"""
    token: str
    entry_time: pd.Timestamp
    entry_depeg: float
    entry_ratio: float
    entry_eth_price: float
    exit_time: Optional[pd.Timestamp] = None
    exit_depeg: Optional[float] = None
    exit_ratio: Optional[float] = None
    exit_eth_price: Optional[float] = None
    exit_reason: str = "open"
    # 分批详情
    batch_entry_depeg: list = field(default_factory=list)
    batch_ratios_used: list = field(default_factory=list)
    # 名义本金（ETH）
    notional_eth: float = 0.0
    leverage_used: float = 1.0
    # 成本
    fees_usd: float = 0.0
    funding_paid_usd: float = 0.0
    borrow_paid_usd: float = 0.0
    # PnL
    gross_pnl_usd: float = 0.0
    net_pnl_usd: float = 0.0
    gross_pnl_eth: float = 0.0
    net_pnl_eth: float = 0.0
    holding_hours: int = 0
    roi_pct: float = 0.0


# ═══════════════════════════════════════════════
# 核心引擎
# ═══════════════════════════════════════════════

class BacktestEngine:
    """Depeg 收敛策略回测引擎"""

    def __init__(self, config: Optional[TradeConfig] = None):
        self.config = config or TradeConfig()
        self._validate_config()
        self.data: Optional[pd.DataFrame] = None
        self.funding: Optional[pd.DataFrame] = None
        self.borrow: Optional[pd.DataFrame] = None
        self.results: list[TradeRecord] = []
        self.capital_eth: float = 1.0  # 初始 1 ETH 等价资本
        self.metadata: dict = {}

    def _validate_config(self):
        c = self.config
        assert c.entry_threshold < c.exit_threshold < 0, \
            "entry_threshold < exit_threshold < 0 required (both negative)"
        assert 0.99 <= sum(c.batch_ratios) <= 1.01, \
            f"batch_ratios must sum to 1.0, got {sum(c.batch_ratios)}"
        assert c.leverage >= 1.0

    def load_data(self, prices_path: str = "", funding_path: str = "", borrow_path: str = ""):
        """加载价格、费率和借款数据"""
        prices_path = prices_path or os.path.join(DATA_DIR, "lrt_prices_hourly.csv")
        funding_path = funding_path or os.path.join(DATA_DIR, "funding_hourly.csv")
        borrow_path = borrow_path or os.path.join(DATA_DIR, "borrow_hourly.csv")

        self.data = pd.read_csv(prices_path, parse_dates=["timestamp"])
        self.data = self.data.sort_values(["token", "timestamp"]).reset_index(drop=True)

        self.funding = pd.read_csv(funding_path, parse_dates=["timestamp"])
        self.borrow = pd.read_csv(borrow_path, parse_dates=["timestamp"])

        log.info(f"Loaded prices: {len(self.data)} rows, "
                 f"tokens: {self.data['token'].nunique()}, "
                 f"range: {self.data['timestamp'].min()} → {self.data['timestamp'].max()}")

        # 计算比率（从 depeg_pct 反推，避免精度损失）
        self.data["ratio"] = 1.0 + self.data["depeg_pct"] / 100.0

        self.metadata["start"] = self.data["timestamp"].min()
        self.metadata["end"] = self.data["timestamp"].max()

        # 合并费率数据
        self._merge_funding()

        return self

    def _merge_funding(self):
        """合并资金费率和借款利率到价格数据"""
        fund = self.funding[["timestamp", "funding_rate_hourly"]].copy()
        self.data = self.data.merge(fund, on="timestamp", how="left")

        borrow = self.borrow[["timestamp", "borrow_rate_apr"]].copy()
        self.data = self.data.merge(borrow, on="timestamp", how="left")

        # 填充缺失
        self.data["funding_rate_hourly"] = self.data["funding_rate_hourly"].ffill().bfill()
        self.data["borrow_rate_apr"] = self.data["borrow_rate_apr"].ffill().bfill()

    def run(self) -> list[TradeRecord]:
        """运行主回测循环"""
        assert self.data is not None, "Call load_data() first"

        capital = self.capital_eth
        c = self.config
        results = []

        for token in sorted(self.data["token"].unique()):
            tdata = self.data[self.data["token"] == token].copy().reset_index(drop=True)
            trades = self._run_token(tdata, capital)
            results.extend(trades)
            log.info(f"  {token}: {len(trades)} trades")

        self.results = results

        if results:
            log.info(f"\n=== Summary: {len(results)} total trades ===")
            closes = [t for t in results if t.exit_reason != "open"]
            if closes:
                wins = [t for t in closes if t.net_pnl_usd > 0]
                win_rate = len(wins) / len(closes) * 100
                total_pnl = sum(t.net_pnl_usd for t in closes)
                log.info(f"  Closed: {len(closes)}, Win: {win_rate:.0f}%, "
                         f"Total PnL: ${total_pnl:.2f}")

        return results

    def _run_token(self, tdata: pd.DataFrame, capital_eth: float) -> list[TradeRecord]:
        """对单个 token 运行回测"""
        c = self.config
        trades: list[TradeRecord] = []

        active_trade: Optional[TradeRecord] = None
        entry_consecutive = 0  # 连续满足入场条件的小时数

        for i, row in tdata.iterrows():
            depeg = row["depeg_pct"] / 100.0  # 转小数
            ts = row["timestamp"]

            if active_trade is None:
                # === 入场检测 ===
                if depeg <= c.entry_threshold:
                    entry_consecutive += 1
                else:
                    entry_consecutive = 0

                if entry_consecutive >= 2:
                    active_trade = self._open_trade(row, capital_eth)
                    entry_consecutive = 0
            else:
                # === 持仓中：退场检测 ===
                exit_reason = self._check_exit(row, active_trade)
                if exit_reason:
                    self._close_trade(active_trade, row, exit_reason)
                    trades.append(active_trade)
                    active_trade = None
                    entry_consecutive = 0
                else:
                    # 加仓检测
                    self._check_add(row, active_trade, capital_eth)
                    # 累计持仓小时
                    active_trade.holding_hours += 1
                    # 累计费用（资金费率 + 利息）
                    self._accrue_costs(row, active_trade)

        # 回测结束时未平仓的，按当日价格平掉
        if active_trade is not None:
            self._close_trade(active_trade, tdata.iloc[-1], "end_of_backtest")
            trades.append(active_trade)

        return trades

    def _open_trade(self, row: pd.Series, capital_eth: float) -> TradeRecord:
        """开仓"""
        c = self.config
        depeg = row["depeg_pct"] / 100.0
        ratio = row["ratio"]
        eth_px = row["eth_price"]
        batch_1 = c.batch_ratios[0]
        notional = capital_eth * c. leverage * batch_1

        trade = TradeRecord(
            token=row["token"],
            entry_time=row["timestamp"],
            entry_depeg=depeg,
            entry_ratio=ratio,
            entry_eth_price=eth_px,
            batch_entry_depeg=[depeg],
            batch_ratios_used=[batch_1],
            notional_eth=notional,
            leverage_used=c.leverage,
            fees_usd=c.gas_usd,  # 第一笔收 Gas
            holding_hours=0,
        )
        return trade

    def _check_add(self, row: pd.Series, trade: TradeRecord, capital_eth: float):
        """检查加仓条件：depeg 继续加深"""
        c = self.config
        depeg = row["depeg_pct"] / 100.0
        entry_d = trade.entry_depeg

        # 用已使用的批次比例判断
        used = len(trade.batch_entry_depeg)
        if used >= len(c.batch_ratios):
            return

        next_ratio = c.batch_ratios[used]
        if used == 1 and depeg <= entry_d + c.add_level_1:
            trade.batch_entry_depeg.append(depeg)
            trade.batch_ratios_used.append(next_ratio)
            trade.notional_eth += capital_eth * c.leverage * next_ratio
            trade.fees_usd += c.gas_usd
        elif used == 2 and depeg <= entry_d + c.add_level_2:
            trade.batch_entry_depeg.append(depeg)
            trade.batch_ratios_used.append(next_ratio)
            trade.notional_eth += capital_eth * c.leverage * next_ratio
            trade.fees_usd += c.gas_usd

    def _check_exit(self, row: pd.Series, trade: TradeRecord) -> Optional[str]:
        """检查退场条件"""
        c = self.config
        depeg = row["depeg_pct"] / 100.0

        # 止盈：depeg 恢复到 exit_threshold 以上
        if depeg >= c.exit_threshold:
            return "take_profit"

        # 时间止损
        if trade.holding_hours >= c.max_holding_hours:
            return "time_stop"

        return None

    def _close_trade(self, trade: TradeRecord, row: pd.Series, reason: str):
        """平仓并计算 PnL"""
        depeg = row["depeg_pct"] / 100.0
        ratio = row["ratio"]
        eth_px = row["eth_price"]

        trade.exit_time = row["timestamp"]
        trade.exit_depeg = depeg
        trade.exit_ratio = ratio
        trade.exit_eth_price = eth_px
        trade.exit_reason = reason

        # 计算 PnL
        # 分批加权平均入场 depeg
        total_ratio = sum(trade.batch_ratios_used)
        weighted_entry_d = sum(d * r for d, r in
                               zip(trade.batch_entry_depeg, trade.batch_ratios_used)) / total_ratio

        # 每一单位 ETH 本金的收益 ≈ (exit_depeg - entry_depeg) / (1 + entry_depeg)
        depeg_return = (depeg - weighted_entry_d) / (1.0 + weighted_entry_d)

        gross_pnl_eth = trade.notional_eth * depeg_return
        trade.gross_pnl_eth = gross_pnl_eth

        # 费用（USD 转 ETH，用当前 ETH 价格）
        total_fees_eth = trade.fees_usd / eth_px if eth_px else 0
        funding_eth = trade.funding_paid_usd / eth_px if eth_px else 0
        borrow_eth = trade.borrow_paid_usd / eth_px if eth_px else 0
        total_costs_eth = total_fees_eth + funding_eth + borrow_eth

        net_pnl_eth = gross_pnl_eth - total_costs_eth
        trade.net_pnl_eth = net_pnl_eth
        trade.gross_pnl_usd = gross_pnl_eth * eth_px
        trade.net_pnl_usd = net_pnl_eth * eth_px

        # ROI（基于占用的实际本金）
        allocated_capital_eth = sum(trade.batch_ratios_used) * self.capital_eth
        trade.roi_pct = (net_pnl_eth / allocated_capital_eth * 100) if allocated_capital_eth > 0 else 0.0

    def _accrue_costs(self, row: pd.Series, trade: TradeRecord):
        """累计每小时费用（资金费率 + 借款利息）"""
        fund_hourly = row.get("funding_rate_hourly", 0)
        borrow_apr = row.get("borrow_rate_apr", 0)
        eth_px = row.get("eth_price", 0)

        # 资金费率：做空 ETH 永续 → funding>0 时短仓收钱（负成本）
        # cost = -notional * funding_rate （正 funding → 负成本）
        fund_cost_eth = -trade.notional_eth * fund_hourly
        trade.funding_paid_usd += fund_cost_eth * eth_px

        # 借款利率：年化 APR → 小时
        if trade.leverage_used > 1:
            borrow_hourly = borrow_apr / 100.0 / 365.0 / 24.0
            borrowed_eth = trade.notional_eth * (1.0 - 1.0 / trade.leverage_used)
            trade.borrow_paid_usd += borrowed_eth * borrow_hourly * eth_px

    def compute_equity_curve(self) -> pd.DataFrame:
        """从交易记录构建逐小时权益曲线（ETH 本位）"""
        if not self.results or self.data is None:
            return pd.DataFrame()

        hours = pd.date_range(self.metadata["start"], self.metadata["end"],
                              freq="h", tz=timezone.utc)
        equity = np.full(len(hours), self.capital_eth)

        # 为每个 token 建 depeg lookup
        dp_lookup = {}
        for token in self.data["token"].unique():
            sub = self.data[self.data["token"] == token][["timestamp", "depeg_pct"]].copy()
            dp_lookup[token] = sub.set_index("timestamp")["depeg_pct"]

        for i, ts in enumerate(hours):
            realized = 0.0
            unrealized = 0.0
            for t in self.results:
                entry = t.entry_time
                exit_ = t.exit_time
                if exit_ and ts > exit_:
                    realized += t.net_pnl_eth
                elif entry <= ts <= (exit_ or hours[-1]):
                    token_dp = dp_lookup.get(t.token)
                    if token_dp is None or ts not in token_dp.index:
                        continue
                    cur_d = token_dp.loc[ts] / 100.0
                    total_r = sum(t.batch_ratios_used)
                    w_entry = sum(d * r for d, r in
                                  zip(t.batch_entry_depeg, t.batch_ratios_used)) / total_r
                    ret = (cur_d - w_entry) / (1.0 + w_entry) if abs(1.0 + w_entry) > 1e-10 else 0
                    gross = t.notional_eth * ret
                    costs = t.fees_usd / (t.entry_eth_price or 1)
                    unrealized += gross - costs
            equity[i] = self.capital_eth + realized + unrealized

        return pd.DataFrame({"timestamp": hours, "equity_eth": equity})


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


# ═══════════════════════════════════════════════
# 绩效计算
# ═══════════════════════════════════════════════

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
        "total_pnl_usd": total_pnl,
        "avg_pnl_usd": total_pnl / len(closed) if closed else 0,
        "avg_win_usd": gross_profit / len(wins) if wins else 0,
        "avg_loss_usd": gross_loss / len(losses) if losses else 0,
        "profit_factor": abs(gross_profit / gross_loss) if gross_loss != 0 else float("inf"),
        "avg_holding_hours": sum(t.holding_hours for t in closed) / len(closed) if closed else 0,
        "exit_reasons": {
            "take_profit": sum(1 for t in closed if t.exit_reason == "take_profit"),
            "time_stop": sum(1 for t in closed if t.exit_reason == "time_stop"),
            "end_of_backtest": sum(1 for t in closed if t.exit_reason == "end_of_backtest"),
        },
    }

    # 按 token 统计
    token_stats = {}
    for t in closed:
        token_stats.setdefault(t.token, []).append(t)
    metrics["per_token"] = {
        tok: {
            "trades": len(tt),
            "pnl_usd": sum(x.net_pnl_usd for x in tt),
            "win_rate": sum(1 for x in tt if x.net_pnl_usd > 0) / len(tt) * 100,
        }
        for tok, tt in token_stats.items()
    }

    return metrics


def trades_to_df(trades: list[TradeRecord]) -> pd.DataFrame:
    """导出交易记录为 DataFrame"""
    rows = []
    for t in trades:
        rows.append({
            "token": t.token,
            "entry_time": t.entry_time,
            "exit_time": t.exit_time,
            "entry_depeg_pct": round(t.entry_depeg * 100, 2),
            "exit_depeg_pct": round(t.exit_depeg * 100, 2) if t.exit_depeg else None,
            "exit_reason": t.exit_reason,
            "holding_hours": t.holding_hours,
            "notional_eth": round(t.notional_eth, 4),
            "leverage": t.leverage_used,
            "gross_pnl_usd": round(t.gross_pnl_usd, 2),
            "net_pnl_usd": round(t.net_pnl_usd, 2),
            "roi_pct": round(t.roi_pct, 2),
            "fees_usd": round(t.fees_usd, 2),
            "funding_paid_usd": round(t.funding_paid_usd, 2),
            "borrow_paid_usd": round(t.borrow_paid_usd, 2),
            "batch_count": len(t.batch_entry_depeg),
        })
    return pd.DataFrame(rows)


# ═══════════════════════════════════════════════
# CLI 入口
# ═══════════════════════════════════════════════

def run_default():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    engine = BacktestEngine()
    engine.load_data()

    log.info(f"Config: entry={engine.config.entry_threshold:.0%}, "
             f"exit={engine.config.exit_threshold:.0%}, "
             f"max_hold={engine.config.max_holding_hours}h, "
             f"leverage={engine.config.leverage}x")

    trades = engine.run()

    metrics = calculate_portfolio_metrics(trades)
    log.info(f"\nPortfolio Metrics:")
    for k, v in metrics.items():
        if k == "per_token":
            continue
        log.info(f"  {k}: {v}")

    df = trades_to_df(trades)
    out_path = os.path.join(RESULT_DIR, "trades.csv")
    df.to_csv(out_path, index=False)
    log.info(f"\nTrades exported → {out_path}")
    return engine, metrics


if __name__ == "__main__":
    run_default()
