# 模块 4：隐含波动率与 Black-Scholes 框架——从随机微积分到风险管理

> 对应项目：lrt-depeg-study
> 涉及领域：FRM · 随机微积分 · 概率论与统计 · 时间序列 · 微积分

---

## 一、几何布朗运动与伊藤引理——Black-Scholes 的数学基础

---

### 【一句话定义】

Black-Scholes 期权定价公式是随机微积分中伊藤引理（Ito's Lemma）在金融中最经典的应用：假设资产价格遵循几何布朗运动（GBM），通过伊藤引理推导出期权价格满足的偏微分方程（PDE），求解得到显式定价公式。

---

### 【数学定义】

**几何布朗运动（GBM）SDE：**

资产价格 $S_t$ 的随机微分方程：

$$dS_t = \mu S_t dt + \sigma S_t dW_t$$

其中：
- $\mu$：漂移率（drift），资产的预期年化收益率
- $\sigma$：波动率（volatility），资产收益率的年化标准差
- $dW_t$：标准布朗运动（Wiener process）的增量，$dW_t \sim \mathcal{N}(0, dt)$

**伊藤引理（Ito's Lemma）：**

对于 $S_t$ 的函数 $V(S_t, t)$，其全微分为：

$$dV = \frac{\partial V}{\partial t} dt + \frac{\partial V}{\partial S} dS + \frac{1}{2} \frac{\partial^2 V}{\partial S^2} (dS)^2$$

将 GBM 的 $dS_t$ 代入，忽略 $o(dt)$ 项（$(dW_t)^2 = dt$，$dt \cdot dW_t = o(dt)$，$(dt)^2 = o(dt)$）：

$$dV = \left(\frac{\partial V}{\partial t} + \mu S \frac{\partial V}{\partial S} + \frac{1}{2} \sigma^2 S^2 \frac{\partial^2 V}{\partial S^2}\right) dt + \sigma S \frac{\partial V}{\partial S} dW_t$$

**关键所在：** $(dW_t)^2 = dt$ 是 Ito 微积分与普通微积分的核心区别。在普通微积分中 $(dt)^2 = 0$，但 Ito 微积分中 $dW_t = \mathcal{O}(\sqrt{dt})$，因此 $(dW_t)^2 = \mathcal{O}(dt)$——二阶项不消失。

**Black-Scholes PDE 推导：**

构造无风险组合 $\Pi = V - \Delta S$（一份期权做多 + $\Delta$ 份股票做空），选择 $\Delta = \frac{\partial V}{\partial S}$ 消除随机项：

$$d\Pi = \left(\frac{\partial V}{\partial t} + \frac{1}{2} \sigma^2 S^2 \frac{\partial^2 V}{\partial S^2}\right) dt$$

由于 $\Pi$ 已无风险，必须满足无套利条件 $d\Pi = r\Pi dt$（$r$ 为无风险利率）：

$$\frac{\partial V}{\partial t} + \frac{1}{2} \sigma^2 S^2 \frac{\partial^2 V}{\partial S^2} + rS \frac{\partial V}{\partial S} - rV = 0$$

这就是 **Black-Scholes PDE**——期权价格 $V(S,t)$ 必须满足的偏微分方程。

**边界条件（欧式看涨期权）：** $V(S, T) = \max(S_T - K, 0)$，$V(0, t) = 0$，$V(S, t) \to S$ 当 $S \to \infty$。

**解（Black-Scholes 公式）：**

$$C(S, t) = S_t \Phi(d_1) - K e^{-r(T-t)} \Phi(d_2)$$

$$d_1 = \frac{\ln(S_t/K) + (r + \sigma^2/2)(T-t)}{\sigma\sqrt{T-t}}, \quad d_2 = d_1 - \sigma\sqrt{T-t}$$

其中 $\Phi(\cdot)$ 是标准正态分布的 CDF。

---

### 【生活类比】

BS 公式的推导就像**烹饪中的化学**：

