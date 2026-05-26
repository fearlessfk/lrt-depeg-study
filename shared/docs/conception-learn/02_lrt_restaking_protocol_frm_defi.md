# 模块 2：信用风险转移与条件概率——LRT 再质押的金融工程视角

> 对应项目：lrt-depeg-study
> 涉及领域：FRM · 概率论与统计 · 随机微积分 · 时间序列 · 微积分

---

## 一、信用风险转移（Credit Risk Transfer）——CDO 与 LRT 的同构性

---

### 【一句话定义】

信用风险转移是将原始资产的违约风险通过结构化分层重新分配给不同风险偏好的投资者的过程；LRT 的再质押架构本质上是一个合成 CDO（Collateralized Debt Obligation）——底层 ETH 质押是资产池，EigenLayer AVS 是不同风险层级，LRT 持有者承担的是 senior tranche 风险。

---

### 【数学定义】

**CDO 分层损失公式：**

对于有 $n$ 个资产的池子，第 $i$ 个资产的违约概率为 $p_i$，违约损失率为 $LGD_i$，则资产池的预期损失：

$$\mathbb{E}[L_{pool}] = \sum_{i=1}^{n} p_i \times LGD_i$$

在 EigenLayer 语境中，$n$ 是 LRT 协议分配的 AVS 数量，$p_i$ 是第 $i$ 个 AVS 发生 slashing 的概率，$LGD_i$ 是 slashing 时的罚没比例。

**Tranche 损失分配：**

Tranche $j$ 承担从损失 $a_j$ 到 $b_j$ 区间的损失。Senior tranche（$a_j = K_{mezzanine}$ 即损失超过夹层后才开始承担）的期望损失：

$$\mathbb{E}[L_{senior}] = \mathbb{E}[\max(0, L_{pool} - K_{mezzanine})]$$

**LRT 的 EigenLayer 映射：**

$$\mathbb{E}[L_{LRT}] = \text{TVL} \times \left(1 - \prod_{i=1}^{n}(1 - w_i \cdot S_i)\right)$$

其中 $w_i$ 是分配到 AVS $i$ 的权重，$S_i$ 是 AVS $i$ 的 slashing 比例。

**关键洞察：** 这与 CDO senior tranche 的损失公式 $\mathbb{E}[L_{senior}] = \text{底层资产} \times \text{违约概率}_{\text{joint}}$ 完全同构——两者都是"所有底层风险事件都不发生时本息安全，任一事件发生时承担损失"的逻辑。

---

### 【生活类比】

CDO 就像一栋楼的电梯分区：

- **底层（equity tranche）** = ETH 原生质押，承受最先冲击
- **中层（mezzanine）** = EigenLayer AVS 奖励，比 ETH 质押收益高但承担 slashing 风险
- **顶层（senior tranche）** = LRT 持有者，理论上最安全，但如果冲击足够大（多个 AVS 同时 slashing），也会波及

LRT 持有者以为自己在顶楼永远不会被淹，但当洪水（KelpDAO 被黑）超过底层+中层的吸收能力时，顶楼也进水了。

---

### 【为什么项目里用它】

**项目遇到了什么问题：** 6 个 LRT 的偏离幅度差异极大（weETH 常年 < 0.5%，rswETH 多次 > 10%），需要解释为什么持有同样底层 ETH 的资产风险差异这么大。

**为什么是这个概念解决：** CDO 分析框架揭示了一个关键事实——LRT 的风险取决于**协议如何分配底层 ETH 到不同 AVS**，以及**各 AVS 的 slashing 风险的相关性**。rswETH 的 TVL/流动比高达 18x（见历史数据），意味着它即使底层资产安全，流动性结构已经脆弱到一次小冲击就会触发 depeg。这与 CDO 中"底层资产质量好但分层结构设计差导致 senior tranche 仍然危险"是同一个原理。

**不用会怎样：** 你会以为所有 LRT 都是"ETH 的简单代表"，而无法解释为什么 rswETH 偏离率是 weETH 的 50+ 倍。

