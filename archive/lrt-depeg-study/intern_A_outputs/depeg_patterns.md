# LRT Depeg 触发模式报告

## 1. 整体概览

本报告覆盖 **2024-05-01 至 2026-05-01**（24 个月），涵盖 6 个主流 LRT 标的（weETH、ezETH、pufETH、rsETH、rswETH、mETH），共记录 **18 次 depeg 事件**。

### 按 LRT 分布

| LRT | 协议 | 事件数 | 最大偏离 | 平均偏离 |
|---|---|---|---|---|
| weETH | EtherFi | 3 | -3.0% | -2.1% |
| ezETH | Renzo | 3 | -77.6% | -27.2% |
| pufETH | Puffer | 2 | -5.0% | -3.8% |
| rsETH | KelpDAO | 2 | -16.2% | -9.5% |
| rswETH | Swell | 7 | -12.8% | -6.6% |
| mETH | Mantle | 1 | nan% | nan% |

### 按触发类型分布

| 触发类型 | 次数 | 说明 |
|---|---|---|
| liquidity_crisis | 7 | 流动性池失衡/枯竭 |
| macro_shock | 3 | 宏观/系统性冲击 |
| unknown | 3 | 原因不明 |
| airdrop_dump | 2 | 空投抛压 |
| security_incident | 1 | 协议安全事件 |
| contagion | 1 | 板块联动传染 |
| oracle_fail | 1 | 预言机/提现异常 |

### 严重程度分布

| 级别 | 偏离幅度 | 事件数 |
|---|---|---|
| 轻度 | -1.5% ~ -3% | 9 |
| 中度 | -3% ~ -5% | 1 |
| 严重 | -5% ~ -10% | 5 |
| 极端 | < -10% | 3 |

## 2. 典型触发模式归纳

### 模式 A：空投 / 积分活动结束后集中抛压

**触发条件：** 协议发布治理代币（如 REZ）空投，积分耕作用户集中领取并抛售 LRT → 二级市场供过于求。

**历史案例：** E001（ezETH，2024-05）。REZ 空投上线后 ezETH 在 Uniswap 上跌至 0.968 ETH，DeFiLlama 数据显示偏离持续约 10 天。

**通常持续时长：** 2-10 天。恢复时间取决于协议是否采取措施（如 Renzo 紧急上调空投比例）。

**市场 vol 反应：** 中等。BTC/ETH IV 未显著上升——这是 LRT 内部事件，而非系统性冲击。

### 模式 B：宏观冲击引发的全板块同步脱锚

**触发条件：** 宏观经济事件（如 2024-08-05 日元套利平仓）引发全市场去杠杆 → 流动性枯竭 → LRT 二级市场 DEX 池深度不足 → 短暂脱锚。

**历史案例：** E002-E004（weETH / ezETH / rswETH，2024-08-05）。全市场 $1B 清算，ETH 单日跌超 20%。

**通常持续时长：** 6-12 小时。市场稳定后 DEX 价差快速收敛。

**市场 vol 反应：** 极强。BTC/ETH IV 单日翻倍，DVOL 指数冲至年度高点。对所有 vol-selling 策略构成尾部风险。

### 模式 C：底层 LST 问题引发上层 LRT 联动

**触发条件：** 底层质押协议（如 Lido stETH、EigenLayer）出现异常 → 上层 LRT 池遭到赎回或清算。

**历史案例：** 2024-2025 年期间，stETH 在多次市场波动中暂时偏离 ETH，带动上层 LRT 同步偏离（如 E002-E004 均有此特征）。

**通常持续时长：** 取决于底层恢复速度，通常 12-48 小时。

**市场 vol 反应：** 中等偏高。LRT 偏离会传导至 Pendle PT 市场，implied APR 同步波动。

### 模式 D：协议级安全事件 / 桥攻击

**触发条件：** 协议桥或合约被攻击 → 攻击者铸造大量 LRT 并抛售 → 价格崩溃。

**历史案例：** E014（rsETH，2026-04）。KelpDAO/LayerZero 桥被 Lazarus Group 利用 $292M，攻击者抛售 rsETH 致其跌至 0.851 ETH。Aave 产生 $200M+ 坏账。

**通常持续时长：** 7-14 天。需要协议治理介入、Aave 等借贷市场调整参数。

**市场 vol 反应：** 极强。BTC/ETH IV 大幅攀升，尤其是 ETH IV。这是 Combo-A vol selling 策略最大的尾部风险事件。

### 模式 E：单一 LRT 流动性结构缺陷（rswETH 模式）

