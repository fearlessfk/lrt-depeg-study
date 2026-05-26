# 研究任务书 — C10 LRT depeg 事件库

**派发日期**：2026-05-06
**预算**：1-2 周

---

## 1. 研究目的

本研究**不是独立策略**，是给两个主策略提供基础数据：

- **主策略 1（Combo-A，B1 Bybit 期权 vol selling）**：LRT depeg 事件常引发整个 crypto 市场隐含波动率（IV）spike。本任务的事件库能告诉主策略"什么样的 depeg 模式会引爆 vol，需要提前减仓 / 加对冲"
- **主策略 2（Combo-D / C1 Pendle PT 折价持有到期）**：PT-weETH / PT-ezETH 等 LRT 系 PT 池是已规避但需保持监控的故障域。本任务整理的事件案例库能告诉主策略"哪些 LRT 协议历史上出过事、出事的特征是什么"

**研究核心问题**：过去 24 个月里，主流 LRT（Liquid Restaking Token）发生过哪些 depeg 事件？每次事件的触发原因、规模、恢复时长、市场反应是什么？能不能总结出可监控的"depeg 前兆模式"？

---

## 2. 研究范围

### 2.1 必须覆盖的 LRT 标的

至少包含以下 6 个，发现新的也要加：
- weETH（EtherFi）
- ezETH（Renzo）
- pufETH（Puffer）
- rsETH（KelpDAO）
- rswETH（Swell）
- mETH（Mantle）

### 2.2 时间范围

**2024-05-01 至 2026-05-01**（24 个月）。每个标的从其上线日起算（不要找上线前的不存在数据）。

### 2.3 "depeg 事件"的定义

满足以下任一条件即算 1 次 depeg 事件：
- **二级市场价格** vs **底层 ETH 价值** 偏离 ≥ 1.5%，持续 ≥ 30 分钟
- **链上 redeem 队列** 异常拉长（> 7 天，且队列长度同比 + 50%）
- **Pendle 二级市场 implied APR** 单日跳动 ≥ 20%（反映市场对该 LRT 风险溢价突变）

任一条件触发即记 1 笔。同一事件持续 24h 内的连续触发合并为 1 笔。

### 2.4 不在本研究范围
- ❌ 不做 LRT 协议本身的"是否值得投资"评估
- ❌ 不做新的 LRT 项目调研（专注已有 6 个）
- ❌ 不写交易代码 / 回测脚本

---

## 3. 产出物清单

### 产出 1：事件库表格 `events_database.csv`

字段（每行 1 个事件，至少 15 个事件）：

| 字段 | 说明 | 示例 |
|---|---|---|
| event_id | 自增编号 | E001 |
| date_start | 事件起点（UTC） | 2024-06-25 14:00 |
| date_recovery | 价格恢复至 < 0.5% 偏离的时间 | 2024-06-26 22:00 |
| duration_hours | 持续时长 | 32 |
| lrt_token | 涉及标的 | ezETH |
| protocol | 发行协议 | Renzo |
| trigger_type | 触发类型 | airdrop_dump / depeg / oracle_fail / governance / other |
| max_depeg_pct | 最大偏离幅度 | -3.2% |
| tvl_at_event | 事件时该协议 TVL | $2.8B |
| btc_iv_change | 当时 Deribit BTC 1m ATM IV 变化 | +12% |
| eth_iv_change | 当时 Deribit ETH 1m ATM IV 变化 | +18% |
| pendle_apr_jump | 该 LRT 在 Pendle 的 implied APR 当日跳动 | +35% |
| primary_source_url | 一手来源 | https://... |
| short_summary | 一句话总结（≤ 50 字） | Renzo airdrop 上线触发抛压，ezETH 跌至 0.968 ETH |

**最低标准**：≥ 15 行；每行 primary_source_url 必填且可点开访问；btc_iv_change / eth_iv_change 至少一个有数据。

### 产出 2：触发模式短报告 `depeg_patterns.md`

**长度**：1500-2500 字。结构如下：
1. **整体概览**（1 段）
2. **典型触发模式归纳**（3-5 种模式，每种 1 段）
3. **vol 关联结论**：哪些模式会引爆 BTC/ETH IV，哪些只是局部事件
4. **不确定性 / 数据缺失说明**

### 产出 3：监控信号清单 `monitoring_signals.md`

≥ 5 条信号，每条格式：
- 监控对象 / 数据源 / 触发阈值 / 历史命中事件 / 假阳性率估算

---

## 4. 推荐数据源
| 数据类型 | 推荐源 | 说明 |
|---|---|---|
| LRT 价格 / TVL | DeFiLlama | 历史 TVL 曲线、各 LRT 协议页 |
| LRT redeem 队列 | Dune Analytics | 搜 "ezETH unstake queue" 等 |
| Pendle implied APR | Pendle docs + Dune | docs.pendle.finance |
| BTC/ETH IV 历史 | Deribit / DVOL | metrics.deribit.com |
| 事件叙述 | Twitter、Discord | 关键词 "depeg" + LRT 名 |
| 协议公告 | 各项目官方 blog | 一手来源优先 |
| 行业报道 | The Block / Decrypt / CoinDesk | 二手参考，需 cross-check |

---

## 5. 时间表
| 节点 | 交付物 |
|---|---|
| 启动 | 阅读任务书 + 自述理解 |
| 数据源摸底 | 列出 5+ dashboard 链接 |
| 事件库初稿 | events_database.csv ≥ 8 行 |
| 事件库完成 | ≥ 15 行 + 报告大纲 |
| 全部完成 | 3 份产出全部交付 |

---

## 6. 验收标准

通过条件：
- [ ] events_database.csv ≥ 15 行 + 每行 primary_source_url 可点开
- [ ] 至少覆盖 6 个 LRT 标的中的 4 个
- [ ] 短报告归纳 ≥ 3 种触发模式 + vol 关联结论
- [ ] 监控信号清单 ≥ 5 条 + 每条给数据源 URL
- [ ] 关键事件（2024-04 ezETH airdrop dump、2024-06 Renzo depeg）必须在库内
- [ ] 所有产出文件在 `intern_A_outputs/` 下

不通过条件：
- 引用训练数据作为事件来源
- primary_source_url 大量失效或指向二手报道
- 事件库少于 10 行
- 触发模式归纳停留在"市场恐慌"等无内容描述

---

## 7. 提示
1. 先把数据源摸清楚再开始拉数据
2. 有疑问立刻问
3. AI 工具不能用作"事实来源"
4. 保存工作过程，未入库事件保留为 `discarded_events.md`

---

## 8. 研究的后续使用
- 进入主策略 Combo-A 的尾部风险监控源
- 进入 C1 Pendle PT 策略的"避雷案例库"