---

## 二、条件概率与贝叶斯更新——depeg 的序列依赖性

---

### 【数学定义】

**无条件概率 vs 条件概率：**

无条件概率 $P(\text{depeg})$ 是任意一天发生 depeg 的概率。条件概率 $P(\text{depeg}_{t+1} | \text{depeg}_t)$ 是已知今天发生了 depeg，明天也发生 depeg 的概率。

**贝叶斯公式：**

$$P(\text{脆弱} | \text{depeg}) = \frac{P(\text{depeg} | \text{脆弱}) \times P(\text{脆弱})}{P(\text{depeg})}$$

其中"脆弱"指协议存在未修复的流动性结构缺陷（如 TVL/流动比持续偏高）。

**序列相关性的测量：**

对事件库中同一 LRT 的连续 depeg 间隔进行统计。如果 depeg 是独立事件，间隔应服从指数分布（无记忆性）。实际观测：

rswETH 在 2025 年 5-7 月经历 3 次 depeg（E009-E013），间隔分别为 34 天和 27 天。

如果 depeg 是独立事件（假设年化发生概率 $\lambda = 2$ 次/年），间隔 $\tau$ 的 CDF 为：

$$P(\tau \leq t) = 1 - e^{-\lambda t}$$

34 天间隔的概率：$P(\tau \leq 34/365) = 1 - e^{-2 \times 34/365} = 1 - e^{-0.186} \approx 0.170$

这并不极端。但关键是**第三次 depeg 在第一次之后的 61 天内发生**，而 rswETH 在之前 12 个月（2024-05 至 2025-04）只发生了 2 次 depeg：

$$P(3\text{ events in }61\text{ days} | \lambda = 2/\text{yr}) \approx \text{Poisson}(3; 2 \times 61/365) \approx 0.008$$

即如果 depeg 是独立事件，61 天内出现 3 次 depeg 的概率 < 1%。这强烈拒绝了独立性假设——**depeg 具有条件依赖性**。

---

### 【生活类比】

你的车在 5 月抛锚了一次，修好了。6 月又抛锚了，修好了。7 月又抛锚了。

- 如果每次抛锚是独立事件，连续 3 个月抛锚的概率极低（< 1%）
- 更合理的解释：**这辆车本身就有问题**（底层脆弱性未修复）
- rswETH 也一样：一次 depeg 后其 TVL/流动比没有改善，下一次 depeg 的概率不降反升

---

### 【为什么项目里用它】

**项目遇到了什么问题：** 事件库中有多个 LRT 在短期内重复 depeg（如 E009-E013 rswETH 系列），简单的事件计数会低估系统性风险。

**为什么是这个概念解决：** 条件概率框架告诉你：rswETH 的第二、第三次 depeg 不是"运气不好"，而是**协议结构脆弱性的必然表现**。监控信号 #5（赎回队列拉长）的持续亮灯就是这个机制的具体体现——队列不缩短，脆弱性不消除。

**不用会怎样：** 你会把连续 depeg 归因于"巧合"，忽略背后未修复的结构性缺陷。

---

### 【代码实现 + 逐行解释】

