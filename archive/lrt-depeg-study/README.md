# LRT Depeg Study

Liquid Restaking Token (LRT) depeg 事件研究与量化回测框架。

## 项目目标

在 24 个月（2024-05 → 2026-05）内找出 6 个主流 LRT 的所有 depeg 事件，构建事件驱动的收敛套利回测引擎，输出可验证的量化交易策略。

## 产出

### 事件库 (`intern_A_outputs/`)

| 文件 | 内容 |
|------|------|
| `events_database.csv` | 18 个已验证 depeg 事件（含 event_id、时间、max_depeg、TVL） |
| `depeg_patterns.md` | 3 种触发模式分析 |
| `monitoring_signals.md` | 7 条实时监控信号 |
| `strategy_rules.md` | 交易策略规则文档 |

### 量化回测 (`quant_backtest/`)

| 模块 | 功能 |
|------|------|
| `fetch_data.py` | 合成校准数据管道（基于 18 个事件 + 白噪声） |
| `backtest_engine.py` | 核心回测引擎（状态机、分批、资金费率、杠杆） |
| `optimize.py` | 两阶段网格搜索（405 参数组合 → Top 30） |
| `robustness.py` | 鲁棒性测试（样本外、敏感性、稳定性、蒙特卡洛） |
| `qualitative.py` | 定性风险分析（流动性、协议暂停、利率、资金费率） |
| `validation_report.md` | 完整验证报告 |

### 概念学习 (`conception-learn/`)

11 个概念详解文件，覆盖回测引擎、合成数据、网格搜索、蒙特卡洛、DeFi 风险管理。

## 核心发现

- 最优参数：entry=-12%, exit=-1%, hold=168h, lev=1.5x
- 2 年 Sharpe 3.61，最大回撤 6.4%，Win Rate 100%
- 全部收益来自 rsETH E014（KelpDAO bridge hack, -16.24%）单一事件
- 最严重风险：DEX 流动性枯竭和协议暂停（非市场波动）

## 数据说明

LRT/ETH 比率基于**合成校准法**——源自 18 个已验证事件的结构化路径加上白噪声。所有结果基于合成数据，仅供参考，非真实市场表现。

## 技术栈

- Python 3.12, Pandas, NumPy
- Binance API（ETH 价格、资金费率）
- 事件驱动回测引擎（非向量化，状态机架构）

## 许可

MIT