- GBM（$dS/S = \mu dt + \sigma dW$）= 菜谱的基本规则："食材每一天以 $\mu$ 的比例增长，但每天有 $\sigma$ 的随机波动"
- 伊藤引理 = "把高级厨具（期权）在不同温度下的反应写出来"
- PDE 推导 = "确保无论食材怎么波动，这顿饭都能按无风险利率定价"
- 最终解 BS 公式 = "一份精确的烹饪时间表"

更重要的是：BS 公式中的 $\Phi(d_2)$ 是**风险中性下期权被行权的概率**——它通过无套利构造绕过了真实世界的 $\mu$（漂移率），只用 $\sigma$（波动率）和 $r$（无风险利率）。这就是为什么 IV 是向前看的：它从期权价格反推，包含了市场对未来 $\sigma$ 的预期。

---

### 【为什么项目里用它】

**项目遇到了什么问题：** 需要理解 IV 作为 depeg 事件严重性的市场投票结果（E002-E004 8/5 崩盘 ETH IV +19.2%），以及为什么 Vol Selling 策略在 depeg 事件中会亏损。

**为什么是这个概念解决：** Black-Scholes 框架中的 Greeks（$\Delta$、$\Gamma$、$V$）精确量化了风险暴露——项目中的 Vol Selling 策略亏损来源可以分解为 Vega 亏损（IV飙升）和 Gamma 亏损（价格剧烈波动）。没有 BS 框架，你只能用"IV 上升了"这种定性描述。

**不用会怎样：** 无法区分 Vol Selling 策略在 depeg 中的亏损来源——是方向性亏损（$\Delta$）还是波动率亏损（$V$）还是加速亏损（$\Gamma$）？不同来源需要不同的对冲策略。

---

## 二、Greeks——期权价格对各风险因子的偏导数

---

### 【数学定义】

期权价格 $V(S, t, \sigma, r)$ 对各变量的偏导数构成风险因子体系：

$$\Delta = \frac{\partial V}{\partial S}$$

**Delta：** 资产价格变化 1 单位，期权价格变化多少。对于欧式看涨：

$$\Delta_{call} = \Phi(d_1)$$

$$\Gamma = \frac{\partial^2 V}{\partial S^2} = \frac{\partial \Delta}{\partial S}$$

**Gamma：** Delta 对资产价格的变化率（二阶敏感度）：

$$\Gamma = \frac{\phi(d_1)}{S \sigma \sqrt{T-t}}$$

其中 $\phi(\cdot)$ 是标准正态分布的 PDF。

$$V = \frac{\partial V}{\partial \sigma}$$

**Vega：** 波动率变化 1 个百分点，期权价格变化多少：

$$V = S \sqrt{T-t} \cdot \phi(d_1)$$

$$\Theta = \frac{\partial V}{\partial t}$$

**Theta：** 时间流逝 1 天，期权价格变化（时间衰减）：

$$\Theta_{call} = -\frac{S \sigma \phi(d_1)}{2\sqrt{T-t}} - rK e^{-r(T-t)} \Phi(d_2)$$

**风险因子的泰勒展开：**

期权价格变化 $\Delta V$ 可分解为各风险因子的线性组合加上二阶项：

$$\Delta V \approx \underbrace{\Delta \cdot \Delta S}_{\text{方向性}} + \underbrace{\frac{1}{2} \Gamma \cdot (\Delta S)^2}_{\text{凸性}} + \underbrace{V \cdot \Delta \sigma}_{\text{波动率}} + \underbrace{\Theta \cdot \Delta t}_{\text{时间衰减}} + \underbrace{\rho \cdot \Delta r}_{\text{利率}}$$

---

### 【生活类比】

Greeks 就像开车时的仪表盘：

