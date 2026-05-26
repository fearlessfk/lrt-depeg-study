# CLAUDE.md — Fixed Income Study

## 项目定位
PT（Principal Token）持有到期固收策略研究框架。主策略逻辑：固收类资产发生折价后入场，持有至到期（Hold-to-Maturity），追求绝对安全，不关心中间折价波动。

## 项目结构

```
fixed-income-study/
├── core/                     # PT HTM 主策略引擎
│   └── src/fixed_income_core/
│       ├── engine.py         # 回测引擎 (PTEngine)
│       ├── config.py         # 策略配置 (YAML驱动)
│       ├── metrics.py        # 绩效指标
│       ├── signal_framework.py  # 宏观信号检测
│       └── discount_monitor.py  # 折价监控
│
├── research_modules/         # 折价后自动调研模块
│   └── src/fixed_income_research/
│       ├── pt_pricing.py     # 收益率曲线/盈亏分析
│       ├── credit_analysis.py # 信用利差/Merton PD
│       ├── mdd_simulation.py  # 最大回撤蒙特卡洛
│       └── stress_testing.py  # 压力测试场景
│
├── shared/                   # 共享工具层
│   └── src/fixed_income_shared/
│       ├── pt_pricing.py     # PT定价核心 (单一权威实现)
│       ├── data_fetchers.py  # Binance/Pendle/DeFiLlama
│       ├── utils.py          # 路径/配置解析
│       └── logging_setup.py  # 统一日志
│   ├── data/                 # 历史CSV数据
│   ├── results/              # 回测结果
│   └── docs/                 # 归档报告+概念学习
│
└── archive/lrt-depeg-study/  # 原LRT项目归档 (.git保留)
```

## 核心工程纪律

- **No look-ahead bias** — 时间序列特征工程和回测必须严格检查未来函数
- **向量化优先** — DataFrame禁止for循环/iterrows
- **Logging替代print** — 使用 `fixed_income_shared.logging_setup.setup_logging()`
- **密钥不进代码** — 使用环境变量或YAML配置
- **改完主动跑验证** — `cd core && python scripts/run_backtest.py`

## 常用命令

```bash
# 安装
pip install -e shared/ && pip install -e core/ && pip install -e research_modules/

# 测试
pytest

# 运行回测
python core/scripts/run_backtest.py

# 运行优化
python core/scripts/run_optimization.py

# 运行分析
python research_modules/scripts/run_analysis.py --pt-price 0.95 --dte 90
```

## 参考文档
- `shared/docs/conception-learn/` — 概念学习文件 (含PT定价理论)
- `shared/docs/intern_A_outputs/` — LRT事件库报告+监控信号
- `shared/docs/validation_report.md` — 原有回测验证报告
- `archive/lrt-depeg-study/` — 完整原项目（含.git历史）
