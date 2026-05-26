# Blocker 记录 — Pendle LRT PT 折价策略前置分析

## Blocker #1：Pendle PT 历史 APR 数据不可获取

**状态：** ⏳ 未解决
**影响：** 步骤 4（息差结构分析）中无法获得 PT Implied APR 的 24 个月时间序列，只能用单一快照替代
**尝试路径：**
1. Pendle API v2 (`api-v2.pendle.finance/core/v1/1/markets`) — 仅返回实时数据，无历史端点
2. 历史价格端点 (`/markets/{address}/rates/historical`) — 404
3. 替代方案：需通过 Pendle Subgraph（The Graph 托管）或 Dune dashboard 获取
**推荐解决：** 在回测阶段前部署 Pendle Subgraph 数据抓取脚本

## Blocker #2：DeFiLlama Yields pufETH 数据覆盖不足

**状态：** ⏳ 无法解决（依赖数据源）
**影响：** pufETH 仅有 2 个月（2026-04 至 2026-05）APY 数据，不足以评估其 PT 策略的长期可靠性
**补充路径：** 可从 pufETH 官方质押合约直接获取历史收益率，但超出当前分析范围

## Blocker #3：WebFetch 跨源限制

**状态：** ✅ 已通过替代方案绕过
**影响：** Coinglass 资金费率页面、Pendle 文档页面、部分 DeFiLlama 页面无法通过 WebFetch 获取内容
**替代方案：**
- ETH 资金费率：直接通过 Binance API 获取完整序列（成功）
- Pendle 数据：通过 Pendle API v2 获取市场数据快照（成功，但不含历史）
- LRT APY：通过 DeFiLlama Yields API 获取（成功）

## Blocker #4：Pendle 非打币限制机制未获官方文档确认

**状态：** ⏳ 未完全解决
**影响：** 报告第 3 节中"非打币限制"部分基于协议机制推理（PT 作为代币可在二级市场交易），而非 Pendle 官方条款
**补充路径：** Pendle 白皮书/GitHub README 中应包含 PT 的完整技术说明，需在回测阶段前通读
