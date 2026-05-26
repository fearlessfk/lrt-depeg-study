# 13 — 压力测试方法论与尾部分析：情景生成、VaR 局限性与极值理论 FRM — 概率论与统计 — 时间序列 — 随机微积分

---

## 【一句话定义】

压力测试（Stress Testing）是一种**在预设极端市场情景下评估金融组合价值变化的风险管理方法**，弥补了 VaR（Value at Risk）无法捕捉尾部风险的固有缺陷；本项目中通过对 Ethena sUSDe PT 策略施加"USDe 极端脱锚""资金费率长期为负""协议暂停"三种情景，验证策略在尾部事件中的生存能力。

---

## 【数学定义】

### 1. VaR 的数学定义与固有局限

**VaR（Value at Risk）的定义：**

$$P(\Delta V \leq -\text{VaR}_{\alpha}) = 1 - \alpha$$

其中 $\Delta V$ 是组合价值在持有期内的变动，$\alpha$ 是置信水平（通常 95% 或 99%）。

**参数法 VaR（假设正态分布）：**

$$\text{VaR}_{95\%} = -(\mu_P - 1.645 \times \sigma_P) \times V_0$$

其中 $\mu_P$ 和 $\sigma_P$ 是组合收益率的均值和标准差。

**VaR 的核心局限（FRM 教材四宗罪）：**

| 缺陷 | 数学表达 | 对本项目的影响 |
|------|---------|--------------|
| 次可加性失败 | $\text{VaR}(X+Y) \not\leq \text{VaR}(X) + \text{VaR}(Y)$ | 组合分散化可能被错误估计 |
| 尾部信息丢失 | VaR 不关心超出阈值的损失大小 | 不知道"最坏情况"到底多坏 |
| 正态假设不成立 | 金融收益率呈尖峰厚尾（$kurtosis \gg 3$） | VaR 系统性低估真实风险 |
| 时间平稳性假设 | 假设收益率的分布不随时间变化 | 资金费率的 regime-switching 被忽略 |

**期望损失（Expected Shortfall / CVaR）的补位：**

$$\text{ES}_{\alpha} = \mathbb{E}[-\Delta V \mid -\Delta V > \text{VaR}_{\alpha}]$$

ES 是 VaR 尾部损失的**条件期望**，满足次可加性，是 FRM 推荐的 VaR 替代指标。

### 2. 情景压力测试的数学框架

**情景定义为对风险因子的变动向量：**

$$\mathbf{s} = (\Delta r_f, \Delta s_{credit}, \Delta s_{liquidity}, \Delta P_{USDe}, \Delta f_{funding})$$

每个情景 $s$ 下组合的价值变化：

$$\Delta V(\mathbf{s}) = \sum_{i=1}^{n} w_i \cdot v_i(\mathbf{s}) - V_0$$

其中 $w_i$ 是资产权重，$v_i(\mathbf{s})$ 是资产 $i$ 在情景 $\mathbf{s}$ 下的价值。

**情景生成的三类方法：**

1. **历史情景：** 从历史危机中提取 $\mathbf{s}$（如 2025-10 USDe 脱锚 → $\Delta P_{USDe} = -35\%$）
2. **假设情景：** 构建极端但逻辑自洽的 $\mathbf{s}$（如 Ethena 协议暂停 → $\Delta s_{credit} = +50\%$）
3. **敏感性分析：** 单因子变动，保持其他因子不变（$\frac{\partial V}{\partial r_f}, \frac{\partial V}{\partial s_{credit}}$）

### 3. 极值理论（EVT）—— 超越 VaR 的尾部建模

**广义极值分布（GEV）：**

$$G(z) = \exp\left[-\left(1 + \xi \cdot \frac{z - \mu}{\sigma}\right)^{-1/\xi}\right]$$

- $\mu$：位置参数（分布的"中心"）
- $\sigma$：尺度参数（分布的"宽度"）
- $\xi$：形状参数（尾部厚度）

$\xi < 0$ → Weibull 族（薄尾，有上界）
$\xi = 0$ → Gumbel 族（指数型尾部）
$\xi > 0$ → Fréchet 族（厚尾，多项式衰减）

**POT（Peaks Over Threshold）方法：**

对超过阈值 $u$ 的超出量 $y = z - u$ 拟合广义 Pareto 分布（GPD）：

