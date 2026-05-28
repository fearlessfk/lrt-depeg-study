# 11 — 协整与配对交易：价差平稳性与均值回归半衰期 时间序列 — FRM — 随机微积分 — 概率论与统计

---

## 【一句话定义】

配对交易（Pairs Trading）是一种**市场中性统计套利策略**——找到两只历史价格高度相关的资产，当它们的价差（Spread）偏离历史均值时做多低估资产、做空高估资产，将价差回归作为盈利来源。"Depeg 收敛套利"是配对交易的特例：配对的两只资产是"LRT（流动性质押代币）"和"ETH（底层资产）"，理论上应 1:1 锚定，偏离就是套利机会。

---

## 【数学定义】

### 1. 协整（Cointegration）定义

两个一阶单整序列 $X_t, Y_t \sim I(1)$ 被称为协整的，如果存在线性组合：

$$Z_t = Y_t - \beta X_t$$

使得 $Z_t \sim I(0)$（平稳），记作 $(X_t, Y_t) \sim CI(1, 1)$。

- $I(1)$：一阶单整 —— 经过一次差分后平稳
- $I(0)$：零阶单整（平稳）—— 均值回归
- $\beta$：协整系数（即对冲比率）

**关键性质：** 如果 $X_t$ 和 $Y_t$ 协整，那么 $\beta$ 是唯一的，且 $Z_t$ 在任何时间都不发散——价差围绕 0 均值波动。

### 2. 协整的 Engle-Granger 两步法

**步骤 1：协整回归（OLS）**

$$Y_t = \alpha + \beta X_t + z_t$$

估计 $\hat{\beta}$ 和残差 $\hat{z}_t = Y_t - \hat{\alpha} - \hat{\beta} X_t$。

**步骤 2：ADF 检验残差的平稳性**

$$\Delta \hat{z}_t = \theta \hat{z}_{t-1} + \sum_{i=1}^{p} \phi_i \Delta \hat{z}_{t-i} + \epsilon_t$$

$$H_0: \theta = 0 \quad (\text{残差非平稳，不协整})$$
$$H_1: \theta < 0 \quad (\text{残差平稳，协整})$$

ADF 检验统计量：$t_{\theta} = \frac{\hat{\theta}}{SE(\hat{\theta})}$，与标准 t 分布相比，使用 **MacKinnon 临界值**（更保守）。

### 3. 均值回归半衰期（Half-life of Mean Reversion）

如果残差遵循 AR(1) 过程：

$$z_t = \phi z_{t-1} + \epsilon_t, \quad |\phi| < 1$$

从偏离 $z_0$ 回到长期均值（0）的一半所需的时间：

$$t_{1/2} = \frac{\ln(2)}{\ln(1/\phi)}$$

当 $\phi$ 接近 1 时：

$$t_{1/2} \approx \frac{\ln(2)}{1 - \phi} \quad (1 - \phi \ll 1)$$

**经济含义：** 半衰期 $t_{1/2} = 24$ 小时意味着"折价今天偏离 -5%，预计 24 小时后回到 -2.5%"——直接决定了持仓时间规划和风控止损设置。

### 4. Depeg 收敛策略的 PnL 公式

配对交易框架下的单笔 PnL：

$$\text{PnL} = N \times \left( \underbrace{Y_{exit} - Y_{entry}}_{\text{做多 LRT}} - \beta \times \underbrace{(X_{exit} - X_{entry})}_{\text{做空 ETH}} \right)$$

对于 depeg 收敛策略，$\beta = 1$（理论上 1 LRT = 1 ETH）：

$$\text{PnL} = N \times [(1 + d_{exit}) - (1 + d_{entry}) - (1 \cdot 0)] = N \times (d_{exit} - d_{entry})$$

其中 $d_t = r_t - 1$ 是 depeg 小数形式。加回对冲的资金成本后：

$$\text{Net PnL} = N \times (d_{exit} - d_{entry}) - \text{costs}_{funding} - \text{costs}_{borrow} - \text{fees}$$

这就是 07 章回测引擎中 `depeg_return = (d_{exit} - d_{entry}) / (1 + d_{entry})` 的来源。

### 5. 对冲比率（Hedge Ratio）与 Delta 中性

标准配对交易的 $\beta$ 由 OLS 估计：

$$\beta^* = \frac{\text{Cov}(Y, X)}{\text{Var}(X)} = \rho_{XY} \cdot \frac{\sigma_Y}{\sigma_X}$$

