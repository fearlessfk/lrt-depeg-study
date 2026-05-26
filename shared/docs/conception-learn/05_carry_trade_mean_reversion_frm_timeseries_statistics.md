# 模块 5：Ornstein-Uhlenbeck 过程与 Carry Trade——均值回归的随机微分方程视角

> 对应项目：lrt-depeg-study
> 涉及领域：随机微积分 · FRM · 时间序列 · 概率论与统计 · 微积分

---

## 一、Ornstein-Uhlenbeck 过程——带弹性力的随机游走

---

### 【一句话定义】

Ornstein-Uhlenbeck（OU）过程是一个均值回归的随机过程——偏离越远，被拉回均值的"弹力"越大；它被用来建模 LRT 折价率的动态：恐慌时偏离 ETH 锚定（冲击），随时间推移恢复到锚定水平（均值回归）。

---

### 【数学定义】

**OU 过程的随机微分方程（SDE）：**

$$dX_t = \theta(\mu - X_t)dt + \sigma dW_t$$

其中：
- $X_t$：状态变量（如 LRT/ETH 比率偏离 1 的折价幅度）
- $\theta > 0$：均值回归速度（mean reversion speed），单位 $\text{time}^{-1}$。$\theta$ 越大，系统拉回均值的力越强
- $\mu$：长期均值（long-term mean），理论上 LRT 折价的 $\mu = 0$（完全锚定）
- $\sigma$：瞬时波动率（instantaneous volatility），衡量随机冲击的大小
- $dW_t$：标准布朗运动增量

**显式解：**

应用伊藤引理于 $f(X_t, t) = X_t e^{\theta t}$，得到 OU 过程的显式解：

$$X_t = X_0 e^{-\theta t} + \mu(1 - e^{-\theta t}) + \sigma \int_0^t e^{-\theta(s-t)} dW_s$$

三项分解：
1. **初始条件的衰减** $X_0 e^{-\theta t}$：初始偏离以指数速度 decay，半衰期 $t_{1/2} = \ln(2)/\theta$
2. **向长期均值的收敛** $\mu(1 - e^{-\theta t})$：随时间推移拉向 $\mu$
3. **随机波动累积** $\sigma \int e^{-\theta(s-t)} dW_s$：过去所有随机冲击的加权和，权重随时间指数衰减

**条件分布：**

$$X_t | X_0 \sim \mathcal{N}\left(\mu + (X_0 - \mu)e^{-\theta t}, \frac{\sigma^2}{2\theta}(1 - e^{-2\theta t})\right)$$

**平稳分布：**

当 $t \to \infty$：

$$X_\infty \sim \mathcal{N}\left(\mu, \frac{\sigma^2}{2\theta}\right)$$

平稳方差 $\frac{\sigma^2}{2\theta}$ 体现了 $\theta$ 和 $\sigma$ 的权衡——回归速度越快（$\theta$ 大），或波动越小（$\sigma$ 小），平稳分布越集中。

**离散化（Euler-Maruyama）：**

实际应用中，用一阶自回归（AR(1)）近似：

$$X_{t+1} = \phi X_t + (1-\phi)\mu + \epsilon_t, \quad \epsilon_t \sim \mathcal{N}(0, \sigma_\epsilon^2)$$

其中 $\phi = e^{-\theta \Delta t} \approx 1 - \theta \Delta t$（当 $\Delta t$ 小时）。从 AR(1) 系数 $\phi$ 反推 $\theta$：

$$\theta = -\frac{\ln(\phi)}{\Delta t}$$

---

### 【生活类比】

OU 过程就像**拴着橡皮筋的网球**：

- 你用力把网球往左边拉（depeg 冲击）→ $X_t$ 偏离 $\mu$
- 橡皮筋的弹力 $-\theta(X_t - \mu)$ 把它往回拉 → 弹力与偏离幅度成正比
- $\theta$ 越大 → 橡皮筋越紧 → 回归越快
- 随机项 $\sigma dW_t$ = 有人在旁边不时推一下球（市场噪声）
- 当你松手（恐慌消退），球以指数速度弹回中心位置

LRT depeg 场景：
- rswETH $X_0 = -12.84\%$（E013，2025-07-09）
- $\theta \approx 365$（约 1 天恢复）
- 半衰期 $t_{1/2} = \ln(2)/365 \approx 0.0019 \text{年} \approx 17 \text{小时}$