$$H(y) = 1 - \left(1 + \frac{\xi \cdot y}{\tilde{\sigma}}\right)^{-1/\xi}, \quad y > 0$$

其实用价值在于可以直接估计超过 VaR 的尾部概率：

$$\hat{F}(z) = 1 - \frac{N_u}{n} \left(1 + \hat{\xi} \cdot \frac{z - u}{\hat{\tilde{\sigma}}}\right)^{-1/\hat{\xi}}, \quad z > u$$

### 4. 脱锚检测中的统计决策理论

检测问题等价于二元假设检验：

- $H_0$：USDe 正常锚定（$P_{USDe} \geq 0.99$）
- $H_1$：USDe 脱锚（$P_{USDe} < 0.99$）

**两类错误：**

$$\text{Type I Error: } \alpha = P(\text{拒绝 } H_0 \mid H_0 \text{ 为真}) = P(\text{错误报警})$$

$$\text{Type II Error: } \beta = P(\text{不拒绝 } H_0 \mid H_1 \text{ 为真}) = P(\text{漏报})$$

**检测阈值的最优选择——Neyman-Pearson 引理：**

给定最大允许 Type I 错误 $\alpha_0$，使得检测力 $1 - \beta$ 最大化的决策规则是似然比检验：

$$\Lambda(x) = \frac{f(x \mid H_1)}{f(x \mid H_0)} > \eta, \quad \text{其中 } \eta \text{ 由 } P(\Lambda > \eta \mid H_0) = \alpha_0 \text{ 确定}$$

本项目的三条件检测法是一个**多门限决策规则**——不等价于单似然比检验，但更直观可解释。

### 5. 资金费率的 Regime-Switching 模型

资金费率 $f_t$ 在两个 regime 之间切换：

$$f_t = \begin{cases} \mu_{bull} + \sigma_{bull} \cdot \varepsilon_t, & \text{牛市 regime}\\ \mu_{bear} + \sigma_{bear} \cdot \varepsilon_t, & \text{熊市 regime} \end{cases}$$

**转移概率矩阵：**

$$P = \begin{pmatrix} p_{bb} & 1-p_{bb} \\ 1-p_{bb} & p_{bb} \end{pmatrix}$$

其中 $p_{bb}$ 是停留概率，决定了 regime 的平均持续时间 $\mathbb{E}[\tau_{regime}] = \frac{1}{1-p_{bb}}$。

当 regime 从牛市切换到熊市时：
- $\mu_{bull} \approx +0.005\%/8h$ → $\mu_{bear} \approx -0.003\%/8h$
- 年化等效资金成本变化：$+6.8\% \to -4.1\%$（差距 ~11%/yr）
- 这对对冲策略的 PnL 来说是**主导性变量**——比 PT 折价本身的影响大 2-3 倍

---

## 【生活类比】

**VaR 就像天气预报说"明天降雨概率 5%"：**
- 95% VaR 告诉你"95% 的情况下损失不会超过 3%"——相当于"95% 的明天不会下雨"
- 但"5% 的下雨天"可能是小雨（损失 3.1%）也可能是台风（损失 50%）
- VaR 不区分小雨和台风——这就是它最大的缺陷
- ES（期望损失）则告诉你"如果下雨，平均是中雨量级"

**压力测试就像飞机的 crash test：**
- 正常飞行的应力测试（VaR）测试普通气流下的结构强度
- 压力测试模拟极端情况：引擎失效、机翼结冰、单发降落
- 这些情景本身发生概率极低（0.01%），但如果发生，必须是飞机能承受的
- PT 策略也是一样："USDe 跌到 $0.65"概率极低，但如果发生且策略爆仓，那之前的 99.9% 的盈利都没有意义

**Type I/II 错误就像癌症筛查：**
- Type I（假阳性）：告诉你得癌症了但你没得——徒增焦虑（触发交易信号但没赚钱）
- Type II（假阴性）：告诉你没得但你得了——错过最佳治疗（错过套利机会）
- 阈值设得越低（1% 偏离就报警），假阳性越多；阈值设得越高（5% 偏离才报警），假阴性越多

---

## 【为什么项目里用它】

### sUSDe PT 策略面临的核心问题