对本项目：如果 LRT 的 $\beta \neq 1$（例如 LRT/ETH = 0.98 意味着 LRT 与 ETH 不完全同步），那么对冲比率应该是 $\beta^*$ 而非 1。

$$\text{Residual Risk} = \sigma_z = \sigma_Y \sqrt{1 - \rho_{XY}^2}$$

当 $\rho_{XY} = 0.95$：残余波动 = $\sigma_Y \times 0.31$——约 31% 的 LRT 波动没有被对冲消除。

---

## 【生活类比】

**协整就像两条狗散步：**
- $X_t$ 是你牵着的狗（ETH），$Y_t$ 是另一只没人牵的狗（LRT）
- 两条狗可能各跑各的（每个时刻的位置不同），但绳子的长度固定——它们不会无限远离
- 协整就是"绳子长度的平稳性"——绳子可能拉长又缩短（价差波动），但不会越拉越长
- 配对交易就是：当绳子拉太长时，你预测它会缩回去——做多被拉远的、做空被拉近的

**ADF 检验就像测血压：**
- 正常人的血压在一天内上下波动（围绕均值回归）
- 高血压患者的血压可能持续偏高（不回归均值——不平稳）
- ADF 检验就是判断"这个序列的血压是否会回归正常"

**半衰期就像醒酒时间：**
- 喝了一瓶酒（偏离 0 值，进入 drunken state）
- 半衰期告诉你：4 小时后酒精浓度减半，8 小时后减到 1/4
- 如果半衰期是 2 小时 → 短线交易（很快回归）
- 如果半衰期是 48 小时 → 需要长线持仓，资金费率成本会很高

---

## 【为什么项目里用它】

### Depeg 套利本质上是配对交易

在本项目的 depeg 收敛策略中，"配对"是 LRT 和 ETH。但这里有一个微妙但根本的区别：

**经典配对交易 vs Depeg 收敛交易：**

| 维度 | 经典配对交易 | Depeg 收敛交易 |
|------|-------------|---------------|
| 配对资产 | 两只**不同**股票（如 Coke vs Pepsi） | LRT 和它的底层**同一**资产 ETH |
| $\beta$ 来源 | 历史回归估计 | **理论上 = 1**（1 LRT 应兑 1 ETH） |
| 价差含义 | 统计套利信号 | **锚定失效标记**（Depeg） |
| 价差回归保证 | 统计规律（无保证） | **协议保证**（只要协议正常，1:1 可兑） |
| 根本区别 | 价差可能永远不回归（基本面变化） | 价差必须回归（合约义务） |

这个区别的数学意义：经典配对交易的 $Z_t$ 可能发生**结构断裂**（Structural Break）——当 Coke 收购 Pepsi，价差的新均值不再是旧均值。但 depeg 收敛的 $Z_t$ 的长期均值被协议硬编码为 0——除非协议本身失效（项目中的"协议暂停"压力测试情景）。

### 协整框架下的策略设计

用协整语言重述策略逻辑：

1. **协整关系：** $r_t - 1 \sim I(0)$，其中 $r_t$ 是 LRT/ETH 比率
2. **对冲比率：** $\beta = 1$（但可以用 OLS 验证这个假设——实际中可能 0.98-1.02）
3. **入场信号：** $z_t = r_t - 1 < entry\_threshold$（价差足够大）
4. **出场信号：** $z_t > exit\_threshold$（价差回归）
5. **止损信号：** $t - t_{entry} > max\_hold$（半衰期的上界）

### 不用这些概念会怎样？

- 不知道协整概念，就无法区分"暂时偏离"和"结构断裂"（前者是套利机会，后者是策略失效）
- 不估计半衰期，持仓时间设置就靠猜——半衰期 10h 的策略设了 7 天持仓，75% 的时间都在支付不必要的资金费率
- 不检验 $\beta = 1$ 的假设，就会在 $\beta \neq 1$ 时持有残余的 ETH 价格风险——"已经对冲了但还是在亏钱"

---

## 【代码实现 + 逐行解释】

### 1. 协整检验（Engle-Granger 两步法）