---

### 【为什么项目里用它】

**项目遇到了什么问题：** 事件库 18 个 depeg 事件 100% 恢复，说明折价具有均值回归特性。但直觉上"恐慌时买入等恢复"的策略需要量化：回归速度多快？回归的可靠性如何？尾部风险有多大？

**为什么是这个概念解决：** OU 过程提供了完整的定量框架：
1. $\theta$ = 回归速度 → 决定持有时间（rswETH 17h vs macro_shock 8h vs security_incident 8天）
2. $\mu$ = 长期锚定水平 → 验证 depeg 是否真的回到 0（t-test 确认）
3. $\sigma / \sqrt{2\theta}$ = 平稳分布的标准差 → 衡量正常波动范围
4. $t_{1/2}$ = 半衰期 → 策略持有期的基准

**不用会怎样：** 你只能定性说"折价一般会恢复"，无法回答"持有 3 天够不够"或"5% 折价时入场需要承受多大的尾部风险"。

---

## 二、半衰期与回归速度估计——从事件数据中学习

---

### 【数学定义】

**AR(1) 拟合与 $\theta$ 估计：**

对离散观测 $\{X_0, X_1, ..., X_n\}$（间隔 $\Delta t$），最小二乘估计 $\phi$：

$$\hat{\phi} = \frac{\sum_{i=1}^{n-1} (X_i - \bar{X})(X_{i+1} - \bar{X})}{\sum_{i=1}^{n-1} (X_i - \bar{X})^2}$$

然后 $\hat{\theta} = -\ln(\hat{\phi}) / \Delta t$。

**半衰期（Half-life）：**

偏离从其当前值衰减一半所需的时间：

$$t_{1/2} = \frac{\ln(2)}{\theta}$$

当 $\phi \approx 1$（高度持久）时，一阶近似 $t_{1/2} \approx \frac{\ln(2)}{1 - \phi} \times \Delta t$。

**似然比检验（Likelihood Ratio Test）：**

检验 $H_0: \theta = 0$（无均值回归，单位根）vs $H_1: \theta > 0$（均值回归）：

$$LR = -2\ln\left(\frac{L(\theta=0)}{L(\theta=\hat{\theta})}\right)$$

其中 $L$ 是条件似然函数。在 $H_0$ 下，$LR \sim \chi^2_1$。

---

### 【生活类比】

估算 $\theta$ 就像测**橡皮筋的弹性系数**：

- 你把橡皮筋拉长到 10cm（depeg 10%）
- 松手后测量它回到 5cm（半衰期）的时间
- 如果 2 小时回到 5cm → $\theta = \ln(2)/2 \approx 0.35 / \text{小时}$
- 如果 2 天才回到 5cm → $\theta = \ln(2)/48 \approx 0.014 / \text{小时}$（橡皮筋松了）

在项目中，分别计算五种触发类型的 $\theta$：airdrop_dump（111h）→ $\theta \approx 150$，macro_shock（12h）→ $\theta \approx 730$——两者的回归速度差了 5 倍。

---

### 【代码实现 + 逐行解释】

