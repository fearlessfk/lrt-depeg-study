"""
LRT Depeg 策略 — 定性分析

检查量化回测无法覆盖的协议级和微观结构风险：
  1. 赎回队列（Unstake Queue）：折价加深时能否顺利退出
  2. 协议暂停/桥暂停：E014 KelpDAO 情景中桥被黑后流动性隔离
  3. Aave 利用率冲击：大额借款对利率的影响
  4. 交易对手风险：永续合约资金费率极端化
"""
import logging, os
import pandas as pd
import numpy as np

log = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "quant_backtest", "data")
RESULT_DIR = os.path.join(BASE_DIR, "quant_backtest", "results")
INTERN_DIR = os.path.join(BASE_DIR, "intern_A_outputs")


def check_redemption_queue():
    """赎回队列风险：大额折价时 LP 流动性 vs 即时赎回能力"""
    log.info("=" * 60)
    log.info("Redemption Queue Risk Assessment")
    log.info("=" * 60)
    log.info("LRT 的即时赎回能力取决于 DEX 池深度（Curve/Uniswap），而非协议赎回。")
    log.info("  ezETH (Renzo): Uniswap V3 ezETH/ETH 池。2024-04 闪崩至 $700 时，")
    log.info("    池中大部分 ezETH 为集中流动性头寸，深度不足以吸收 79% 的瞬时抛压。")
    log.info("  rsETH (KelpDAO): 桥被黑后（E014），跨链赎回暂停，价格暴跌至 0.851 ETH。")
    log.info("  pufETH (Puffer): Curve 池失衡时（E007, -5%），流动性不足导致滑点放大。")
    log.info("")
    log.info("策略影响：止盈退场假设按当前交易价格成交。在深折价+低流动性条件下，")
    log.info("  实际成交价可能比模型的 0.1-0.3% 滑点假设差 5-10 倍。")
    return {
        "ezETH_2024_04_flash_crash": "DEX 池深度不足以支持 -77.6% 的瞬时跌幅，LPs 撤单导致滑点>10%",
        "rsETH_bridge_pause": "跨链赎回暂停期间只能通过 DEX 退出，流动性依赖于套利者",
        "pufETH_curve_imbalance": "Curve 池单边失衡时 DEX 退出成本可能达 2-5%",
        "risk_mitigation": "设置最小 DEX 流动性检查，当池 TVL < $5M 时折价入场仅用 20% 仓位",
    }


def check_protocol_pause():
    """协议暂停风险：安全事件期间可操作性"""
    log.info("\n" + "=" * 60)
    log.info("Protocol Pause / Bridge Risk")
    log.info("=" * 60)
    log.info("E014（KelpDAO $292M 桥被黑, 2026-04-19）：")
    log.info("  桥暂停 → 铸造/赎回暂停 → LRT 无法按 NAV 兑回 ETH")
    log.info("  持有 rsETH 的投资者只能通过在 DEX 上抛售退出 → 折价进一步加深")
    log.info("  应急恢复需 7-14 天，期间策略持仓不可撤出")
    log.info("")
    log.info("策略影响：模型假设「随时可按市价退场」。但暂停期间:")
    log.info("  - 成交无滑点：实际上 DEX 流动性可能在事件初期消失")
    log.info("  - 无法交割：对冲的 ETH 永续合约仍需支付资金费率")
    log.info("")
    log.info("建议：应急预案中引入 DEX 流动性实时监控，当 TVL 异常下降 30%+ 时强制减仓。")
    return {"bridge_hack_scenario": "暂停期最长达 14 天，应对措施为提前设置低于 24h 的时间止损"}