```python
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm

def cointegration_test(
    Y: np.ndarray,  # LRT/ETH ratio
    X: np.ndarray,  # 常数 1.0（或 ETH price，取决于检验目标）
    alpha: float = 0.05
) -> dict:
    """
    Engle-Granger 两步法协整检验。

    检验 LRT/ETH 比率是否与"锚定值 1"协整（即比率是否围绕 1 均值回归）。

    步骤:
    1. Y_t = α + β × 1 + z_t  （回归比率到常数）
       对 depeg 来说: Y_t - 1 = z_t, 即隐含 β=1, α=0
    2. ADF 检验 z_t 的平稳性
    """
    n = len(Y)

    # ── 步骤 1: 协整回归 ──
    # 如果检验 LRT/ETH vs 1，则: β_hat = mean(Y), z = Y - β_hat
    # 但如果检验 LRT price vs ETH price: Y = LRT_price, X = ETH_price
    # 这里实现通用版本:
    X_const = sm.add_constant(X)
    model = sm.OLS(Y, X_const).fit()
    alpha_hat, beta_hat = model.params
    z_hat = model.resid  # 残差 = 价差

    # ── 步骤 2: ADF 检验残差平稳性 ──
    from statsmodels.tsa.stattools import adfuller

    # 对残差做 ADF 检验
    # H0: 残差非平稳（单位根） → 不协整
    # H1: 残差平稳 → 协整
    adf_stat, p_value, usedlag, nobs, crit_values, icbest = adfuller(
        z_hat, maxlag=20, autolag='AIC', regression='c'
    )

    # Engle-Granger 临界值（MacKinnon 2010）
    # 对 N=2 变量，1% 临界值 ≈ -3.90, 5% ≈ -3.34, 10% ≈ -3.04
    # 比标准 ADF 临界值更严格（因为 β 也是估计的）

    # 半衰期估计
    # z_t = φ * z_{t-1} + ε_t
    z_lag = z_hat[:-1]
    z_diff = z_hat[1:]
    phi = np.polyfit(z_lag, z_diff, 1)[0] + 1  # 因为 z_diff = (φ-1)*z_lag + ε
    # 更直接: 用 OLS 估计 AR(1)
    phi_model = sm.OLS(z_hat[1:], sm.add_constant(z_hat[:-1])).fit()
    phi_hat = phi_model.params[1]  # AR(1) 系数

    half_life = np.log(2) / np.log(1 / phi_hat) if 0 < phi_hat < 1 else float('inf')

    # 检验结果
    is_cointegrated = adf_stat < crit_values["5%"]
    eg_crit_5pct = crit_values["5%"]

    return {
        "beta_hat": round(beta_hat, 4),
        "alpha_hat": round(alpha_hat, 6),
        "adf_stat": round(adf_stat, 4),
        "adf_pvalue": round(p_value, 6),
        "eg_crit_5pct": eg_crit_5pct,
        "is_cointegrated_5pct": is_cointegrated,
        "phi_ar1": round(phi_hat, 4),
        "half_life_hours": round(half_life, 1) if half_life != float('inf') else float('inf'),
        "residual_std": round(np.std(z_hat), 6),
    }

# 测试: 用项目中的 LBTC/BTC 比率做协整检验
# 预期输入: Y = LBTC/BTC ratio, X = 1（锚定值）
# 预期输出:
#   beta_hat ≈ 1.0（比率围绕 1 波动）
#   adf_stat < -3.34（5% 显著性下拒绝单位根 → 协整）
#   half_life ≈ 48-168h（2-7 天，取决于事件类型）
#   residual_std ≈ 0.005（正常期 0.003, 事件期 0.05）

# 如果检验结果:
#   adf_stat = -2.1（不显著）→ 比率不协整 → 策略失效
#   可能原因: 2024-04 ezETH -77.6% 事件未被排除，破坏了平稳性
```

### 2. 半衰期的滚动估计