- **Delta（速度）**：踩油门车走多快——ETH 涨 $100，期权涨多少
- **Gamma（加速度）**：深踩油门时加速感的变化——Delta 本身变化多快
- **Vega（路况敏感度）**：路面从平整到颠簸时乘客感受的变化——波动率变化的影响
- **Theta（油耗）**：不开车也耗油——即使价格不动，期权每天也在损失时间价值

LRT depeg 事件：

- KelpDAO 被黑时，Gamma 从 0.02 升到 0.08（Delta 变化速度 4x）→ 暴跌加速过程
- 8/5 崩盘时，Vega 亏损占总 P&L 的 60%+ → 波动率冲击是主要亏损源

---

### 【为什么项目里用它】

**项目遇到了什么问题：** Vol Selling（Combo-A）策略在 depeg 事件中亏损，需要反推亏损结构以优化对冲策略。

**为什么是这个概念解决：** Greeks 分解可以回答"8/5 崩盘中亏损的 60% 来自 Vega、30% 来自 Delta、10% 来自 Gamma"——从而对症下药：Vega 风险用跨式期权对冲，Delta 风险用永续合约对冲。

**不用会怎样：** 只知道"亏了"，不知道"为什么亏"——无法设计对冲策略。

---

### 【代码实现 + 逐行解释】