在 stablecoin_backtest 中，回测结果显示 sUSDe PT 策略在 2 年内表现稳定，Sharpe > 1.5，Max DD < 5%。但用户自然会问三个 "如果"：

**如果 USDe 像 2022 年 Luna 一样崩盘呢？**
→ 场景 1 回答了这个问题：2025-10 USDe -35% 脱锚场景下，PT 策略仍然盈利 $126.99（ROI=1.3%）。

这个反直觉的结论需要用压力测试来验证，也只有在压力测试下才能揭示：PT 恐慌折价提供了天然缓冲。

**如果 ETH 资金费率长期为负呢？**
→ 场景 2 揭示了一个更隐蔽的风险：sUSDe 底层 APY 从 10% 降到 2% 不会直接影响已有头寸（PT 收益在买入时已锁定），但它会影响 PT 市场的定价——新的 PT 折价率会更低，策略入场机会减少。

**如果 Ethena 协议被暂停呢？**
→ 场景 3 分析了非价格风险：PT 持有者面临"无法兑付"的极端情况。这个场景下 VaR 模型完全失效（因为 VaR 假设至少可以按市价平仓），只有压力测试能处理这种流动性丧失的情景。

### 为什么 VaR 不足以覆盖这些风险？

以 sUSDe PT 的 2 年回测为例：

- 日收益率 $\mu = 0.03\%$，$\sigma = 0.5\%$
- 参数法 VaR$_{95\%} = -(0.03\% - 1.645 \times 0.5\%) \times V_0 = -0.79\%$（每天最大损失不到 1%）
- 看起来非常安全

但参数法 VaR 假设了正态分布——在脱锚事件期间：
- 实际日收益率分布峰度 $\approx 15$（正态分布峰度 = 3）
- USDe -35% 脱锚事件对应的日收益率不在正态分布的 99.99% 分位内
- VaR 对此事件完全失明

### 不用这些概念会怎样？

- 不做压力测试，看到回测 Sharpe > 1.5 就直接上实盘——然后 USDe 脱锚 $0.65 那一周爆仓
- 不理解 Type I/II 错误权衡，就会把脱锚检测阈值设得太灵敏，每月触发 20 次假信号导致频繁换仓
- 不建模资金费率的 regime-switching，就会用"平均对冲成本 = 2%"来规划策略——实际上成本可能在 -5% 到 +8% 之间剧烈波动，均值没有预测意义

---

## 【代码实现 + 逐行解释】

### 1. VaR 计算与正态性检验（FRM + 概率论 → 代码）