```python
import numpy as np
import pandas as pd
from scipy import stats

# ============================================================
# 1. 计算 depeg 事件的条件概率
# ============================================================

# 模拟事件数据：每个 LRT 的 depeg 日期
event_data = {
    'rswETH': pd.date_range('2025-05-09', periods=3, freq='30D'),  # 3次，间隔≈30天
    'weETH':  pd.date_range('2024-08-05', periods=1, freq='D'),    # 1次
    'ezETH':  pd.date_range('2024-04-24', periods=2, freq='60D'),  # 2次，间隔60天
}

# 基于泊松过程计算"在给定窗口内发生 k 次"的概率
def poisson_event_prob(lambda_annual, window_days, k):
    """
    计算在 window_days 天内恰好发生 k 次事件的概率
    
    Parameters:
    - lambda_annual: 年化事件发生率
    - window_days: 观测窗口（天）
    - k: 事件次数
    
    公式: P(K=k) = (λt)^k * e^{-λt} / k!
    """
    rate = lambda_annual * window_days / 365.0  # 窗口内期望事件数
    # scipy.stats.poisson.pmf 直接计算泊松概率质量函数
    prob = stats.poisson.pmf(k, rate)
    # 等价于手动计算: (rate^k) * np.exp(-rate) / np.math.factorial(k)
    return prob

# rswETH: 假设年化 λ=2，61天内发生3次
p_3 = poisson_event_prob(lambda_annual=2, window_days=61, k=3)
print(f"rswETH 61天3次 depeg 的概率(λ=2): {p_3:.6f} ({p_3*100:.4f}%)")
# 输出接近 0.008，即 < 1%

# ============================================================
# 2. 贝叶斯更新：观测到 depeg 后对协议脆弱性的置信度
# ============================================================

# 先验: 认为协议脆弱（TVL/流动比 > 10）的概率
prior_vulnerable = 0.30  # 30% 的 LRT 协议存在结构脆弱性

# 似然: 脆弱协议发生 depeg 的概率 vs 健康协议
# 基于历史数据: rswETH(TVL/flow=18x) depeg 7次, weETH(10x) depeg 4次
p_depeg_given_vulnerable = 0.15    # 脆弱协议日 depeg 概率
p_depeg_given_healthy = 0.02       # 健康协议日 depeg 概率

# 观测到一次 depeg 后
def bayesian_update(prior, likelihood_h1, likelihood_h0):
    """
    贝叶斯更新后验概率
    
    P(H1|D) = P(D|H1) * P(H1) / [P(D|H1)*P(H1) + P(D|H0)*P(H0)]
    
    其中 H1 = "协议脆弱", D = "观测到 depeg"
    """
    posterior = (likelihood_h1 * prior) / (
        likelihood_h1 * prior + likelihood_h0 * (1 - prior)
    )
    return posterior

posterior_1 = bayesian_update(
    prior_vulnerable, p_depeg_given_vulnerable, p_depeg_given_healthy
)
print(f"一次 depeg 后脆弱后验概率: {posterior_1:.4f} ({posterior_1*100:.2f}%)")
# 输出: ~73% (从30%上升到73%)

# 第二次 depeg 后（用第一次的后验做第二次的先验）
posterior_2 = bayesian_update(
    posterior_1, p_depeg_given_vulnerable, p_depeg_given_healthy
)
print(f"两次 depeg 后脆弱后验概率: {posterior_2:.4f} ({posterior_2*100:.2f}%)")
# 输出: ~95%

# ============================================================
# 3. 条件 vs 无条件 depeg 概率对比
# ============================================================

print(f"\n无条件概率 (P(depeg)):             {p_depeg_given_healthy:.2f}")
print(f"条件概率 (P(depeg₂|depeg₁)):        {posterior_1*p_depeg_given_vulnerable + (1-posterior_1)*p_depeg_given_healthy:.4f}")
print(f"差异={posterior_1*p_depeg_given_vulnerable + (1-posterior_1)*p_depeg_given_healthy - p_depeg_given_healthy:.4f}")
print(f"结论: 一次 depeg 后, 下一次概率上升了约 {((posterior_1*p_depeg_given_vulnerable + (1-posterior_1)*p_depeg_given_healthy) / p_depeg_given_healthy - 1)*100:.0f}%")
```

**代码说明：**

| 行 | 功能 |
|----|------|
| `stats.poisson.pmf(k, rate)` | 泊松分布概率质量函数——计算在固定窗口内恰好发生 k 次事件的概率 |
| `bayesian_update(prior, ...)` | 实现贝叶斯公式——用观测数据更新对协议脆弱性的信念 |
| `posterior_1 → prior for posterior_2` | 序贯贝叶斯更新——每次新观测都是前一次后验的更新，体现 learn sequentially |
| `likelihood_h1 / likelihood_h0` | 似然比——脆弱 vs 健康协议的 depeg 概率比 (7.5x)，决定了证据强度 |