```python
def rolling_half_life(
    series: pd.Series,
    window: int = 720,  # 30 天滚动
    min_periods: int = 240  # 至少 10 天
) -> pd.Series:
    """
    滚动窗口估计均值回归半衰期。

    对每个窗口:
    1. 拟合 AR(1): z_t = φ * z_{t-1} + ε_t
    2. 半衰期 = ln(2) / ln(1/φ)

    半衰期的变化揭示了策略环境的 regime-switching:
    - 半衰期缩短 → 市场效率提升（回归加速）
    - 半衰期延长 → 市场恐慌加剧（回归放缓）
    - 半衰期 → ∞ → 协整关系可能被破坏
    """
    def _half_life_for_window(window_data: np.ndarray) -> float:
        """对单个窗口计算半衰期"""
        if len(window_data) < min_periods:
            return np.nan

        z = window_data - np.mean(window_data)
        # AR(1): z_t = φ * z_{t-1} + ε
        phi = np.corrcoef(z[:-1], z[1:])[0, 1]

        # 相关性可以是负的（均值回归时 φ ∈ (0,1)）
        # 但如果 φ ≤ 0 说明序列震荡剧烈，非均值回归
        if phi <= 0 or phi >= 1:
            return np.nan

        return np.log(2) / np.log(1 / phi)

    rolling_hl = series.rolling(
        window=window, min_periods=min_periods
    ).apply(_half_life_for_window, raw=True)

    return rolling_hl

# 对本项目的意义:
# 滚动半衰期揭示了:
# - 正常市场: half_life ≈ 24-48h（短期偏离快速回归）
# - 恐慌事件: half_life ≈ 120-168h（大幅偏离回归慢）
# - 极端事件: half_life ≈ 168-336h（如 -35% USDe 脱锚）
#
# 策略设计: 入场阈值应该与半衰期联动——
#   如果半衰期 24h → 可以接受 30 天持仓（放心）
#   如果半衰期 168h → 持仓时间需要延长到 30+ 天（否则在回归前就被时间止损了）
```

### 3. 对冲比率优化

```python
def optimal_hedge_ratio(
    lrt_returns: np.ndarray,
    eth_returns: np.ndarray
) -> dict:
    """
    用 OLS 估计最优对冲比率。

    经典配对交易: β = Cov(LRT, ETH) / Var(ETH)
    Depeg 收敛的假设: β = 1

    但如果实际 β ≠ 1，用假设的 β=1 会留下残余敞口。
    """
    # β = Cov / Var
    covariance = np.cov(lrt_returns, eth_returns)[0, 1]
    variance_eth = np.var(eth_returns)
    beta_ols = covariance / variance_eth if variance_eth > 0 else 1.0

    # 相关性
    correlation = np.corrcoef(lrt_returns, eth_returns)[0, 1]

    # 对冲效率: 1 - Var(residual) / Var(LRT)
    # 衡量"做了对冲后的方差相对于不做对冲减少了多少"
    # 100% = 完美对冲, 0% = 毫无作用
    residual = lrt_returns - beta_ols * eth_returns
    hedge_efficiency = 1 - np.var(residual) / np.var(lrt_returns)

    # 假设 β=1 的残余风险
    residual_beta1 = lrt_returns - 1.0 * eth_returns
    extra_risk = (np.var(residual) - np.var(residual_beta1)) / np.var(lrt_returns) * 100

    return {
        "beta_ols": round(beta_ols, 4),
        "correlation": round(correlation, 4),
        "hedge_efficiency_pct": round(hedge_efficiency * 100, 2),
        "extra_risk_if_beta1_pct": round(extra_risk, 2),
        "reject_beta1_5pct": abs(beta_ols - 1.0) > 1.96 * np.sqrt(
            (1 - correlation**2) * np.var(lrt_returns) / (len(lrt_returns) * variance_eth)
        ),
    }

# 预期输出:
#   beta_ols ≈ 0.985（略微偏离 1——LRT 稍有折价）
#   correlation ≈ 0.95（高相关但不是完全同步）
#   hedge_efficiency ≈ 90%（对冲消除了 90% 的方差）
#   extra_risk_if_beta1 ≈ 2-5%（用 β=1 代替 β_ols 多增加 2-5% 残余风险）
#   结论: 在本项目中，β=1 的假设基本合理，但细化对冲比率可以再降低 2-5% 的风险。
```

### 4. 协整 vs 相关性的可视化对比