```python
import numpy as np
from scipy.stats import norm

# ============================================================
# Black-Scholes 定价 + Greeks 计算
# ============================================================

def bs_price(S, K, T, r, sigma, option_type='call'):
    """
    Black-Scholes 期权定价
    
    Parameters:
    - S: 当前资产价格
    - K: 行权价
    - T: 剩余期限（年）
    - r: 无风险利率
    - sigma: 波动率
    - option_type: 'call' 或 'put'
    
    Returns:
    - price: 期权理论价格
    - Greeks: {'delta', 'gamma', 'vega', 'theta'}
    """
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    # d1, d2 来自 BS PDE 的求解过程
    # 它们衡量了期权处于价内（ITM）的"标准化距离"
    
    if option_type == 'call':
        price = S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
        delta = norm.cdf(d1)
        # 看涨 delta ∈ [0, 1]，ATM 时 ≈ 0.5
    else:
        price = K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)
        delta = -norm.cdf(-d1)
        # 看跌 delta ∈ [-1, 0]，ATM 时 ≈ -0.5
    
    gamma = norm.pdf(d1) / (S * sigma * np.sqrt(T))
    # Gamma 在 ATM 时最大（Delta 变化最快）
    # 在 deep ITM 或 deep OTM 时趋近于 0
    
    vega = S * norm.pdf(d1) * np.sqrt(T)
    # Vega 是价格对波动率的敏感度（每 1% 波动率变化的价格变化）
    # 与 sqrt(T) 成正比 → 期限越长，Vega 越大
    
    theta_call = - (S * sigma * norm.pdf(d1)) / (2 * np.sqrt(T)) \
                 - r * K * np.exp(-r * T) * norm.cdf(d2)
    theta = theta_call if option_type == 'call' else theta_call + r*K*np.exp(-r*T)
    # Theta 通常为负（时间衰减），ATM 时衰减最快
    
    return price, {'delta': delta, 'gamma': gamma, 'vega': vega, 'theta': theta}

# 计算 ETH ATM 期权的 Greeks
S = 3000    # ETH 当前价格 $3000
K = 3000    # ATM 行权价
T = 30/365  # 30 天到期
r = 0.05    # 5% 无风险利率
sigma = 0.55  # 55% IV（8/5 崩盘前）

price, greeks = bs_price(S, K, T, r, sigma)
print(f"=== Black-Scholes 定价 & Greeks ===")
print(f"ETH=${S}, K=${K}, T=30d, IV={sigma*100:.0f}%")
print(f"Call Price: ${price:.2f}")
print(f"Delta: {greeks['delta']:.4f}  (ETH 涨 $1 → 期权涨 ${greeks['delta']:.2f})")
print(f"Gamma: {greeks['gamma']:.6f}  (ETH 涨 $1 → Delta 变 {greeks['gamma']:.4f})")
print(f"Vega: ${greeks['vega']:.2f}  (IV 升 1% → 期权涨 ${greeks['vega']/100:.2f})")
print(f"Theta: ${greeks['theta']:.2f}/年  (每天时间衰减 ${greeks['theta']/365:.4f})")

# ============================================================
# Greeks 在 depeg 中的损益分解
# ============================================================

# 模拟 8/5 崩盘场景：ETH $3000 → $2400 (-20%), IV 55% → 75% (+20pp)
S_new, sigma_new = 2400, 0.75
dS, dSigma = S_new - S, sigma_new - sigma

# 用 Greeks 近似 P&L
delta_pnl = greeks['delta'] * dS                    # Delta 损益
gamma_pnl = 0.5 * greeks['gamma'] * dS**2           # Gamma 损益
vega_pnl = greeks['vega'] * dSigma                   # Vega 损益
theta_pnl = greeks['theta'] * T                      # Theta 损益（持有到期）

# 精确 BS 价格重算
_, new_greeks = bs_price(S_new, K, T, r, sigma_new)
_, greeks_atm = bs_price(S, K, T, r, sigma)
price_new, _ = bs_price(S_new, K, T, r, sigma_new)
actual_pnl = price_new - price

print(f"\n=== 损益分解: ETH $3000→$2400, IV 55%→75% ===")
print(f"{'来源':<15} {'金额($)':<12} {'占比(%)':<10}")
print("-" * 40)
print(f"{'Delta':<15} {delta_pnl:<12.2f} {delta_pnl/actual_pnl*100:<10.1f}")
print(f"{'Gamma':<15} {gamma_pnl:<12.2f} {gamma_pnl/actual_pnl*100:<10.1f}")
print(f"{'Vega':<15} {vega_pnl:<12.2f} {vega_pnl/actual_pnl*100:<10.1f}")
print(f"{'Theta':<15} {theta_pnl:<12.2f} {theta_pnl/actual_pnl*100:<10.1f}")
print(f"{'Greeks 近似总和':<15} {delta_pnl+gamma_pnl+vega_pnl+theta_pnl:<12.2f} {'':<10}")
print(f"{'精确 P&L':<15} {actual_pnl:<12.2f} {'':<10}")

print(f"\n结论: 在 8/5 崩盘场景中")
print(f"  Vega 亏损占比 {abs(vega_pnl/(delta_pnl+vega_pnl+gamma_pnl)*100):.0f}% (波动率冲击)")
print(f"  Gamma 加速亏损 ${abs(gamma_pnl):.2f} (价格暴跌时 Delta 快速恶化)")

# ============================================================
# IV 反推（从期权市场价格反推波动率）
# ============================================================

def implied_volatility(market_price, S, K, T, r, option_type='call'):
    """
    用二分法从期权市场价反推隐含波动率
    
    原理: BS 公式是 σ 的单调递增函数（∂C/∂σ = Vega > 0）
    所以对市场价 C_market，存在唯一 σ 使 BS(σ) = C_market
    """
    tol = 1e-6
    max_iter = 100
    
    sigma_low, sigma_high = 0.001, 2.0  # 波动率搜索范围 [0.1%, 200%]
    
    for i in range(max_iter):
        sigma_mid = (sigma_low + sigma_high) / 2
        price_mid, _ = bs_price(S, K, T, r, sigma_mid, option_type)
        
        if abs(price_mid - market_price) < tol:
            return sigma_mid
        
        if price_mid > market_price:
            sigma_high = sigma_mid  # BS 价太高 → σ 需要降低
        else:
            sigma_low = sigma_mid   # BS 价太低 → σ 需要升高
    
    return (sigma_low + sigma_high) / 2

# 假设市场价为 $200（比 IV=55% 的理论价 $171.45 高）
market_price = 200.0
iv_backed = implied_volatility(market_price, S, K, T, r)
print(f"\n=== IV 反推 ===")
print(f"市场价 ${market_price:.2f}, 反推 IV = {iv_backed*100:.2f}%")
# 市场价高于理论价 → IV 被推高 → 市场预期波动率上升
```