```python
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.tsa.stattools import adfuller
import statsmodels.api as sm

# ============================================================
# 1. 从事件数据估计 OU 参数
# ============================================================

def estimate_ou_parameters(prices, dt=1.0):
    """
    从离散观测估计 OU 过程参数
    
    将 SDE dX = θ(μ-X)dt + σdW 离散化为 AR(1):
    X_{t+1} = α + β X_t + ε_t
    其中 β = e^{-θdt}, α = μ(1-β), Var(ε) = σ²(1-β²)/(2θ)
    
    Parameters:
    - prices: 价格序列（偏离值，如 0.05 = 5% 折价）
    - dt: 采样间隔（默认 1 天）
    
    Returns:
    - theta: 均值回归速度（年化）
    - mu: 长期均值
    - sigma: 瞬时波动率
    - half_life: 半衰期（年）
    """
    X = np.array(prices)
    n = len(X)
    
    # 构建 AR(1) 回归: X_{t+1} = α + β X_t
    X_t = X[:-1]   # 当前值
    X_t1 = X[1:]   # 下一时刻值
    
    # 加截距项的 OLS 回归
    X_t_with_const = sm.add_constant(X_t)
    model = sm.OLS(X_t1, X_t_with_const).fit()
    # 等价于: [X_2, X_3, ...] = α + β[X_1, X_2, ...]
    
    alpha = model.params[0]  # 截距
    beta = model.params[1]   # AR(1) 系数
    # β = e^{-θdt} → θ = -ln(β)/dt
    
    # 残差标准差
    residuals = model.resid
    sigma_eps = np.std(residuals, ddof=2)
    
    # 反推 OU 参数
    theta = -np.log(beta) / dt
    mu = alpha / (1 - beta)  # 因为 α = μ(1-β)
    # σ² = Var(ε) × 2θ / (1 - β²) （从离散到连续的转换）
    sigma = sigma_eps * np.sqrt(2 * theta / (1 - beta**2))
    
    half_life = np.log(2) / theta
    
    # 均值回归的 t 检验：H0: β >= 1 (无均值回归)
    t_stat = (beta - 1) / model.bse[1]  # t 统计量（单侧检验）
    p_value = stats.t.sf(t_stat, df=n-2)  # 单侧 p 值
    
    # ADF 检验
    adf_stat, adf_pvalue, _, _, crit_values, _ = adfuller(X, maxlag=1)
    
    return {
        'theta': theta,
        'mu': mu,
        'sigma': sigma,
        'half_life': half_life,
        'beta': beta,
        'alpha': alpha,
        't_stat_mean_reversion': t_stat,
        'p_value': p_value,
        'adf_stat': adf_stat,
        'adf_pvalue': adf_pvalue,
        'n_obs': n,
    }

# 合成测试数据：OU 过程模拟
np.random.seed(42)
n_points = 100
theta_true, mu_true, sigma_true = 50, 0, 0.02
dt = 1/365  # 日频

# 用 Euler 离散化模拟 OU 路径
X = np.zeros(n_points)
X[0] = -0.05  # 初始 5% 折价
for t in range(1, n_points):
    dW = np.random.normal(0, np.sqrt(dt))
    X[t] = X[t-1] + theta_true * (mu_true - X[t-1]) * dt + sigma_true * dW

# 拟合参数
est = estimate_ou_parameters(X, dt=dt)
print(f"=== OU 参数估计 ===")
print(f"{'参数':<15} {'真实值':<12} {'估计值':<12} {'差异(%)':<12}")
print("-" * 50)
print(f"{'θ (回归速度)':<15} {theta_true:<12.1f} {est['theta']:<12.1f} {abs(est['theta']-theta_true)/theta_true*100:<12.1f}")
print(f"{'μ (长期均值)':<15} {mu_true:<12.2f} {est['mu']:<12.4f} {'':<12}")
print(f"{'σ (波动率)':<15} {sigma_true:<12.4f} {est['sigma']:<12.4f} {abs(est['sigma']-sigma_true)/sigma_true*100:<12.1f}")
print(f"{'半衰期(天)':<15} {np.log(2)/theta_true*365:<12.1f} {est['half_life']*365:<12.1f} {'':<12}")
print(f"\n均值回归 t 统计量: {est['t_stat_mean_reversion']:.2f} (p={est['p_value']:.4f})")
print(f"ADF 统计量: {est['adf_stat']:.2f} (p={est['adf_pvalue']:.4f})")
print(f"ADF 1% 临界值: -3.50")
print(f"结论: {'均值回归显著' if est['p_value'] < 0.05 else '无法拒绝随机游走'}")

# ============================================================
# 2. 按触发类型计算 Theta
# ============================================================

# 模拟项目事件库中的数据（小时级恢复）
event_types = {
    'airdrop_dump': {'mean_recovery_hours': 111, 'n_events': 2},
    'macro_shock': {'mean_recovery_hours': 12, 'n_events': 3},
    'liquidity_crisis': {'mean_recovery_hours': 60, 'n_events': 7},
    'security_incident': {'mean_recovery_hours': 192, 'n_events': 2},
    'contagion': {'mean_recovery_hours': 72, 'n_events': 1},
}

print(f"\n=== 各触发类型的均值回归速度 ===")
print(f"{'触发类型':<20} {'恢复小时':<12} {'θ(/年)':<12} {'半衰期':<12} {'半衰期解读':<20}")
print("-" * 80)

for etype, data in event_types.items():
    hours = data['mean_recovery_hours']
    theta_yearly = 365 * 24 / hours
    half_life_days = np.log(2) / theta_yearly * 365
    half_life_hours = half_life_days * 24
    
    if half_life_hours < 12:
        interpretation = f"{half_life_hours:.1f}h 极速回归"
    elif half_life_hours < 48:
        interpretation = f"{half_life_hours:.1f}h 较快回归"
    elif half_life_hours < 168:
        interpretation = f"{half_life_hours:.1f}h 中等回归"
    else:
        interpretation = f"{half_life_hours:.1f}h 缓慢回归"
    
    print(f"{etype:<20} {hours:<12.0f} {theta_yearly:<12.1f} {half_life_hours:<12.1f} {interpretation:<20}")

# ============================================================
# 3. OU 过程的预期首次回归时间
# ============================================================

def expected_first_return_time(X0, theta, mu, threshold=0.02):
    """
    计算 OU 过程首次回到阈值内的时间
    
    对于 OU 过程 dX = θ(μ-X)dt + σdW，
    从 X0 出发，首次到达 μ ± threshold 的期望时间：
    当 θ>0 且 threshold ≪ |X0-μ| 时，近似为指数分布
    
    近似公式: E[τ] ≈ (1/θ) * ln(|X0-μ|/threshold)
    """
    if abs(X0 - mu) <= threshold:
        return 0
    
    expected_time = (1 / theta) * np.log(abs(X0 - mu) / threshold)
    return expected_time

# 比较不同触发类型在 5% 折价时的预期回归时间
entry_depeg = 0.05  # 5% 折价入场
threshold = 0.02     # 回到 2% 以内算恢复
thetas = {
    'airdrop_dump': 365*24/111,   # θ ≈ 78.9
    'macro_shock': 365*24/12,     # θ ≈ 730
    'liquidity_crisis': 365*24/60, # θ ≈ 146
    'security_incident': 365*24/192, # θ ≈ 45.6
}

print(f"\n=== 预期回归时间 (5% 折价回到 2%) ===")
for name, theta in thetas.items():
    tau = expected_first_return_time(entry_depeg, theta, 0, threshold)
    print(f"{name:<20}: E[τ] = {tau*365*24:.1f} 小时 (θ={theta:.1f})")
```