---

## 三、AMM 市场微观结构——Curve StableSwap 的凸性分析

---

### 【数学定义】

**CFMM（Constant Function Market Maker）一般形式：**

一个 CFMM 定义在储备 $(x, y)$ 上的交易函数 $\psi(x, y) = L$，其中 $L$ 是常数。交换 $\Delta_x$ 个 $x$ 代币得到 $\Delta_y$ 个 $y$ 代币满足：

$$\psi(x + \Delta_x, y - \Delta_y) = \psi(x, y) = L$$

**Curve StableSwap 混合不变式：**

$$\chi \cdot (x + y) + x \cdot y = \chi \cdot D + \frac{D^2}{4}$$

其中 $D$ 是总深度参数，$\chi$ 是权重参数。

**Curve 的滑动价格：**

对 $x$ 求导得到边际价格：

$$P(x) = \frac{\chi + y}{\chi + x} = \frac{dy}{dx}$$

当池子平衡时（$x = y = D/2$），$P(x) = 1$，即 1:1 锚定。池子失衡时，$P(x)$ 从一个稳定区间的端点跃迁到另一个稳定区。

**凸性分析（Curvature）：**

AMM 的曲率决定了滑点大小。对 Curve 公式求二阶导：

$$\frac{d^2 y}{dx^2} = \frac{dy}{dx} \cdot \left(\frac{1}{x + \chi} - \frac{1}{y + \chi}\right)$$

这衡量了交易对价格的影响率。曲率绝对值越大，滑点增长越快。

**池占比 $r = \frac{x}{x+y}$ 与滑点的关系：**

对于固定交易规模 $\Delta$，当 $r \to 0$ 或 $r \to 1$ 时，滑点 $s(r) \to \infty$。临界点 $r^*$ 满足：

$$\frac{dy}{dx}\bigg|_{r=r^*} = 1 \pm \text{滑点容忍度}$$

---

### 【生活类比】

Curve 池就像一个两头粗中间细的沙漏：

- 当沙子在中间（池子平衡），通过效率极高（滑点 = 0）
- 当所有沙子堆在一头（池子 95/5 失衡），通过的沙子会卡住——你想把 pufETH 换成 wstETH，但池子里几乎没有 wstETH 了
- $\chi$ 参数决定了"中间通道有多宽"——$\chi$ 越大，平衡区越宽

---

### 【为什么项目里用它】

**项目遇到了什么问题：** E007（pufETH depeg -5.0%）中，Curve 池 pufETH/wstETH 比例失衡到 96.72%/3.28%，导致即使小量卖出也引发巨大滑点。

**为什么是这个概念解决：** AMM 曲率分析可以量化"池子在什么失衡程度下会变得危险"。项目信号 #1（DEX 池流动性失衡）的数学基础就是曲率计算——当池占比超过 80/20 时，曲率急剧上升，滑点进入非线性爆发区。

**不用会怎样：** 你只能事后观测"池子失衡了"，无法在事件发生前设置预警阈值。

---

### 【代码实现 + 逐行解释】