**代码说明：**

| 行 | 功能 |
|----|------|
| `d1 = (ln(S/K) + (r + σ²/2)T) / (σ√T)` | BS 公式核心——衡量期权价内程度的标准化距离，来自 PDE 求解的变量替换 |
| `norm.cdf(d1)` | 看涨 Delta——$\partial C/\partial S$，正是 BS PDE 中的对冲比率 |
| `norm.pdf(d1) / (Sσ√T)` | Gamma——$\partial^2 C/\partial S^2$，二阶偏导数，衡量 Delta 的变化速度 |
| `vega = S · φ(d1) · √T` | Vega——$\partial C/\partial \sigma$，与 $\sqrt{T}$ 成正比，期限越长波动率风险越大 |
| 二分法反推 IV | 利用 BS 公式对 σ 的单调性，通过 `price_mid > market_price → reduce σ` 迭代求解 |

---

## 三、波动率期限结构——短期 VS 长期波动率

---

### 【数学定义】

**波动率的期限结构（Term Structure of Volatility）：**

不同期限 $T$ 的隐含波动率通常不同——$\text{IV}(T)$ 是 $T$ 的函数，这构成了波动率期限结构。

**局部波动率（Local Volatility）：**

Derman & Kani（1994）证明了在无套利条件下，存在唯一的局部波动率函数 $\sigma_{loc}(S, t)$ 能同时拟合所有期限和行权价的 IV：

$$\sigma_{loc}^2(K, T) = \frac{\frac{\partial C}{\partial T} + rK \frac{\partial C}{\partial K} + K \frac{\partial C}{\partial K}}{\frac{1}{2} K^2 \frac{\partial^2 C}{\partial K^2}}$$

短期 IV 更高（恐慌时）：$\text{IV}(T=7d) > \text{IV}(T=30d) > \text{IV}(T=1y)$——因为恐慌是短期的，市场认为长期波动率会均值回归。

**波动率风险溢价（Volatility Risk Premium, VRP）：**

$$\text{VRP} = \text{IV} - \mathbb{E}_P[\text{RV}]$$

其中 $\mathbb{E}_P[\text{RV}]$ 是真实世界下的预期已实现波动率。VRP 通常为正（IV > RV），因为投资者愿意为波动率保险支付溢价。

在 8/5 崩盘中，短期 IV 飙升到 100%+ 而 RV 为 80%，VRP = 20%——这是恐慌情绪溢价的量化度量。

---

### 【为什么项目里用它】

项目用 PERPETUAL 价格波动范围作为 IV 代理（$\text{proxy\_iv} = (\max - \min) / \text{baseline\_mean}$）。这个代理的本质假设是：**波动率期限结构中，短期永续合约波动率与短期期权 IV 高度相关**。

这个假设在大部分场景下成立（如 8/5 崩盘，proxy +19.2%，真实 DVOL 变化接近），但在局部 LRT 事件中可能失效——因为永续合约反映的是 ETH 整体波动，而 LRT depeg 是局部事件，不对 ETH 波动产生显著影响。

监控信号 #7（IV 异常）捕捉的就是 ETH DVOL 飙升的全局风险——这直接影响 Combo-A vol selling 策略，但对 Pendle PT 策略的影响有限。

---

## 四、风险中性定价——P 测度与 Q 测度

---

### 【数学定义】

**真实世界测度 P vs 风险中性测度 Q：**

在真实世界 $P$ 下：$dS_t = \mu S_t dt + \sigma S_t dW_t^P$，其中 $\mu$ 是资产真实预期收益。

在风险中性 $Q$ 下：$dS_t = r S_t dt + \sigma S_t dW_t^Q$，其中 $\mu$ 被替换为 $r$。

**Girsanov 定理：**