**代码说明：**

| 行 | 功能 |
|----|------|
| `sm.OLS(X_{t+1}, [1, X_t])` | AR(1) 回归——从离散观测估计 $\phi = \hat{\beta}$，$\mu = \hat{\alpha}/(1-\hat{\beta})$ |
| `theta = -log(beta) / dt` | 从 AR(1) 系数 $\beta$ 反推连续时间 $\theta$——$\beta = e^{-\theta \Delta t}$ 的逆变换 |
| `sigma = σ_ε * sqrt(2θ/(1-β²))` | 从离散残差标准差到连续 $\sigma$——Euler 离散化的方差校正 |
| `t_stat = (β - 1) / se(β)` | 均值回归的 t 检验——$H_0: \beta \geq 1$，拒绝 $H_0$ 意味着存在均值回归 |
| `adfuller(X, maxlag=1)` | ADF 单位根检验——更严格的检验，要求更小的 p 值（MacKinnon 临界值） |

---

## 三、Carry Trade 的利差分解——从 FRM 视角

---

### 【数学定义】

**PT Carry Trade 完整利差公式：**

$$R_{net} = \underbrace{\left(\frac{1}{P_{PT}} - 1\right) \times \frac{365}{T_{days}}}_{\text{PT Implied APY } r_{implied}} - \underbrace{r_{borrow}}_{\text{资金成本}} - \underbrace{f_{annualized}}_{\text{对冲成本}}$$

**时机因素：恐慌期的 $r_{implied}$ 膨胀：**

恐慌期 PT 折价率 $d$ 与正常期 $d_0$ 的关系：

$$r_{implied}^{panic} = \frac{d}{1-d} \times \frac{365}{T_{days}}, \quad d \gg d_0$$

正常期 $d_0 < 0.5\%$（PT 折价 < 0.5%，APY ≈ 3-5%）；恐慌期 $d = 5-15\%$ → $r_{implied}^{panic}$ 可达 20-50%+。

**事件驱动套利 vs 持续 Carry Trade：**

两者的关键差异不在策略名称，而在**时间尺度**：