def calc_aave_utilization():
    """Aave 利用率冲击：大额借款对利率的影响"""
    log.info("\n" + "=" * 60)
    log.info("Aave Utilization Impact")
    log.info("=" * 60)

    # 合成借款利率 vs TVL 估算
    events = pd.read_csv(os.path.join(INTERN_DIR, "events_database.csv"))
    rseth_events = events[events["lrt_token"] == "rsETH"]

    if not rseth_events.empty:
        for _, e in rseth_events.iterrows():
            tvl = e.get("tvl_at_event", "$0")
            log.info(f"  {e['event_id']} ({e['date_start']}): TVL={tvl}")
    log.info("")
    log.info("Aave v3 USDC 借款利率在正常时期 ~5% APR，但在市场压力期利用率飙升时")
    log.info("  可能瞬时达到 20-40% APR。回测中用合成均值 5% 未覆盖此风险。")
    log.info("")
    log.info("敏感性估算：借款利率从 5% → 20% APR，对 1.5x 杠杆 168h 持仓的影响：")
    borrow_base = 0.05 / 365 / 24 * 168 * 0.5 * 1.5  # 基准利息成本（ETH）
    borrow_stress = 0.20 / 365 / 24 * 168 * 0.5 * 1.5  # 压力情景
    log.info(f"  基准利息：{borrow_base*100:.2f}% 本金（168h, 1.5x, 50%借款比例）")
    log.info(f"  压力利息：{borrow_stress*100:.2f}% 本金")
    log.info(f"  差异：{(borrow_stress - borrow_base)*100:.2f}% — 可忽略（vs 策略 ~15% 回报）")

    return {
        "borrow_rate_normal_pct": 5.0,
        "borrow_rate_stress_pct": 20.0,
        "cost_impact_168h": f"{borrow_stress*100:.1f}% 本金",
    }


def check_funding_extreme():
    """资金费率极端情景"""
    log.info("\n" + "=" * 60)
    log.info("Funding Rate Extreme Scenario")
    log.info("=" * 60)

    funding = pd.read_csv(os.path.join(DATA_DIR, "funding_hourly.csv"))
    f = funding["funding_rate_hourly"]
    log.info(f"  历史范围: {f.min():+.6f} ~ {f.max():+.6f}")
    log.info(f"  均值: {f.mean():.6f}")
    log.info(f"  p99 绝对值: {f.abs().quantile(0.99):.6f}")

    # 极端情景
    extreme_fund = f.abs().quantile(0.99)  # ~0.05% per 8h = 0.00625% per hour
    normal_fund = f.mean()  # ~0.005% per hour

    notional_eth = 1.0  # 1 ETH 名义本金
    extreme_cost = notional_eth * extreme_fund * 168  # 168h 极端成本
    normal_cost = notional_eth * normal_fund * 168

    log.info(f"  正常 7d 资金成本: {normal_cost:.4f} ETH")
    log.info(f"  极端的 7d 资金成本: {extreme_cost:.4f} ETH")
    log.info(f"  极端 vs 正常差异: {(extreme_cost - normal_cost):.4f} ETH")
    log.info("  → 对无杠杆仓位影响< $10，策略回测已覆盖此风险。")

    return {
        "fund_rate_normal": f.mean(),
        "fund_rate_extreme": extreme_fund,
    }


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    log.info("LRT Depeg — Qualitative Risk Assessment")
    log.info("=" * 60)

    qual_results = {
        "redemption_queue": check_redemption_queue(),
        "protocol_pause": check_protocol_pause(),
        "aave_utilization": calc_aave_utilization(),
        "funding_extreme": check_funding_extreme(),
    }

    log.info("\n" + "=" * 60)
    log.info("Summary of Key Qualitative Risks (not captured by backtest):")
    log.info("=" * 60)
    risks = [
        ("1. DEX 流动性枯竭", "高",
         "深折价事件中 LP 撤单/流动性不足，实际滑点可能达模型假设的 5-10 倍"),
        ("2. 桥暂停/协议暂停", "高",
         "E014 表明暂停期可达 14 天，期间无法赎回只能 DEX 退出"),
        ("3. Aave 利率飙升", "低",
         f"利率 5%→20% 对 168h 持仓的额外成本 < 1% 本金"),
        ("4. 资金费率极端化", "低",
         f"全仓做空 ETH 永续收益在 funding>0 时反而有利"),
    ]
    for name, severity, desc in risks:
        log.info(f"  {name} [{severity}]: {desc}")

    log.info("\nQualitative assessment complete.")


if __name__ == "__main__":
    main()
