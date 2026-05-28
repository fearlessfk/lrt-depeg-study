# CLAUDE.md — LRT Depeg 事件库研究项目

## 项目目标
基于研究任务书 `research_task.md`，在 24 个月内找出 6 个主流 LRT 的所有 depeg 事件。
最终产出：
- `intern_A_outputs/events_database.csv`（≥15 行事件）
- `intern_A_outputs/depeg_patterns.md`（1500-2500 字触发模式报告）
- `intern_A_outputs/monitoring_signals.md`（≥5 条监控信号）

## 核心约束（重要）
- **事实必须来自一手来源**：每次事件必须链接到项目公告、链上数据或官方 dashboard，不能用二手新闻或模型记忆当事实。
- 所有写进 CSV 的数字（价格偏离、IV 变化、TVL 等）必须能被追溯到具体 URL。
- 不准对 LRT 协议本身做"是否值得投资"的价值判断。
- 时间范围：2024-05-01 至 2026-05-01。
- 覆盖标的：至少包含 weETH, ezETH, pufETH, rsETH, rswETH, mETH 中的 4 个。

## 工作方式建议
1. 先摸底数据源：根据任务书第 4 节，列出可用的 Dune dashboards、DefiLlama API、Deribit IV 数据的获取方式。
2. 写 Python 脚本抓取数据，不要手动一条条填。
3. 分析脚本输出并生成初版 CSV 和报告，然后人工校验关键事件（如 2024-04 ezETH airdrop dump）。
4. 不确定的事件先记入 `discarded_events.md`，注明排除原因。
5. 所有产出文件统一放在 `intern_A_outputs/` 目录下。

## 常用数据源 & 工具
- DeFiLlama: `https://defillama.com` （TVL 历史，各协议页面）
- Dune Analytics: 搜索 "ezETH unstake queue" 等
- Pendle docs: `https://docs.pendle.finance`
- Deribit 历史 IV: `https://metrics.deribit.com`
- Coinglass: `https://www.coinglass.com`
- Twitter 搜索: `"depeg" + LRT名称`（仅作线索，最终必须确认到一手来源）

## 技术栈（选你喜欢的）
- Python 3.10+
- `requests`, `pandas`, `httpx`（拉 API）
- `duneanalytics` 或 `dune-client` 库（如果有 Dune query）
- 生成 CSV 不建议手动拼接，用 `pandas.to_csv`

## 概念学习输出规范

遵循全局 CLAUDE.md 中的「概念学习文件产出规范」。本项目的具体要求：

**文件命名：** `{模块序号}_{模块简述}_{涉及领域}.md`
**存放位置：** `conception-learn/`

**核心领域覆盖标准（重要）：** 每个概念文件必须围绕全局 CLAUDE.md 中定义的 11 个核心领域组织内容，而不是以 DeFi/项目概念为主线。具体要求：

1. **数学定义部分**必须直接使用该核心领域的标准公式和符号体系（如 FRM 的 VaR 公式、随机微积分的 SDE、时间序列的 ACF/PACF），不能只用 DeFi 公式。
2. **代码实现部分**必须演示该核心领域的标准计算方法（如用 SciPy 做统计检验、用 statsmodels 做时间序列分析、用 NumPy 做线性代数运算），不能只实现项目业务逻辑。
3. **连接部分**至少覆盖 4-5 个不同的核心领域（FRM、概率论、微积分、线性代数、随机微积分、时间序列等），且每个连接必须包含该领域的一个标准方法/概念 + 数学定义/公式 + 在本项目中的映射。
4. **严格禁止**将连接写成"项目业务特征对比"（如"这个稳定币和那个 LST 的区别"）——每个连接必须从一个核心领域的概念出发，落到本项目做实例化。
5. 判断标准：删除 DeFi/项目特定术语后，剩下可迁移的数学/统计/金融知识应当占到文件内容的 60% 以上。

## 不允许的行为
- 不得将模型训练数据中的事件直接写进事件库而不核实
- 不得使用已失效的 URL 作为一手来源
- 事件库少于 15 行或触发模式少于 3 种时不要提交终版