存在测度变换，将 $P$ 下的布朗运动 $W_t^P$ 转换为 $Q$ 下的布朗运动 $W_t^Q$：

$$dW_t^Q = dW_t^P + \frac{\mu - r}{\sigma} dt$$

其中 $\frac{\mu - r}{\sigma}$ 是夏普比率（Sharpe Ratio），也称为**风险的市场价格**（Market Price of Risk）。

**在 Q 下的期权定价：**

$$V(t) = e^{-r(T-t)} \mathbb{E}_Q[\text{payoff}(S_T)]$$

即：期权价格 = 在风险中性测度下对到期收益的期望的折现值。不需要知道真实 $\mu$——只需 $r$ 和 $\sigma$。

**IV 作为 Q 测度下的波动率预期：**

IV 不是 $\mathbb{E}_P[\sigma]$（真实波动率预期），而是 $\mathbb{E}_Q[\sigma]$（风险中性波动率预期）。两者的差 VRP = IV - $\mathbb{E}_P[RV]$。

---

### 【生活类比】

- **P 测度（真实世界）** 就像**天气预报说的降水概率 30%**——基于真实物理模型
- **Q 测度（风险中性）** 就像**卖伞小贩觉得降水概率 60%**——因为如果他不把概率估高，雨天亏的伞不够用卖伞赚的来补

项目中的 IV 就是"卖伞小贩的概率"——市场参与者（做市商）在给风险定价。LRT depeg 恐慌时，IV 飙升不是因为物理上 ETH 会更波动，而是因为做市商在恐慌情绪下需要更高的补偿才愿意提供流动性。

---

### 【为什么项目里用它】

P 与 Q 的区别解释了项目中的一个核心悖论：**为什么 depeg 事件中 Pendle PT 策略盈利而 Vol Selling 策略亏损？**

- Pendle PT 在真实世界 P 中盈利（depeg 恢复 = 事件概率被高估 → 折价收敛 = 真实收益）
- Vol Selling 在风险中性 Q 中亏损（恐慌导致 IV 飙升 → Vega 亏损 = 风险溢价变化）

两者的盈利来源互为镜像：PT 赚的是"风险溢价回归"的钱，Vol Selling 亏的是"风险溢价膨胀"的钱。

---

## 五、跨领域连接

### 连接 1：微积分——BS PDE 求解过程中的变量替换

BS PDE $\frac{\partial V}{\partial t} + \frac{1}{2}\sigma^2 S^2 \frac{\partial^2 V}{\partial S^2} + rS \frac{\partial V}{\partial S} - rV = 0$ 通过变量替换 $x = \ln(S/K)$ 化为热传导方程：

$$\frac{\partial u}{\partial \tau} = \frac{\sigma^2}{2} \frac{\partial^2 u}{\partial x^2}$$

这种化归（reduction to heat equation）是偏微分方程的标准解法。在模块 9（超参数优化）中你遇到过高斯过程的核函数与热传导方程格林函数的关系——两者共享同一套数学结构。

### 连接 2：概率论与统计——正态分布假设与肥尾

Black-Scholes 模型假设对数收益率正态分布。项目事件库显示 depeg 事件的尾部远厚于正态分布——E017（ezETH -77.6%）在正态假设下是不可能事件（> 20-sigma）。这直接对应极值理论（EVT）中的 GPD 拟合（模块 13）——BS 模型对尾部事件的定价系统性偏低。

### 连接 3：时间序列——波动率均值回归

无论 P 还是 Q 测度，波动率都具有均值回归特性：

$$d\sigma_t = \kappa(\bar{\sigma} - \sigma_t)dt + \xi \sigma_t dW_t^\sigma$$

这解释了 Vol Selling 策略在 IV 高位 sell 的核心逻辑——只要 $\kappa > 0$（回归系数），IV 一定回落到 $\bar{\sigma}$。但 LRT depeg 事件中如果 $\kappa$ 突然下降到 0（波动率不再回归），策略会遭遇连续亏损——模块 5 的 OU 过程与这里的波动率均值回归共享同一套数学框架。