```python
import numpy as np
import pandas as pd
from scipy import stats

def var_analysis(equity_curve_path: str) -> dict:
    """
    从权益曲线计算参数法 VaR、历史模拟 VaR，并用 Jarque-Bera
    检验收益率分布的正态性，验证 VaR 假设的有效性。
    """
    df = pd.read_csv(equity_curve_path, parse_dates=["timestamp"])
    equity = df["equity_usd"].values

    # 计算对数收益率（比简单收益率更接近正态分布）
    log_returns = np.diff(np.log(equity))

    # ── 1. 参数法 VaR（假设正态分布）──
    mu = np.mean(log_returns)
    sigma = np.std(log_returns, ddof=1)
    var_95_param = -(mu - 1.645 * sigma) * 100  # 转为 %
    var_99_param = -(mu - 2.326 * sigma) * 100

    # ── 2. 历史模拟 VaR（无分布假设）──
    var_95_hist = -np.percentile(log_returns, 5) * 100
    var_99_hist = -np.percentile(log_returns, 1) * 100

    # ── 3. 期望损失 ES / CVaR ──
    tail_5pct = log_returns[log_returns < np.percentile(log_returns, 5)]
    es_95 = -np.mean(tail_5pct) * 100

    tail_1pct = log_returns[log_returns < np.percentile(log_returns, 1)]
    es_99 = -np.mean(tail_1pct) * 100

    # ── 4. Jarque-Bera 正态性检验 ──
    # H0: 收益率服从正态分布
    # H1: 收益率不服从正态分布
    jb_stat, jb_pvalue = stats.jarque_bera(log_returns)

    # 峰度（正态分布峰度 = 3）
    kurtosis = stats.kurtosis(log_returns, fisher=True)  # fisher=True → excess kurtosis

    return {
        "mu_daily_pct": round(mu * 100, 4),
        "sigma_daily_pct": round(sigma * 100, 4),
        "var_95_param_pct": round(var_95_param, 4),
        "var_99_param_pct": round(var_99_param, 4),
        "var_95_hist_pct": round(var_95_hist, 4),
        "var_99_hist_pct": round(var_99_hist, 4),
        "es_95_pct": round(es_95, 4),
        "es_99_pct": round(es_99, 4),
        "excess_kurtosis": round(kurtosis, 4),
        "jb_stat": round(jb_stat, 2),
        "jb_pvalue": round(jb_pvalue, 6),
        "is_normal": jb_pvalue > 0.05,  # α=0.05 下是否拒绝正态性
        "var_underestimate_pct": round((var_95_param / var_95_hist - 1) * 100, 1),
    }

# 使用 sUSDe 回测结果
res = var_analysis(
    "stablecoin_backtest/results/susde_equity_curve.csv"
)
print(f"收益率均值: {res['mu_daily_pct']:.4f}%  标准差: {res['sigma_daily_pct']:.4f}%")
print(f"Jarque-Bera: stat={res['jb_stat']:.2f}  p={res['jb_pvalue']:.6f}  "
      f"{'正态' if res['is_normal'] else '非正态'}")
print(f"峰度(超额): {res['excess_kurtosis']:.2f}  "
      f"{'(厚尾)' if res['excess_kurtosis'] > 0 else '(薄尾)'}")
print(f"")
print(f"VaR 对比:")
print(f"  参数法 95%: {res['var_95_param_pct']:.4f}%")
print(f"  历史法 95%: {res['var_95_hist_pct']:.4f}%")
print(f"  期望损失95%: {res['es_95_pct']:.4f}%")
print(f"  VaR 低估: {res['var_underestimate_pct']:.1f}%")
print(f"")
print(f"VaR vs ES 差距: ES_95 - VaR_95_hist = {res['es_95_pct'] - res['var_95_hist_pct']:.4f}%  "
      f"{'(尾部风险大)' if res['es_95_pct'] - res['var_95_hist_pct'] > 0.1 else '(尾部风险小)'}")

# 输出预期:
# Jarque-Bera p ≪ 0.05（拒绝正态性）→ 参数法 VaR 不可靠
# 峰度 > 3（厚尾）→ VaR 低估尾部风险
# ES_95 > VaR_95_hist → 尾部损失的期望超过 VaR 阈值
```

### 2.极值理论 POT 建模（概率论与统计 → 代码）

```python
def fit_evt_pot(equity_curve_path: str, threshold_percentile: float = 90) -> dict:
    """
    用 Peaks-Over-Threshold 方法建模尾部损失分布。
    对超过 90 分位数的损失的拟合 GPD，估算极端风险。
    """
    df = pd.read_csv(equity_curve_path, parse_dates=["timestamp"])
    log_returns = np.diff(np.log(df["equity_usd"].values))

    # 取损失（负收益）的正值
    losses = -log_returns[log_returns < 0]

    # 阈值：损失的第 90 百分位数
    u = np.percentile(losses, threshold_percentile)
    exceedances = losses[losses > u] - u  # 超出量

    if len(exceedances) < 10:
        return {"error": "样本不足"}

    # 拟合 GPD: H(y) = 1 - (1 + ξ*y/σ̃)^(-1/ξ)
    # 用 MLE 估计 ξ（形状参数）和 σ̃（尺度参数）
    params = stats.genpareto.fit(exceedances, floc=0)  # floc=0 固定位置为 0
    xi, _, sigma_tilde = params  # genpareto.fit 返回 (shape, loc, scale)

    # 计算超阈值概率的尾部估计
    n = len(losses)
    n_u = len(exceedances)

    # 在 99% 和 99.5% 分位的 VaR（用 GPD 外推）
    # F(z) = 1 - (n_u/n) * (1 + ξ*(z-u)/σ̃)^(-1/ξ)
    for q, label in [(0.99, "99%"), (0.995, "99.5%")]:
        p_tail = 1 - q  # 尾概率（如 0.01）
        # z = u + (σ̃/ξ) * ((n*p_tail/n_u)^(-ξ) - 1)
        z = u + (sigma_tilde / xi) * (
            (n * p_tail / n_u) ** (-xi) - 1
        ) if xi != 0 else u + sigma_tilde * np.log(n * p_tail / n_u)
        print(f"  GPD-VaR {label}: {z*100:.4f}%  "
              f"(超阈值期望: {z + sigma_tilde/(1-xi)*100:.4f}%)" if xi < 1 else f"  ξ≥1: 期望无限")

    return {
        "threshold_u_pct": round(u * 100, 4),
        "n_exceedances": n_u,
        "gpd_xi": round(xi, 4),
        "gpd_sigma_tilde": round(sigma_tilde, 6),
        "tail_interpretation": (
            "Fréchet(厚尾)" if xi > 0 else (
            "Gumbel(指数尾)" if abs(xi) < 0.05 else "Weibull(薄尾)")
        ),
    }

res = fit_evt_pot("stablecoin_backtest/results/susde_equity_curve.csv")
print(f"GPD 拟合:")
print(f"  阈值 u: {res['threshold_u_pct']:.4f}%")
print(f"  超出数: {res['n_exceedances']}")
print(f"  ξ: {res['gpd_xi']} ({res['tail_interpretation']})")
print(f"  σ̃: {res['gpd_sigma_tilde']}")
```