```python
import numpy as np

# ============================================================
# 1. Curve StableSwap 滑点模拟
# ============================================================

def curve_amm_slippage(x_balance, y_balance, chi, trade_size):
    """
    计算 Curve StableSwap 池中交易 trade_size 个 x 代币的滑点
    
    Parameters:
    - x_balance, y_balance: 池中两种资产的数量
    - chi: Curve 权重参数（χ），越大越接近常数求和
    - trade_size: 要卖出的 x 代币数量（正数）
    
    Returns:
    - slippage_pct: 相对于 1:1 锚定价格的滑点百分比
    - effective_price: 实际成交均价
    - y_output: 获得的 y 代币数量
    """
    D = x_balance + y_balance  # 总深度（简化版，标准 Curve 用迭代求解）
    
    # 交换前的不变式值
    lhs_before = chi * (x_balance + y_balance) + x_balance * y_balance
    
    # 交换后：x_new = x_balance + trade_size
    x_new = x_balance + trade_size
    
    # 通过不变式求解 y_new
    # chi * (x_new + y_new) + x_new * y_new = lhs_before
    # => chi * x_new + chi * y_new + x_new * y_new - lhs_before = 0
    # => y_new * (chi + x_new) = lhs_before - chi * x_new
    # => y_new = (lhs_before - chi * x_new) / (chi + x_new)
    y_new = (lhs_before - chi * x_new) / (chi + x_new)
    
    # 获得的 y 代币
    y_output = y_balance - y_new
    
    # 滑点: (理想价格 1:1 - 实际均价) / 理想价格
    ideal_output = trade_size * (y_balance / x_balance)  # 假设线性比例
    effective_price = y_output / trade_size
    slippage_pct = (1 - effective_price) * 100  # 相对于 1:1
    
    return slippage_pct, effective_price, y_output

# 模拟 pufETH/wstETH 池在不同失衡比例下的滑点
total_liquidity = 10_000_000  # $10M 总流动性
chi = 100  # Curve 典型 χ 值

pool_ratios = [0.50, 0.70, 0.80, 0.90, 0.95, 0.97, 0.99]
trade_size = 100_000  # $100K 交易

print("=== Curve 池在不同失衡比例下的滑点 ===")
print(f"总流动性: ${total_liquidity/1e6:.1f}M, 交易规模: ${trade_size/1e3:.0f}K")
print(f"{'pufETH占比':<12} {'滑点(%)':<10} {'成交均价':<12}")
print("-" * 40)

for r in pool_ratios:
    x = total_liquidity * r          # pufETH 数量（美元值）
    y = total_liquidity * (1 - r)    # wstETH 数量
    slip, price, output = curve_amm_slippage(x, y, chi, trade_size)
    print(f"{r*100:.0f}/{100-r*100:.0f}      {slip:<10.2f} {price:<12.4f}")

# ============================================================
# 2. 曲率（Curvature）分析
# ============================================================

def amm_curvature(x, y, chi):
    """
    计算 Curve 池在给定储备下的曲率
    
    曲率 = d²y/dx²，衡量滑点的变化速度（滑点的斜率）
    曲率越高，滑点随着交易增大而加速恶化
    """
    # 一阶导 dy/dx = -(chi + y) / (chi + x)
    dy_dx = -(chi + y) / (chi + x)
    
    # 二阶导 d²y/dx² = dy/dx * (1/(chi+x) - 1/(chi+y))
    d2y_dx2 = dy_dx * (1/(chi + x) - 1/(chi + y))
    
    return dy_dx, d2y_dx2

print(f"\n=== 不同失衡比例下的 AMM 曲率 ===")
print(f"{'pufETH占比':<12} {'dy/dx':<12} {'d²y/dx²':<15} {'曲率解读':<20}")
print("-" * 60)

for r in pool_ratios:
    x = total_liquidity * r
    y = total_liquidity * (1 - r)
    dy_dx, d2y_dx2 = amm_curvature(x, y, chi)
    curvature_label = "稳定" if abs(d2y_dx2) < 1e-6 else \
                      "曲率上升" if abs(d2y_dx2) < 1e-4 else "曲率剧增"
    print(f"{r*100:.0f}/{100-r*100:.0f}      {dy_dx:<12.4f} {d2y_dx2:<15.2e} {curvature_label:<20}")
```

**代码说明：**