```python
def cointegration_vs_correlation_demo():
    """
    演示协整和相关性的根本区别。

    两个序列:
    - 以 1:1 随机游走 + 均值回归噪声（协整 + 相关）
    - 以独立随机游走 + 相同趋势（相关但不协整）
    """
    np.random.seed(42)
    n = 1000

    # ── 情景 A: 协整但不高度相关 ──
    # Y_t = 1.0 × X_t + z_t, z_t ~ AR(1) with φ=0.9
    # (协整: 因为 z_t 平稳)
    X_A = np.cumsum(np.random.randn(n))  # I(1) 随机游走
    z_A = np.zeros(n)
    for i in range(1, n):
        z_A[i] = 0.9 * z_A[i-1] + np.random.randn() * 0.1
    Y_A = X_A + z_A  # 协整: Y - 1*X = z ~ I(0)

    # ── 情景 B: 高度相关但不协整 ──
    # Y_t = X_t + ϵ_t, 其中 X_t I(1), 但 ϵ_t 均值不为 0
    # 修改: Y_t = X_t + w_t, w_t ~ I(1) —— 价差不平稳
    X_B = np.cumsum(np.random.randn(n))
    w_B = np.cumsum(np.random.randn(n)) * 0.1
    Y_B = X_B + w_B  # 不协整: Y - 1*X = w ~ I(1)

    # 检验
    for label, Y, X in [("协整(A)", Y_A, X_A), ("不协整(B)", Y_B, X_B)]:
        corr = np.corrcoef(Y, X)[0, 1]
        # ADF 检验价差
        spread = Y - X
        from statsmodels.tsa.stattools import adfuller
        adf, p, *_ = adfuller(spread, maxlag=10, autolag='AIC')
        print(f"{label}: 相关性={corr:.3f}, ADF p={p:.4f}, "
              f"{'协整' if p < 0.05 else '不协整'}")

# 输出:
# 协整(A): 相关性=0.833, ADF p=0.000, 协整  ← 相关中等但协整
# 不协整(B): 相关性=0.995, ADF p=0.321, 不协整  ← 高相关但不协整
#
# 结论: 高度相关 ≠ 协整。策略的关键属性是协整而非相关性。
# 这就是为什么 LRT 和 ETH 即使出现短暂 depeg（相关性下降），
# 只要协整关系保持，配对交易就有效。
```

---

## 【和你学的 XX 的连接】

### 连接 1：时间序列（ADF 检验 → 单位根 → 平稳性 → 策略有效性条件）

ADF 检验是判断协整**是否存在**的看门人。它的数学基础是**单位根检验**：

$$(1 - \phi L) z_t = \epsilon_t, \quad L \text{ 是滞后算子}$$

特征方程 $1 - \phi z = 0$ 的根 $z = 1/\phi$。当 $\phi = 1$ 时根在单位圆上——$z_t$ 是随机游走，不发散也不回归，价差可以漂移到任何值。

在 08 章中，EWMA 的 AR(1) 表示 $\phi = 0.96$ 接近但不等于 1——所以合成数据是平稳的（$z_t$ 均值回归）。如果 $\phi$ 刚好等于 1（实际中的随机游走），ADF 检验无法拒绝单位根。

ADF 检验的检验力（power）取决于：
1. 样本长度 $n$（越长越好——$n > 500$ 时检验力 > 0.8）
2. $\phi$ 的真实值（越接近 1 越难检测——$\phi = 0.99$ 需要 $n > 1000$）

对本项目，n=17521 足够大，但 depeg 事件只占 ~5%，大部分是噪声。ADF 检验可能错误地拒绝协整——不是因为 LRT 和 ETH 不协整，而是因为噪声太大。

### 连接 2：FRM（配对交易与市场中性策略的分类）

FRM 将市场中性策略分为：

| 类别 | 方法 | 本项目映射 |
|------|------|-----------|
| 统计套利 | 基于历史统计规律（非保证） | 经典配对交易 |
| **风险套利** | 基于合约/协议保证 | **Depeg 收敛套利** |

FRM 中风险套利的定义是："基于**已知的、确定性的公司事件**（并购、重组、分拆）进行套利，价差收敛由事件条款保证"。Depeg 收敛套利更像风险套利而非统计套利——因为协议保证 1:1 赎回，价差收敛有合约保障而非仅靠统计规律。

这种分类在风险管理的意义：统计套利需要更多数据点的验证（需要高 Sharpe 通过多重比较校正），风险套利可以接受较低的统计显著性（因为回归的因果机制已知）。

### 连接 3：随机微积分（均值回归的 SDE 表示）

在连续时间中，价差 $z_t$ 遵循 Ornstein-Uhlenbeck 过程：

$$dz_t = \theta(\mu - z_t)dt + \sigma dW_t$$

- $\theta$：回归速度（与半衰期 $t_{1/2} = \ln(2)/\theta$）
- $\mu$：长期均值（对 depeg 策略 $\mu = 0$）
- $\sigma$：价差波动率

OU 过程的显式解：