**结果解读：** 如果 $\xi > 0.3$，尾部衰减速度慢于任何指数分布——意味着历史上没发生过的极端损失在统计上是可能的。这是实盘交易前必须知道的结论。

### 3. 压力测试的全因子敏感性分析（微积分 → 代码）

```python
def sensitivity_analysis(base_config, factor_ranges: dict) -> pd.DataFrame:
    """
    对策略 PnL 做多因子敏感性分析：
    每次改变一个风险因子，固定其他因子，测量 PnL 变化（≈ 偏导数）。
    """
    def run_pnl(config):
        eng = StablecoinEngine(config)
        eng.load_data()
        trades = eng.run()
        closed = [t for t in trades if t.exit_reason != "open"]
        return sum(t.net_pnl_usd for t in closed)

    base_pnl = run_pnl(base_config)
    rows = []

    for factor_name, values in factor_ranges.items():
        for val in values:
            # 创建新 config 并改变单因子
            new_config = StablecoinConfig(
                entry_threshold=base_config.entry_threshold,
                exit_threshold=base_config.exit_threshold,
                max_holding_days=base_config.max_holding_days,
                leverage=base_config.leverage,
            )
            setattr(new_config, factor_name, val)
            new_pnl = run_pnl(new_config)

            # 敏感度 = ΔPnL / Δfactor（近似偏导数）
            rows.append({
                "factor": factor_name,
                "value": val,
                "pnl_usd": round(new_pnl, 2),
                "sensitivity": round((new_pnl - base_pnl) / base_pnl * 100, 1),
            })

    return pd.DataFrame(rows)

# 定义因子范围
factor_ranges = {
    "entry_threshold": [0.05, 0.08, 0.12, 0.15, 0.20],
    "exit_threshold": [0.02, 0.03, 0.04, 0.05, 0.06],
    "leverage": [1.0, 1.5, 2.0, 2.5],
}

# df = sensitivity_analysis(StablecoinConfig(), factor_ranges)
# print(df.groupby("factor").agg({"sensitivity": ["min", "max", "std"]}))
# 
# 输出预期:
# entry_threshold: 最敏感因子（SD 最大）→ 入场阈值决定交易频率
# leverage: 线性影响 PnL（但超 2x 后借款成本非线性上升）
# exit_threshold: 敏感度最低 → 出场阈值在合理范围内影响有限
```

---

## 【和你学的 XX 的连接】

### 连接 1：概率论与统计（假设检验 → 脱锚检测阈值优化）

三条件检测法的阈值选择本质上是一个**统计决策问题**。用 Neyman-Pearson 框架分析：

**条件 A（偏离 > 1%）：** 等价于单样本 z-test
- $H_0$: $\mu = 0$（USDe 锚定）
- $H_1$: $\mu < 0$（USDe 脱锚）
- 检验统计量: $z = \frac{\bar{x} - 0}{\sigma / \sqrt{n}}$，其中 $\bar{x}$ 是小时偏离均值
- 阈值 1% 对应 $\alpha \approx 0.01$（即约 99% 置信水平）

**Type I / Type II 的权衡策略：**