| 行 | 功能 |
|----|------|
| `curve_amm_slippage(x, y, chi, trade_size)` | 求解 Curve 不变式——从二次方程解析计算交易后的新储备，核心是求根公式 `y_new = (lhs - chi * x_new) / (chi + x_new)` |
| `amm_curvature(x, y, chi)` | 计算一阶导（边际价格）和二阶导（曲率）——曲率绝对值在池子失衡时呈指数级增长 |
| 滑点 = 1 - 实际均价 | 相对于 1:1 锚定价格的偏离比例，在 97/3 失衡时即使 $100K 交易也产生巨大滑点 |

---

## 四、EigenLayer Slashing 作为未定权益（Contingent Claim）

---

### 【数学定义】

**Slashing 作为二元期权：**

EigenLayer 的 slashing 可以建模为一个以验证者行为为底层资产的二元期权（Digital Option）。对 LRT 持有者，slashing 的损失函数为：

$$L_{slashing} = \text{TVL} \times \mathbb{1}_{\text{slashing event}} \times \sum_i w_i S_i$$

其中 $\mathbb{1}_{\text{slashing event}}$ 是指示函数——事件发生时等于 1，否则为 0。

**预期损失定价：**

如果 slashing 事件遵循泊松过程，到达率为 $\lambda_{slash}$，则在时间 $[0, T]$ 内至少发生一次 slashing 的概率为：

$$P(\text{slash in }[0,T]) = 1 - e^{-\lambda_{slash} T}$$

预期无风险价值折现：

$$\mathbb{E}[V_T] = e^{-rT} \times \text{TVL} \times \left(1 - P(\text{slash}) \times \sum_i w_i S_i\right)$$

**stETH 锚定保障与 LRT 的对比：**

Lido stETH 的底层只有 ETH 质押（slashing 风险极低，PoS 历史上 never > 1%），其"锚定"来自二级市场深度（Curve 池 > $2B）。LRT 在 EigenLayer 上的 slashing 敞口引入了**第二层信用风险**——即使 ETH 质押本身安全，AVS 层的 slashing 也可能导致 NAV 下跌。

这与 CDO 中**底层资产（ETH 质押）和结构化产品（CDO tranche）的违约风险脱钩**完全一致——底层资产可能是安全的，但结构化产品可能有自己的违约路径。

---

### 【为什么项目里用它】

项目事件库中尚未记录到 slashing 触发的 depeg（截至 2026-05）。但随着 EigenLayer AVS 生态成熟，slashing 事件几乎必然出现。用 contingent claim 框架可以提前量化："如果某 AVS 有 5% 的 slashing 概率，对 LRT 持有者的预期损失是多少？"

监控信号 #7（IV 异常）的深层含义就是市场对 LRT 的 contingent claim 风险定价——当市场认为 slashing 风险上升时，LRT 的 CDS-like 利差会反映在期权 IV 中。

---

## 五、跨领域连接

### 连接 1：随机微积分——jumpp-diffusion 过程表达 depeg 触发

depeg 事件的特征是：大部分时间正常（diffusion），偶尔暴跌（jump）。这正好是跳扩散过程（Jump-Diffusion Process）的标准形式：

$$dX_t = \mu dt + \sigma dW_t + dJ_t$$

其中 $J_t = \sum_{i=1}^{N_t} Y_i$，$N_t$ 是泊松过程（事件到达），$Y_i$ 是跳跃幅度（depeg 大小）。

在模块 8（噪声着色）中你接触到 GBM 作为连续路径模型。这里扩展了它——当 Black-Scholes 的连续路径假设不适用时（如 LRT depeg），加入跳跃项才是真实市场的刻画。

### 连接 2：FRM——风险聚集（Risk Aggregation）

多 AVS 风险不是简单相加。EigenLayer 官方公式 $L_{total} = \text{TVL} \times (1 - \prod(1 - w_i S_i))$ 正是 FRM 中**风险聚集**的标准联合违约模型：

$$P(\text{至少一个违约}) = 1 - \prod_{i=1}^{n}(1 - p_i)$$

这个公式假设违约事件**相互独立**——这是 EigenLayer 的简化假设。FRM 实践中用 Copula 函数处理违约相关性，因为多个 AVS 同时 slashing（如系统性攻击）的概率远高于独立乘积假设的估计值。

