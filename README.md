# Fixed Income Study

PT（Principal Token）持有到期固收策略研究框架。

## 策略核心

**持有到期（Hold-to-Maturity）**：当固收类资产（PT）发生折价时入场，持有至到期，追求绝对安全。

三个核心模块：
1. **Core** — PT HTM 回测引擎 + 宏观信号检测 + 折价监控
2. **Research Modules** — 折价后自动执行的基本面/信用/压力测试分析
3. **Shared** — PT定价数学、数据获取、工具函数

## 快速开始

```bash
pip install -e shared/ && pip install -e core/ && pip install -e research_modules/
python core/scripts/run_backtest.py
```

## 项目来源

本项目的 `archive/lrt-depeg-study/` 目录为原 LRT Depeg 量化研究项目归档，保留完整 git 历史。
可复用的数据和文档已同步至 `shared/data/` 和 `shared/docs/`。