$$\text{Cost} = C_{FP} \times \alpha + C_{FN} \times \beta$$

- $C_{FP}$：假报警成本（每次误报的交易损失 + 心理成本）≈ 0.1%
- $C_{FN}$：漏报成本（错过的套利机会）≈ 策略单次收益的 0.5-3%

当 $C_{FN} \gg C_{FP}$ 时，最优策略是降低阈值（提高灵敏度）——这正是为什么在 USDe 场景中即使条件 A 阈值设为 1%（偏高），还要加上条件 B（APY 跳升）作为辅助检测：两个条件的联合使用等效于降低了有效阈值。

这个框架与 03_depeg_detection 中的 z-score 阈值选择是同一个统计问题：那里的 z-score 阈值和这里的 USDe 偏离阈值都在做"信号 vs 噪音的分离"，区别是数据维度不同（那里是 LRT/ETH 比率，这里是 USDe/USD 价格）。

### 连接 2：FRM（VaR 的局限性 → ES 补位 → 压力测试兜底）

FRM 教材（Hull, 2018; Jorion, 2007）定义了三层风险计量框架，本项目的风险分析恰好对应了这三层：

| 层级 | 方法 | 本项目的实现 | 局限 |
|------|------|-------------|------|
| 第一层 | VaR | 参数法 + 历史模拟 VaR | 正态假设失败 + 尾部信息丢失 |
| 第二层 | ES/CVaR | `es_95` 计算 | 依赖历史数据的尾部，极端情况可能不在样本内 |
| 第三层 | 压力测试 | 三种情景 + GPD 外推 | 情景选择的主观性（"是否有更糟的场景？"） |

关键洞察：**三层是互补而非替代关系。** VaR 最"精确"但假设最多，压力测试最"粗糙"但假设最少。项目中 risk_analysis.md 的"LBTC 偏离 >5% 概率低但不可排除"和 stress_test.md 的"协议暂停不可估量损失"恰好对应了 Jorion 所说的——压力测试的结论不是数字，而是对生存能力的定性判断。

### 连接 3：随机微积分（Regime-Switching 模型 → 资金费率的非平稳性）

资金费率 $f_t$ 不能用固定的 SDE 描述，因为漂移项 $\mu$ 和扩散项 $\sigma$ 随市场状态变化：

$$df_t = \mu_t dt + \sigma_t dW_t, \quad \text{where } (\mu_t, \sigma_t) = \begin{cases} (\mu_B, \sigma_B) & \text{牛市}\\ (\mu_R, \sigma_R) & \text{熊市} \end{cases}$$

Regime 切换本身是一个 Markov 链：

$$P(s_t = j \mid s_{t-1} = i, s_{t-2}, ...) = P(s_t = j \mid s_{t-1} = i) = p_{ij}$$

这意味着资金费率序列有**状态依赖的持续性**，而非独立同分布。这对策略设计有深远影响：

- **全样本均值无意义：** 平均资金费率 = 2% 但 90% 的时间在牛市（5%）到 10% 在熊市（-3%），这个均值在熊市中完全不能代表成本
- **策略需要 regime-aware：** 项目中的 `hedge` 参数在牛市和熊市中产生完全不同的效果——牛市中对冲是"正收益"（做空收到 funding），熊市中变为"负成本"

这与 12 章中的 jump-diffusion 互补：jump-diffusion 描述**离散事件**（depeg），regime-switching 描述**状态的持续切换**（资金费率环境）。两种非线性的组合解释了为什么简单线性模型在 DeFi 策略中基本无效。

### 连接 4：微积分（链式法则 → 策略 PnL 的多因子敏感性）

策略 PnL 是多个因子的复合函数，可以用链式法则分解：

$$PnL = f(P_{USDe}, s_{credit}, r_{borrow}, f_{funding}, ...)$$

全微分：

$$d(PnL) = \frac{\partial PnL}{\partial P_{USDe}} dP_{USDe} + \frac{\partial PnL}{\partial s_{credit}} ds_{credit} + \frac{\partial PnL}{\partial r_{borrow}} dr_{borrow} + \frac{\partial PnL}{\partial f_{funding}} df_{funding}$$

sensitivity_analysis 函数中计算的就是这些偏导数的**数值近似**：

