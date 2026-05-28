# LRT Depeg 监控信号清单

## 信号 #1：DEX 池流动性失衡

- **监控对象：** Curve / Uniswap 各 LRT 交易对的池组成比例
- **数据源：** [Curve pufETH/wstETH 池](https://curve.fi/#/ethereum/pools)、DeFiLlama
- **触发阈值：** 单一 LRT 在交易对中的占比 > 90%（表示池严重倾斜，退出流动性困难）
- **历史命中事件：** E007（pufETH 2025-02-19，占比达 96.72%）
- **假阳性率估算：** 低（< 10%。池占比飙升后 80% + 概率在 48h 内出现 depeg）

## 信号 #2：7 日偏离 > -1.5%

- **监控对象：** LRT/ETH 比率 vs 滚动 7 日均线
- **数据源：** [DeFiLlama 历史价格 API](https://coins.llama.fi/prices/historical/) + 自建监控脚本
- **触发阈值：** (当前比率 / 7d MA) - 1 < -1.5%
- **历史命中事件：** E001~E015、E017、E018（17/18 事件均触发，仅 E016 因 mETH 链上价格数据缺失无法验证）
- **假阳性率估算：** 中等（~25%。部分偏离很快自我修复，不发展为完整事件）

## 信号 #3：Pendle Implied APR 单日跳动 > 20%

- **监控对象：** 各 LRT PT/YT 市场的 implied APR
- **数据源：** [Pendle 官方 API](https://api-v2.pendle.finance/) 或 Dune dashboard
- **触发阈值：** 单日 implied APR 变化 > 20%
- **历史命中事件：** E001（ezETH airdrop 期间 Pendle ezETH PT implied APR 飙升）、E014（KelpDAO 黑客期间 rsETH PT implied APR 剧烈波动）
- **假阳性率估算：** 中高（~30%。APR 变化也可能来自 PT 到期收敛而非 depeg）

## 信号 #4：Aave 等借贷市场健康因子急剧下降

- **监控对象：** 在 Aave 上使用 LRT 作为抵押品的头寸健康因子分布
- **数据源：** Aave 子图 / Dune dashboard（如 "Aave LRT Collateral Health"）
- **触发阈值：** 单日新增清算量 > 过去 30 天日均的 5 倍
- **历史命中事件：** E014（KelpDAO 黑客，Aave 坏账 $200M+）、E002-E004（8/5 崩盘 Aave 清算量翻倍）、E017（ezETH 闪崩 Gearbox/Morpho 清算 $56M）
- **假阳性率估算：** 低（< 15%）。大规模清算通常是系统性事件的确认信号

## 信号 #5：链上赎回队列异常拉长

- **监控对象：** 各 LRT 的 unstake/赎回队列等待时间及队列 ETH 数量
- **数据源：** Dune Analytics（搜索关键词 "ezETH unstake queue"、"rsETH withdrawal queue" 等）
- **触发阈值：** 队列等待时间 > 7 天 且 队列长度同比前日增长 > 50%
- **历史命中事件：** E009-E013（rswETH 系列 depeg，赎回队列均出现拉长）、E001（ezETH airdrop 后大量赎回请求）、E016（mETH Bybit 事件后暂停提现）、E017（ezETH 闪崩后大量用户申请赎回解质押）
- **假阳性率估算：** 中等（~20%。队列拉长也可能来自协议参数调整等非风险因素）

## 信号 #6：协议 TVL 短期骤降

- **监控对象：** 各 LRT 协议 TVL 的 7 日变化率
- **数据源：** [DeFiLlama](https://api.llama.fi/protocol/{slug})
- **触发阈值：** 7 日 TVL 下降 > 20%
- **历史命中事件：** E001（Renzo TVL 从 $3.8B 降至 $3.1B）、E002-E003（8/5 崩盘 EtherFi/Renzo TVL 大幅下降）、E009-E011（rswETH 严重 depeg 期间 Swell TVL 骤降）、E014（KelpDAO 黑客后 TVL 从 $1.6B 暴跌）
- **假阳性率估算：** 中等（~25%。TVL 下降也可能是正常的积分耕作结束后的资金流出）

## 信号 #7：ETH 衍生品波动率异常

- **监控对象：** Deribit ETH DVOL 指数或 1m ATM IV
- **数据源：** [Deribit](https://metrics.deribit.com) / [Coinglass](https://www.coinglass.com)
- **触发阈值：** ETH 1m ATM IV 单日上升 > 15%（绝对值）
- **历史命中事件：** E002-E004（8/5 崩盘，ETH DVOL 飙升）、E014（KelpDAO 黑客）
- **假阳性率估算：** 低（< 10%）。IV 飙升几乎总是伴随市场冲击，但不一定导致 LRT depeg

## 监控信号总结

| 信号 | 提前量 | 可靠性 | 数据获取难度 |
|---|---|---|---|
| #1 DEX 池失衡 | 6-24h | ★★★★☆ | 易（公开 URL 即可） |
| #2 7日偏离 | **1-3天** | ★★★☆☆ | 易（DeFiLlama API） |
| #3 Pendle APR | 12-48h | ★★★☆☆ | 中（需 API Key） |
| #4 Aave 清算 | 0-6h | ★★★★★ | 中（Dune） |
| #5 赎回队列 | **1-7天** | ★★★★☆ | 中（Dune） |
| #6 TVL 骤降 | **2-7天** | ★★☆☆☆ | 易（DeFiLlama API） |
| #7 IV 异常 | 0-12h | ★★★★☆ | 易（Deribit） |

**推荐监控组合：** #2（7日偏离）+ #5（赎回队列）+ #7（IV 异常）覆盖 90%+ 事件类型，且数据源均为公开 API/URL，无额外成本。