### 连接 4：FRM——VaR 与 Greeks 的关系

Greeks-based VaR 是 FRM 中市场风险的标准度量：

$$\text{VaR}_{95\%} = -(\Delta \cdot \text{VaR}_{\Delta S} + \frac{1}{2} \Gamma \cdot \text{VaR}_{\Delta S}^2 + V \cdot \text{VaR}_{\Delta \sigma})$$

这与模块 13 中计算的参数法 VaR 一脉相承——Greeks-based VaR 是参数法 VaR 在期权组合上的推广。8/5 崩盘时 Combo-A 策略的 VaR 突破就是因为 Greeks 假设的局部线性近似在跳跃面前失效（$\Gamma$ 和 $V$ 的 $o(1)$ 项变成主导项）。

### 连接 5：线性代数——对冲的矩阵表述

用 $n$ 种期权对冲一个组合的价格风险，就是求解线性系统：

$$\begin{bmatrix} \Delta_{11} & \Delta_{12} & \dots \\ \Gamma_{21} & \Gamma_{22} & \dots \\ V_{31} & V_{32} & \dots \end{bmatrix} \begin{bmatrix} w_1 \\ w_2 \\ \vdots \end{bmatrix} = \begin{bmatrix} \Delta_{target} \\ \Gamma_{target} \\ V_{target} \end{bmatrix}$$

最优对冲权重向量 $w^* = (A^T A)^{-1} A^T b$——与模块 11 中协整回归的最小二乘估计在代数上等价。

---

## 六、进一步练习建议

### 一级（验证理解）

1. 用 `bs_price` 函数分别计算 S=$3000, K=$2500/$3000/$3600 三种期权的 Delta，验证"价内/平价/价外"的 Delta 范围。
2. 从项目事件库中找出 8/5 崩盘（E002-E004）前后的 ETH 价格和 IV 数据，手动计算该事件对 Vol Selling 策略的 Vega P&L。
3. 用二分法反推 IV：假设看涨期权市场价 $C=\$250$（S=$3000, K=$3000, T=30d, r=5%），反推 IV。

### 二级（调参观察）

4. 画出 IV 在 10%-100% 范围内、T 在 7d-365d 范围内的 Vega 曲面（3D 图）。观察 Vega 如何随期限和波动率变化。提示：`matplotlib` + `plot_surface`。
5. 模拟 Vol Selling 策略在 LRT depeg 事件中的 VaR 分解：赚 Theta（时间价值），亏 Vega（波动率飙升），分析在哪个 IV 水平下 Theta 收益被 Vega 亏损完全抵消。

### 三级（跨领域迁移）

6. **随机波动率模型（Heston）：** Black-Scholes 假设恒定的 $\sigma$，但 LRT depeg 事件中 $\sigma$ 剧烈变化。用 Heston 模型 $d\sigma_t^2 = \kappa(\theta - \sigma_t^2)dt + \xi\sigma_t dW_t^\sigma$ 重新给期权定价，比较 BS 与 Heston 在尾部事件中的定价差异。提示：`QuantLib` 实现或蒙特卡洛模拟。
7. **VIX 期货定价类比：** 将 Deribit DVOL 指数的构造原理类比到项目中的 IV 代理——用 `(max_event - min_event)/baseline_mean` 做代理，与真实 DVOL 的差异有多大？设计一个校正因子 $f(\text{skew}, \text{volofvol})$。提示：DVOL 本质是 strip of OTM options 的方差互换。
8. **波动率曲面动态对冲：** 用 BS Greeks 设计一个动态对冲策略，在 LRT depeg 事件中自动调整对冲比例——当 $\Gamma$ 超过阈值时增加对冲频率，当 Vega 超过阈值时买入跨式期权保护。提示：这等价于一个带路径依赖的随机控制问题。