$$\frac{\partial PnL}{\partial \text{entry\_threshold}} \approx \frac{PnL(\text{entry}=0.08) - PnL(\text{entry}=0.05)}{0.08 - 0.05}$$

这个多因子敏感性分析与 12 章中的久期+凸性（单因子 Taylor 展开）的区别：久期分析针对的是"Impled APY"一个因子，而这里的 PnL 涉及**5 个以上的风险因子**，每个因子的统计特征（均值和波动率）都是策略风险评估的一部分。

### 连接 5：线性代数（脱锚检测中的协方差结构 → 降维）

三条件检测法（偏离 > 1% + APY 跳升 > 50% + 6h 合并）直觉上是三条独立规则，但可以用 PCA 视角理解：

三个条件的联合分布有隐式的协方差结构：

$$\Sigma = \begin{pmatrix} \sigma^2_{dev} & \rho_{dev, apy} \sigma_{dev} \sigma_{apy} & \rho_{dev, merge} \sigma_{dev} \sigma_{merge} \\ \rho_{dev, apy} \sigma_{dev} \sigma_{apy} & \sigma^2_{apy} & \rho_{apy, merge} \sigma_{apy} \sigma_{merge} \\ \rho_{dev, merge} \sigma_{dev} \sigma_{merge} & \rho_{apy, merge} \sigma_{apy} \sigma_{merge} & \sigma^2_{merge} \end{pmatrix}$$

在实际数据中，条件 A 和条件 B 高度相关（$\rho_{dev, apy} \approx 0.7-0.9$），因为 USDe 脱锚 → PT 恐慌折价 → APY 跳升是同一个因果链的两个表现。这意味着**用两个条件等效于增加了信噪比**（类似集成学习中的 bagging），而不是简单地做两次同样的检测。

更激进的方案：对三个条件做 PCA，提取第一主成分作为"综合脱锚指数"，用单一阈值做决策。这会简化代码但损失可解释性——项目中选择了可解释性优先。

---

## 进一步练习建议

### 一级（验证理解）

1. 假设日收益率 $\mu = 0.02\%$，$\sigma = 0.8\%$，计算参数法 95%/99% VaR 和 ES（假设正态分布）。如果实际尾部是 $t_3$ 分布（自由度为 3 的 t 分布），VaR 低估了多少？
2. 解释为什么 Jarque-Bera 检验 p < 0.05 意味着参数法 VaR 不可靠。画出正态分布和实际收益率分布的 QQ 图直观对比。
3. 在压力测试的场景 1 中，为什么 PT 策略在 USDe 脱锚到 $0.65 时仍能盈利？从"恐慌折价提供了天然缓冲"的角度用公式说明。

### 二级（调参观察）

4. 修改 `var_analysis` 中的置信水平，计算 VaR$_{90\%}$ 到 VaR$_{99.9\%}$ 的序列。画出 VaR 曲线，观察 VaR 随置信水平变化的跳跃点——跳跃点对应着极端事件的"聚类"。
5. 用 `stablecoin_backtest/data/susde_depeg_events.csv` 中的事件数据，拟合 Poisson 过程，估算脱锚事件的年均到达率 $\lambda$。然后用 Monte Carlo 模拟 $\lambda$ 的未来不确定性。

### 三级（跨领域迁移）

6. **期望损失 vs. 压力测试的整合：** 将压力测试的三个场景（USDe 脱锚、资金费率负值、协议暂停）映射到 ES 的尾部中——每个情景对应一个尾部区域。计算每个情景的"情景 ES"并与全样本 ES 比较，评估哪些尾部风险已被历史覆盖。
7. **极值理论的贝叶斯扩展：** 用贝叶斯方法估计 GPD 参数（$\xi, \tilde{\sigma}$），引入先验 $\xi \sim N(0.3, 0.1)$（假设适度厚尾）。比较 MLE 和 Bayesian 估计的 99.9% VaR 差异。提示：`pymc` 或 `emcee` 库。
8. **多资产压力测试：** 将 BTC LST PT 和 sUSDe PT 组合为一个 portfolio。构建相关性矩阵（假设 corr = 0.2-0.4 之间），模拟"BTC 暴跌 + USDe 脱锚"的联合极端场景（$\Delta P_{BTC} = -30\% + \Delta P_{USDe} = -20\%$），评估组合的生存能力。