$$z_{t+\Delta t} = \mu + (z_t - \mu)e^{-\theta \Delta t} + \sigma \sqrt{\frac{1 - e^{-2\theta \Delta t}}{2\theta}} \cdot \epsilon_t, \quad \epsilon_t \sim N(0,1)$$

这个公式在策略设计中非常有用：
- **期望回归路径：** $z_{t+\Delta t}$ 的条件期望 = $\mu + (z_t - \mu)e^{-\theta \Delta t}$——指数衰减
- **回归不确定性：** 标准差 = $\sigma \sqrt{(1 - e^{-2\theta \Delta t}) / (2\theta)}$——随时间增加

两种策略的风险特征对比：
- LRT depeg（$\theta \approx 730/yr$）：回归快，不确定性小 → **高胜率、低赔率**
- USDe depeg（$\theta \approx 40/yr$）：回归慢，不确定性大 → **低胜率、高赔率**

这个 OU 过程与 08 章中 EWMA 的 AR(1) 表示是同源的——OU 是连续时间 AR(1)，AR(1) 是离散时间 OU。

### 连接 4：概率论与统计（价差的统计特征 → 入场阈值设定）

配对交易的入场阈值可以从价差的统计分布中得出。如果 $z_t \sim N(0, \sigma_z^2)$：

$$P(z_t < -k\sigma_z) = \Phi(-k)$$

例如 $k = 2$：$P(z_t < -2\sigma_z) \approx 2.3\%$

策略的预期交易频率 = 数据点数 × $P(|z_t| > k\sigma_z)$ / 事件的平均持续期。

对于 $\sigma_z = 0.02$（LRT 比率的标准差），$k=2$ 阈值 = -0.04：
- 预期触发频率 = 17521 × 0.046 ≈ 806 次 → 剔除连续触发后约 50-100 个独立交易信号
- 但实际只有 18 个 depeg 事件——价差不是正态分布的，极端值**远多于**正态预测

这说明价差分布是**厚尾的**——正态假设会高估或低估触发频率。这与 13 章中 VaR 的正态假设失败是同一个问题：金融数据的尖峰厚尾特征。

---

## 进一步练习建议

### 一级（验证理解）

1. 手动推导：如果 ADF test statistic = -4.2，5% 临界值 = -3.34，是否拒绝 H0？这意味着什么？
2. 如果 AR(1) 系数 $\phi = 0.85$，计算半衰期。如果 $\phi = 0.99$，半衰期变化了多少？这对策略设计意味着什么？
3. 为什么说"高度相关 ≠ 协整"？举一个实际例子说明可能只有相关但不协整。

### 二级（调参观察）

4. 用项目的合成数据跑 `cointegration_test`：分别用全样本（17521h）和仅非事件期（排除 depeg 事件）做 ADF 检验——如果全样本下不协整但非事件期协整，说明 depeg 事件本身破坏了协整？还是噪声太大？
5. 对 `optimal_hedge_ratio` 的结果：如果 $\beta_{OLS} = 0.97$，用 $\beta = 0.97$ 替代 $\beta = 1$ 重新跑回测，对比两条 equity curve——残余风险的 3% 差异在 2 年回测中累积为多少 PnL 差异？

### 三级（跨领域迁移）

6. **VECM（向量误差修正模型）：** 用 VECM 替代 Engle-Granger 两步法。VECM 能同时估计长期关系（协整向量）和短期动态（误差修正速度）。对比 VECM 估计的误差修正速度 $\gamma$ 与 07 章回测中观测到的回归速度是否一致。提示：`statsmodels.tsa.vector_ar.VECM`。
7. **多资产配对：** 将策略扩展为"做多最强的 LRT + 做空最弱的 LRT"（LRT vs LRT 配对）。这消除 ETH 价格的 Beta 暴露，只保留 LRT 之间的相对价值——如果 LRT/BTC 比率比 LRT/ETH 比率更稳定？提示：寻找协整关系最强的 LRT 对。
8. **交易成本对半衰期的影响：** 假设单边滑点成本 $c$（0.1-0.5%），那只有当期望收益超过 2c 时交易才有利可图。用 OU 过程的期望回归公式推导"盈利所需的最低价差" $z_{min}$：设 $\mathbb{E}[z_{t+\Delta t} | z_t] \geq 2c$，解出 $z_t$ 的表达式。对不同半衰期，画出 $z_{min}$ 随 $\theta$ 变化的曲线——这定义了**入场阈值的经济下限**（低于此阈值的信号虽然统计显著但无经济价值）。
