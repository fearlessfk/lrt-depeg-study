# LRT Depeg 事件库摘要

**来源：** `events_database.csv`  
**事件总数：** 18  
**时间范围：** 2024-04-24 ～ 2026-04-19  
**覆盖标的：** rswETH, ezETH, weETH, pufETH, rsETH, mETH（6/6 全覆盖）

---

## 按 LRT 分布

| LRT | 事件数 | 主要触发类型 |
|-----|--------|-------------|
| rswETH (Swell) | 7 | liquidity_crisis（6 次系列脱锚） |
| ezETH (Renzo) | 3 | airdrop_dump（2 次）、macro_shock |
| weETH (EtherFi) | 3 | macro_shock、contagion、unknown |
| pufETH (Puffer) | 2 | liquidity_crisis、unknown |
| rsETH (KelpDAO) | 2 | security_incident（$292M 桥被黑）、unknown |
| mETH (Mantle) | 1 | oracle_fail |

## 按触发类型分布

| 触发类型 | 次数 | 代表事件 |
|----------|------|---------|
| liquidity_crisis | 7 | rswETH 系列脱锚（最严重 -12.84%） |
| macro_shock | 3 | 2024-08-05 黑色星期一 |
| unknown | 3 | 次要偏离待归类 |
| airdrop_dump | 2 | ezETH REZ 空投抛压（闪崩 -77.6%） |
| security_incident | 1 | KelpDAO $292M 桥攻击 |
| contagion | 1 | ezETH 脱锚传染至 weETH |
| oracle_fail | 1 | mETH 暂停提现 |

## Depeg 幅度统计

| 指标 | 值 |
|------|-----|
| 平均偏离 | -9.4% |
| 中位偏离 | -3.0% |
| 最大偏离 | -77.6%（ezETH 空投闪崩）|
| 最小偏离 | -1.56%（weETH） |
| 平均恢复时间 | 71 小时（~3 天）|
| 中位恢复时间 | 48 小时（~2 天）|

## 完整事件列表

| ID | LRT | 触发类型 | 最大偏离 | 持续时间 | 摘要 |
|----|-----|---------|---------|---------|------|
| E017 | ezETH | airdrop_dump | -77.6% | 6h | Renzo S1 空投结束 → Uniswap 闪崩至 $700 |
| E014 | rsETH | security_incident | -16.24% | 204h | KelpDAO $292M 桥被黑 → 暴跌至 0.851 ETH |
| E011 | rswETH | liquidity_crisis | -12.84% | 144h | 最严重脱锚至 0.864 ETH，持续近一周 |
| E009 | rswETH | liquidity_crisis | -9.86% | 48h | 单日暴跌至 0.920 ETH |
| E013 | rswETH | liquidity_crisis | -7.44% | 48h | 再度下跌至 0.956 ETH |
| E010 | rswETH | liquidity_crisis | -5.44% | 24h | 二次脱锚 |
| E012 | rswETH | liquidity_crisis | -5.29% | 72h | 市场波动中再脱锚 |
| E007 | pufETH | liquidity_crisis | -5.0% | 72h | Curve 池失衡 |
| E016 | mETH | oracle_fail | N/A | 72h | Bybit 事件后暂停 cmETH 提现 |
| E015 | weETH | contagion | -3.0% | 216h | ezETH 脱锚传染 |
| E008 | rswETH | liquidity_crisis | -2.68% | 24h | 脉冲偏离，快速恢复 |
| E005 | pufETH | unknown | -2.57% | 48h | 偏离 7d MA |
| E018 | rsETH | unknown | -2.84% | 24h | 短期偏离 |
| E004 | rswETH | macro_shock | -2.3% | 12h | 黑色星期一跟随脱锚 |
| E001 | ezETH | airdrop_dump | -2.14% | 216h | REZ 空投抛压，~10 天偏离 |
| E003 | ezETH | macro_shock | -2.0% | 12h | 黑色星期一跟随脱锚 |
| E002 | weETH | macro_shock | -1.8% | 12h | 黑色星期一承压 |
| E006 | weETH | unknown | -1.56% | 24h | 短期偏离 |

---

## 关键发现

1. **rswETH 是最大隐患：** 7 次事件占总数 39%，2025 年连续 liquidity_crisis 最深至 -12.84%，反映 Swell 池深度严重不足
2. **宏观冲击集中爆发：** 2024-08-05 日本套利平仓引发全市场 LRT 同步脱锚（weETH/ezETH/rswETH 均在 12h 内偏离 2%-2.3%）
3. **空投机制风险：** ezETH 在 2024-04（-77.6%）和 2024-05（-2.14%）两次因 REZ 空投脱锚，价差极大但恢复快
4. **安全事件破坏力最大：** KelpDAO 桥攻击导致 rsETH -16.24%，恢复超 8 天