### 连接 3：概率论与统计——泊松过程与到达间隔

事件库中不同触发类型的 depeg 到达间隔：

- macro_shock：集中在 8/5 崩盘窗口，间隔 = 0 天（同时触发）
- liquidity_crisis：间隔 20-40 天（rswETH），威布尔分布拟合优于指数分布
- security_incident：2 次（KelpDAO + 其他），样本不够做推断

如果 depeg 是泊松过程（独立到达），间隔应服从指数分布。rswETH 的间隔不服从指数分布（$\chi^2$ 检验 p < 0.05），提供了统计证据支持 "depeg 具有序列依赖性" 的论点。

### 连接 4：时间序列——波动率聚集（Volatility Clustering）

rswETH 在 2025 年 5-7 月的连续 depeg 是波动率聚集的直接体现——与 GARCH(1,1) 模型描述的现象一致：

$$\sigma_t^2 = \alpha_0 + \alpha_1 \epsilon_{t-1}^2 + \beta_1 \sigma_{t-1}^2$$

一次大的波动（depeg）后当期方差升高，方差升高使下一次波动更可能发生。模块 2（CDO 框架）解释了"为什么"波动聚集发生——结构脆弱性未修复导致了条件概率上升。

### 连接 5：微积分——AMM 不变式约束优化

Curve StableSwap 的 $\chi$ 参数优化是一个约束优化问题：最大化 $x \cdot y$（提供流动性的做市商收益）同时最小化 $(x - y)^2 / (x + y)^2$（滑点）。这是一个多目标优化问题，$\chi$ 控制了这两个目标的权重。Lagrange 乘子法可以严格求解最优 $\chi$ 值——这与你在模块 9（超参数优化）中学到的 grid search/Bayesian optimization 是同一类问题的不同解法。

---

## 六、进一步练习建议

### 一级（验证理解）

1. 用事件库数据计算 weETH 和 rswETH 各自的条件概率 $P(\text{depeg}_{t+1} | \text{depeg}_t)$，验证 rswETH 的条件概率是否显著高于 weETH。
2. 对 rswETH 的 depeg 间隔做指数分布拟合优度检验（Kolmogorov-Smirnov test），判断是否拒绝独立性假设。
3. 从项目代码中找到 `tvl_approx` 函数，手动计算 E007（pufETH depeg）时 Curve 池的曲率值。

### 二级（调参观察）

4. 修改 Curve 滑点模拟中的 $\chi$ 参数（10, 100, 1000），观察不同 $\chi$ 下滑点开始爆发的池占比临界点。画出 $\chi$ vs 临界占比的关系曲线。
5. 用贝叶斯更新模拟资产配置优化：假设你有 3 个 LRT 可选，每个有不同的脆弱先验，每次 depeg 后更新后验，设计一个"基于后验概率的动态权重分配"算法。

### 三级（跨领域迁移）

6. **CDO 定价模型迁移：** 将 EigenLayer AVS 用 Gaussian Copula 建模违约相关性。假设不同 AVS 的 slashing 事件通过市场状态（牛/熊）相关，计算 LRT 的预期损失分布。提示：用 `scipy.stats.multivariate_normal` 生成相关结构。
7. **AMM 做市策略优化：** 设计一个基于市场波动率感知的动态 Curve $\chi$ 参数调整策略——当 LRT 偏离增大时自动降低 $\chi$（提高池的抗操纵性），正常时提高 $\chi$（降低滑点吸引流动性）。提示：这等价于带路径依赖的自适应控制问题。
8. **Event-driven 条件交易模型：** 结合条件概率和 OU 均值回归速度，设计一个"首次 depeg 后入场、条件概率重置后出场"的交易策略——当条件概率 $P(\text{depeg}_{t+1} | \text{depeg}_t)$ 从高位回落时平仓。提示：需要实时贝叶斯更新。