$$R_{net}^{carry} = r_{implied} - r_{borrow} \quad \text{(持续持仓，日均成本持续发生)}$$
$$R_{net}^{event} = \frac{d_{exit} - d_{entry}}{1 - d_{entry}} \quad \text{(事件驱动，持有期 ≈ 回归期)}$$

事件驱动套利的持有期由 OU 过程的 $\theta$ 决定（$T_{hold} \approx 1/\theta$），短持有期下借款成本 $r_{borrow} \times T_{hold}/365 \to 0$。

---

### 【为什么项目里用它】

前置可行性报告计算杠杆 PT 策略的年化净收益为 3-5%（PT APY）- 4.80%（借款）- 5.55%（资金费率）= -6.35%，结论是杠杆策略"不可行"。但这个计算犯了两个错误：

1. **用正常期 APY 代替恐慌期 APY**：恐慌期 PT 折价 5-15%，对应 APY 远高于 3-5%
2. **年化谬误**：事件持有期 71h，实际成本 = 4.80% × 71/(365×24) = 0.039%，不是 4.80%

OU 过程的 $\theta$ 量化了这个错误：当 $T_{hold} \ll 1/\theta \ll 1 \text{年}$，折价回归收益（事件驱动）占支配地位，持续 Carry Trade 的均值年化对比无意义。

---

## 四、资金费率序列的频谱分析与周期性

---

### 【数学定义】

**资金费率周期性：**

永续合约资金费率每 8 小时结算一次，一天 3 次。这个固定的结算周期在频率域中表现为：

**功率谱密度（Power Spectral Density）：**

对资金费率序列 $\{f_t\}$，其频谱 $S(\omega)$ 在 $\omega = 2\pi \times 3 \text{ rad/day}$（对应 8h）处有显著峰值：

$$S(\omega) = \left|\sum_{t=0}^{N-1} f_t e^{-i\omega t}\right|^2$$

**8h 周期性的来源：**

- 每个结算时刻，套利者会平/开仓以调整资金费率支付方向
- 这种集中在结算时刻的交易行为产生了 8h 周期的波动模式
- 在频谱中表现为基频 $\omega = 2\pi/8$ 及其谐波

**Regime-Switching：**

资金费率不是平稳序列。牛市时 $f_t > 0$（多头支付空头），熊市时 $f_t < 0$（空头支付多头）。用两状态 Markov 切换模型：

$$f_t \sim \mathcal{N}(\mu_{S_t}, \sigma_{S_t}^2), \quad S_t \in \{0, 1\}$$

转移概率矩阵：

$$P = \begin{bmatrix} p_{00} & p_{01} \\ p_{10} & p_{11} \end{bmatrix}$$

---

### 【代码实现 + 逐行解释】

```python
# ============================================================
# 资金费率频谱分析
# ============================================================

from scipy import signal

# 合成资金费率数据：8h 周期性 + 趋势
np.random.seed(42)
n_points = 365 * 3  # 3 年 8h 数据
time = np.arange(n_points)

# 趋势项：牛→熊→牛
trend = 0.005 * np.sin(2 * np.pi * time / (365 * 3)) + 0.001 * np.sin(2 * np.pi * time / 90)

# 8h 周期性: 结算周期导致的小波动
periodic_8h = 0.002 * np.sin(2 * np.pi * time / 1)  # 1 个 8h 周期

# 噪声
noise = np.random.normal(0, 0.003, n_points)

# 合成资金费率
funding_rates = trend + periodic_8h + noise

# Welch 周期图法估计功率谱密度
frequencies, psd = signal.welch(funding_rates, fs=3, nperseg=256)
# fs=3: 每天 3 个观测点（8h 间隔）
# nperseg=256: 每个段的长度（~85 天）
# 返回的频率单位: cycles/day

# 找出 1 天周期（3 次/天）附近的峰值
peak_idx = np.argmax(psd[(frequencies > 0.5) & (frequencies < 5)])
peak_freq = frequencies[(frequencies > 0.5) & (frequencies < 5)][peak_idx]

print(f"=== 资金费率频谱分析 ===")
print(f"PSD 峰值频率: {peak_freq:.3f} cycles/day")
print(f"对应周期: {1/peak_freq:.2f} 小时 ({1/peak_freq*24:.1f} 小时)")
print(f"理论结算周期: 8 小时")
print(f"结论: {'与 8h 结算周期一致' if abs(1/peak_freq - 8) < 1 else '无明显周期性'}")

# ============================================================
# 短持有期下资金费率的实际影响
# ============================================================

def funding_cost_short_hold(funding_rates, hold_periods):
    """
    计算短持有期下的实际资金费率成本
    
    Parameters:
    - funding_rates: 每期资金费率序列
    - hold_periods: 持有期（以结算周期为单位，如 71h ≈ 9 期）
    """
    # 持有期内的累积资金费率（做空时收到：-1 × funding_rate）
    cumulative_funding = -np.sum(funding_rates[:hold_periods])
    
    # 年化对比
    annualized_rate = np.mean(funding_rates) * 3 * 365
    
    return cumulative_funding, annualized_rate

funding_sample = np.array([0.000051, 0.000048, 0.000053, 0.000047, 
                           0.000052, 0.000049, 0.000050, 0.000051, 0.000048])

cumulative, annualized = funding_cost_short_hold(funding_sample, 9)
print(f"\n=== 短持有期成本 ===")
print(f"持有 71h (≈ 9 期) 资金费收入: {cumulative*100:.4f}%")
print(f"年化资金费率: {annualized*100:.2f}%")
print(f"71h 实际 vs 年化错觉: {cumulative*100:.4f}% vs {annualized*100*71/(365*24):.4f}%")
```