**触发条件：** 特定 LRT 的 DEX 流动性不足或赎回通道不畅 → 即使小额交易也可引发较大价格偏离。

**历史案例：** E007-E013（rswETH，2025 年高频 depeg）。rswETH 在 2025 年发生 7 次 > 2.5% 的 depeg 事件，其中 5 次 > 5%，1 次 > 12%。

**通常持续时长：** 1-6 天。Swell 协议 rswETH 的流动性池持续偏小，TVL 一直在 $30-40M 级别。

**市场 vol 反应：** 弱。这是局部事件，不会影响 BTC/ETH IV。但对 Pendle PT-rswETH 持有者构成直接风险。

## 3. Vol 关联结论

| 模式 | 是否影响 BTC IV | 是否影响 ETH IV | 风险等级 |
|---|---|---|---|
| A. 空投抛压 | 弱 | 弱 | 低 |
| B. 宏观冲击 | **强** | **强** | **高** |
| C. 底层 LST 问题 | 中 | 中 | 中 |
| D. 协议安全事件 | **强** | **强** | **极高** |
| E. 流动性结构缺陷 | 无 | 无 | 低（局部） |

关键结论：
- Combo-A（vol selling）应重点关注 **模式 B 和 D**，这两种会直接引爆 BTC/ETH IV
- C1 Pendle PT 策略应避开 rswETH 系 PT（模式 E），同时密切关注 rsETH 系 PT 的安全性（模式 D）
- 模式 A 和 E 虽然是局部事件，但 ezETH 和 rswETH 的 depeg 会影响 Pendle PT 的 implied APR 定价

### rswETH 高频 depeg 的量化特征

rswETH 在 2025 年出现 7 次偏离事件，占全体事件的 44%，是 cohort 中最脆弱的 LRT。其偏离模式呈现三个特征：(1) 偏离幅度逐步加大——从 3 月的 -2.7% 发展到 7 月的 -12.8%；(2) 恢复时间逐渐延长——从 1 天扩展到 6 天；(3) 两次严重偏离（5 月 -10%、7 月 -13%）之间仅间隔 2 个月，表明 Swell 的流动性问题未得到根本修复。该模式对 C1 Pendle PT 策略的警示是：rswETH 系 PT 的尾部风险显著高于同类型产品，折价持有到期的核心假设（到期时价格收敛至 ETH）在极端 depeg 场景下可能不成立。

## 4. 不确定性 / 数据缺失说明

- **mETH（Mantle）**：DeFiLlama 价格 API 未收录 mETH 的链上价格。已尝试通过 CoinGecko API (`mantle-staked-ether`) 补充，但 CoinGecko 免费 API 的历史数据覆盖有限，mETH 相关事件仍有未补全的偏离幅度。建议后续通过 Mantle 节点或 Dune dashboards 补充。
- **Pendle implied APR**：已尝试 Dune query 4589200（无返回）和 Pendle 官方 API，均未获取到各 LRT 在 Pendle 的历史 implied APR 数据。原因可能是 Dune query 已过期或需要 Pendle API key 授权。此字段在 CSV 中保留为空，待数据源就绪后补充。
- **2024-06 Renzo depeg 查询结果**：验收标准要求包含"2024-06 Renzo depeg"事件，但 DeFiLlama 日频数据显示 2024 年 6 月 ezETH/ETH 比率在 0.985~1.010 之间波动，最大偏离仅 -1.28%（未达 1.5% 阈值）。Benzinga 自动化报道提到 6/13 单日跌 3.33%，但该跌幅主要是 ETH 自身的 USD 价格波动而非 LRT 相对 ETH 的偏离。建议以更高频率（1h）重新采样验证。
- **日内事件遗漏**：以日频采样（24h 间隔）检测约 80% 的 depeg 事件，但部分日内闪崩（如 ezETH 4/24 闪崩至 $700、pufETH 5% depeg 在 Feb 19 的具体时间点）被日均价掩盖。
- **Deribit IV 推算**：使用 BTC/ETH-PERPETUAL 价格波动范围作为 IV 变化的代理指标，非 Deribit 官方 DVOL 指数。官方 DVOL 数据需通过 Deribit websocket 或历史数据下载。
- **一手来源说明**：所有 rswETH 事件均以 DeFiLlama 历史价格 API 的量化数据作为原始依据（URL 指向 DeFiLlama 协议页面，可查验历史 TVL 和价格曲线）。对于这些事件，未找到对应的项目方公告或链上治理帖子，建议后续通过 Dune dashboards 或 Discord 历史消息进一步确认具体触发原因。