**代码说明：**

| 行 | 功能 |
|----|------|
| `signal.welch(fs=3, nperseg=256)` | Welch 周期图——将时间序列分解为频率成分，fs=3 对应每天 3 个 8h 观测点 |
| `peak_freq = 1 对应 8h 周期` | 功率谱密度峰值位置揭示资金费率的主要波动周期 |
| `cumulative_funding = -sum(rate)` | 做空时资金费为收入（负号），71h 累积约 0.045%，远小于年化 5.55% 给人的直觉 |

---

## 五、跨领域连接

### 连接 1：随机微积分——OU 过程与 Vasicek 利率模型

OU 过程 $dX_t = \theta(\mu - X_t)dt + \sigma dW_t$ 在金融中有另一个名字——**Vasicek 模型**，用于建模短期利率：

$$dr_t = \kappa(\bar{r} - r_t)dt + \sigma dW_t$$

完全相同的形式。Vasicek 模型下零息债券的价格 == Pendle PT 的定价逻辑：PT 价格 = $e^{-r_{implied} \times T}$，隐含 APY = $r$。LRT depeg 时的折价对应利率飙升，恢复过程对应 Vasicek 模型中利率从冲击中均值回归。

这个同构性意味着 PT 策略的数学基础与固定收益利率策略完全一致——你在用 Vasicek 模型做 Pendle PT 交易，只不过把"利率"换成了"LRT 折价"。

### 连接 2：FRM——Carry Trade 的信用利差分解

FRM 中信用利差分解为三个部分（模块 12 的 PT 分析中已详述）：

$$r_{implied} = r_f + s_{credit} + s_{liquidity}$$

PT 的 implied APY 不是"无风险收益"——它包含 LRT 协议信用风险（$s_{credit}$）和 Pendle AMM 流动性风险（$s_{liquidity}$）。OU 过程的 $\mu$（长期均值）如果显著不为 0，说明存在 persistent 的信用利差——即 LRT 协议存在系统性风险。

### 连接 3：时间序列——AR(1) 与 OU 的等价性

OU 过程的离散化 $X_{t+1} = \phi X_t + (1-\phi)\mu + \epsilon_t$ 就是 AR(1)。AR(1) 的平稳性条件 $|\phi| < 1$ 对应 OU 的 $\theta > 0$。这个等价性让你可以把时间序列分析的全部工具（ACF/PACF、ADF 检验、Ljung-Box）直接应用到 OU 参数估计——模块 8 中的 ACF/PACF 识别规则在这里直接复用。

**关键的对应关系：**

| 时间序列 (AR/MA) | 随机微积分 (SDE) |
|---|---|
| $\phi$ (AR 系数) | $e^{-\theta \Delta t}$ |
| $\mu$ (无条件均值) | $\mu$ (长期均值) |
| $\sigma_\epsilon^2$ (残差方差) | $\sigma^2 (1-e^{-2\theta\Delta t})/(2\theta)$ |
| $|\phi| < 1$ (平稳性) | $\theta > 0$ (均值回归) |
| 单位根 $\phi = 1$ | $\theta = 0$ (无回归，随机游走) |

### 连接 4：概率论与统计——首次通过时间分布

OU 过程从 $X_0$ 出发首次到达 $X = \mu$ 的时间 $\tau$ 的分布有显式解（当 $\sigma$ 不为 0）：

$$f_\tau(t) = \frac{|X_0 - \mu|}{\sigma\sqrt{2\pi t^3}} e^{-\frac{(X_0 - \mu)^2 e^{-2\theta t}}{2\sigma^2 t}} \cdot e^{-\theta t/2}$$

这个分布的均值 $\mathbb{E}[\tau] \approx \frac{1}{\theta}\ln\left(\frac{|X_0 - \mu|}{\varepsilon}\right)$（已知 $X_t$ 先到达 $\mu \pm \varepsilon$ 区域）。在策略中，$T_{hold}$ 就是 $\tau$ 的样本实现——你需要在 $T_{hold}$ 内完成从折价到恢复的交易。

### 连接 5：微积分——指数衰减与半衰期

$$X_t = X_0 e^{-\theta t}$$

微积分中，通解 $y' = -\theta y$（一阶线性齐次 ODE），其解 $y(t) = y_0 e^{-\theta t}$。半衰期 $t_{1/2} = \ln(2)/\theta$ 是放射性衰变的基本概念。

OU 过程的确定性部分 $dX_t = -\theta X_t dt$ 精确对应这个 ODE。随机项 $\sigma dW_t$ 只是在指数衰减路径上叠加了噪声。当 $\theta$ 足够大（如 macro_shock 的 730），确定性衰减主导，随机项相对可忽略——这就是为什么策略在 macro_shock 事件中盈利确定性最高。

---

## 六、进一步练习建议

### 一级（验证理解）

1. 从事件库中分别提取 airdrop_dump 和 liquidity_crisis 的偏离数据，手动计算各自的 $\theta$ 和半衰期。比较两者的差异并解释原因。
2. 用 OU 过程显式解 $X_t = X_0 e^{-\theta t} + \mu(1 - e^{-\theta t})$（忽略随机项）模拟一个 10% 折价的恢复路径：$\theta=146$（liquidity_crisis）、$\mu=0$，画出恢复曲线，标出半衰期位置。
3. 解释为什么事件驱动套利的持有期由 $\frac{1}{\theta}$ 决定，而不是固定的 7 天或 30 天。

### 二级（调参观察）

4. 对方差 $\sigma^2/(2\theta)$ 做敏感性分析：固定 $\sigma = 0.02$，$\theta$ 在 [10, 1000] 范围内变化，画出平稳分布的标准差曲线。当 $\theta$ 多大时正常波动范围 < 0.5%？
5. 用滚动窗口估计 $\theta_t$（30 天窗口，步长 1 天），画出 rswETH 的 $\theta$ 随时间变化的曲线。观察 depeg 事件前后的 $\theta$ 变化——事件前 $\theta$ 是否已经下降？提示：`pandas.rolling.apply` 调用 `estimate_ou_parameters`。

### 三级（跨领域迁移）

6. **Vasicek 债券定价：** 将 OU 参数（$\theta$, $\mu$, $\sigma$）输入 Vasicek 零息债券公式 $P(t,T) = A(t,T)e^{-B(t,T)r_t}$，计算 PT 在不同折价水平下的理论定价。比较 Pendle 市场定价与 Vasicek 理论定价的差异——差异 = 流动性溢价。提示：Vasicek 的 $B(t,T) = (1 - e^{-\theta(T-t)})/\theta$。
7. **OU 过程的最优停时（Optimal Stopping）：** 将"在折价时买入、在恢复时卖出"形式化为一个最优停时问题：最大化 $\mathbb{E}[e^{-r\tau}(X_\tau - c)]$，其中 $c$ 是交易成本，$\tau$ 是停时。用动态规划求解最优入场阈值 $X^*$。提示：这与实物期权（Real Options）的进入/退出问题是同一框架。
8. **Regime-Switching OU：** 允许 $\theta$ 和 $\mu$ 在两种状态之间切换（正常/恐慌），用 HMM 或 Bayesian change point 检测估计状态转移。设计一个"在当前状态下最优"的策略——恐慌时进场（$d > 5\%$），正常时出场。提示：`hmmlearn` 实现。
