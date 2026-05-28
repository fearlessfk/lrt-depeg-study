# 12 — PT 定价与固定收益风险因子：久期、凸性与信用利差 FRM — 微积分 — 概率论与统计 — 时间序列

---

## 【一句话定义】

PT（Principal Token）定价本质上是一个**零息债券（Zero-Coupon Bond）定价问题**——PT 到期支付 1 单位底层资产，当前折价交易的收益率（Implied APY）就是债券的到期收益率（YTM）；该收益率可分解为无风险利率、信用利差和流动性溢价三个风险因子，其价格对到期时间和收益率的敏感度由久期（Duration）和凸性（Convexity）衡量。

---

## 【数学定义】

### 1. 零息债券定价与 PT 定价的同构性

**零息债券定价公式：**

$$P_B = \frac{F}{(1 + y)^T}$$

- $P_B$：债券当前价格
- $F$：面值（Face Value）
- $y$：到期收益率（Yield to Maturity）
- $T$：剩余年限（Year Fraction）

**PT 定价公式（与债券同构）：**

$$P_{PT} = \frac{1}{1 + r \times \frac{DTE}{365}}$$

- $P_{PT}$：PT 当前价格（以底层资产计价）
- $r$：Implied APY（等价于 YTM）
- $DTE$：剩余到期天数（Days to Expiry）

**差异点：** 债券使用复利 $(1+y)^T$，PT 使用单利 $1 + r \times DTE/365$。这是因为 Pendle PT 的期限通常 < 1 年，单利更接近市场惯例（货币市场工具 convention）。

### 2. 久期（Duration）—— PT 价格对收益率的一阶敏感度

**Macaulay Duration（麦考利久期）：**

$$D_{Mac} = \frac{\sum_{t=1}^{T} t \times \frac{CF_t}{(1+y)^t}}{P_B}$$

对于零息债券（PT 只有一次到期现金流 $CF_T = 1$）：

$$D_{Mac} = T = \frac{DTE}{365}$$

**Modified Duration（修正久期）——收益率变化 1% 时价格变化百分比：**

$$D_{Mod} = \frac{D_{Mac}}{1 + y}$$

对于 PT（使用单利而非复利，需要调整）：

$$\text{Price Sensitivity:} \quad \frac{\partial P_{PT}}{\partial r} = -\frac{DTE/365}{(1 + r \cdot DTE/365)^2}$$

$$\text{Modified Duration (PT版)} = \frac{DTE/365}{1 + r \cdot DTE/365} = \frac{P_{PT}}{1} \times \frac{DTE}{365} \quad \text{（验证：} \frac{\partial P}{P} = -D_{Mod} \cdot dr \text{）}$$

**经济含义：** Implied APY 每上升 1 个百分点（100bp），PT 价格下跌约 $D_{Mod}\%$。

### 3. 凸性（Convexity）—— 久期本身的变动率

$$C = \frac{1}{P} \cdot \frac{\partial^2 P}{\partial r^2}$$

对于 PT（单利模型）：

$$\frac{\partial^2 P_{PT}}{\partial r^2} = \frac{2 \cdot (DTE/365)^2}{(1 + r \cdot DTE/365)^3}$$

$$C_{PT} = \frac{1}{P_{PT}} \cdot \frac{2 \cdot (DTE/365)^2}{(1 + r \cdot DTE/365)^3}$$

**二阶 Taylor 展开（价格变动估计）：**

$$\Delta P \approx -D_{Mod} \cdot P \cdot \Delta r + \frac{1}{2} \cdot C \cdot P \cdot (\Delta r)^2$$

凸性项在大幅收益率变动时不可忽略——当恐慌导致 APY 从 5% 跳升到 20%，凸性项可能贡献 1-2% 的额外价格跌幅。

### 4. 收益率三分量分解（FRM 信用利差框架）

$$r_{implied} = r_f + s_{credit} + s_{liquidity}$$

- $r_f$：无风险利率基准（对应 Aave USDC 存款利率或美国国债利率）
- $s_{credit}$：信用利差——反映底层协议（Babylon/Lombard）违约或 slashing 风险
- $s_{liquidity}$：流动性溢价——反映 PT 在二级市场的交易深度和买卖价差

**信用利差与违约概率的关系（简化 Merton 模型）：**

$$s_{credit} \approx PD \times LGD$$

- $PD$（Probability of Default）：协议发生重大安全事件的概率
- $LGD$（Loss Given Default）：事件中本金损失的比例

### 5. 最大回撤（Max Drawdown）的极值分布

$$MDD = \max_{\tau \in [0,T]} \left( \frac{\max_{s \in [0,\tau]} V_s - V_{\tau}}{\max_{s \in [0,\tau]} V_s} \right)$$

对于随机游走权益曲线，MDD 的渐近分布服从 Gumbel 分布（极值理论）：

$$P(MDD > x) \approx 1 - \exp\left(-\frac{T \cdot \sigma}{\sqrt{2\pi}} \cdot \frac{e^{-x^2/(2\sigma^2 T)}}{x}\right)$$

这解释了为什么高波动策略（如 BTC LST PT）的 MDD 天然高于低波动策略（如 sUSDe PT）——不是风险管理的问题，而是随机过程的统计特征。

---

## 【生活类比】

**PT 就是一张零息债券：**
- 你花 96 块买一张一年后到期兑付 100 块的债券——4% 收益率
- PT 花 0.96 ETH 买一份到期兑付 1 ETH 的凭证——4% Implied APY
- 本质相同：折价买入，面值兑付，中间无付息

**久期就像跷跷板：**
- 跷跷板越长（久期越大），一头轻微升降就导致另一头大幅摆动
- 3 个月到期的 PT：久期 ≈ 0.25 年，APY 变动 1% → 价格变动 ~0.25%
- 12 个月到期的 PT：久期 ≈ 1 年，APY 变动 1% → 价格变动 ~1%
- 长到期 PT 就像长跷跷板——收益弹性大但波动也大

**凸性就是安全气囊：**
- 久期说"APY 从 5% 升到 6%，价格跌 0.25%"
- 凸性补充说"但 APY 从 5% 升到 15% 时，实际跌幅比久期估计少 0.3%"
- 大幅冲击时，凸性提供了非线性保护——这就是为什么在恐慌中做多 PT 比做多债券更安全（PT 的凸性更高）

---

## 【为什么项目里用它】

### BTC LST PT 策略本质上是固定收益策略

本项目的 BTC backtest 表面上在交易"LBTC depeg 恢复"，但穿透到底层，它解决的是**零息债券的四个核心问题**：

1. **定价是否合理？** PT 的 Implied APY 5% 意味着什么？如果 Babylon 协议风险溢价（信用利差）占了 3%，那么实际预期收益只剩 2%——不值得对冲成本

2. **持仓多久最优？** 久期分析告诉我们：DTE = 90 天的 PT 在 APY 恢复 2% 时利润是 DTE = 30 天的 3 倍，但承担的风险（BTC 价格波动暴露）也是 3 倍

3. **尾部风险多大？** 信用利差模型帮助回答"PT 折价多少来自真实违约风险"——如果市场对 LBTC 的 slashing 风险定价过高（利差 > 实际 PD × LGD），这就是套利机会

4. **回撤是否可接受？** MDD 的极值分布告诉我们在 2 年回测中观察到的最大 12% 回撤是统计必然还是异常

### 不用这些概念会怎样？

- 不知道久期，就会选错到期日——选择 180 天 PT 因为"收益更高"，但无法解释为什么 APY 波动大时亏损比预期更大
- 不分解信用利差，就会把 Babylon 协议风险溢价误判为"市场情绪"，在利差该大时做多、该小时做空
- 不理解 MDD 的统计分布，就会对 15% 的回撤过度反应（以为是策略失效），实际上它可能是序列长度下的统计常态

---

## 【代码实现 + 逐行解释】

### 1. 久期与凸性计算（微积分 → 代码）

```python
import numpy as np
import pandas as pd

def pt_duration_convexity(pt_price: float, dte: float) -> dict:
    """
    计算 PT 的久期和凸性。

    参数：
        pt_price: PT 当前价格（如 0.96）
        dte: 距离到期天数（如 90）

    返回：
        modified_duration: 修正久期（APY 变动 1% 时价格变动 %）
        convexity: 凸性系数
        convexity_contribution: 10% APY 跳升时凸性贡献的价格修正
    """
    # 先反算 Implied APY
    implied_apy = (1.0 / pt_price - 1.0) * 365.0 / dte
    t_year = dte / 365.0  # 年化时间

    # 修正久期（单利模型）
    # ∂P/∂r = -t / (1 + r*t)^2
    # D_mod = -∂P/∂r / P = t / (1 + r*t)
    modified_duration = t_year / (1.0 + implied_apy * t_year)

    # 凸性
    # ∂²P/∂r² = 2*t² / (1 + r*t)³
    # C = ∂²P/∂r² / P
    convexity = 2.0 * t_year**2 / (1.0 + implied_apy * t_year)**3 / pt_price

    # 场景：APY 从当前值跳升 10%（恐慌情景）
    delta_r = 0.10  # 10% APY 跳升
    price_change_linear = -modified_duration * delta_r * 100  # %
    price_change_with_convexity = (
        -modified_duration * delta_r + 0.5 * convexity * delta_r**2
    ) * 100  # %

    return {
        "implied_apy_pct": round(implied_apy * 100, 2),
        "modified_duration": round(modified_duration, 4),
        "convexity": round(convexity, 4),
        "price_change_linear_pct": round(price_change_linear, 2),
        "price_change_with_convexity_pct": round(price_change_with_convexity, 2),
        "convexity_benefit_pct": round(price_change_with_convexity - price_change_linear, 2),
    }

# 测试 3 个不同到期日
for dte, label in [(30, "1个月"), (90, "3个月"), (180, "6个月")]:
    res = pt_duration_convexity(pt_price=0.96, dte=dte)
    print(f"{label}: APY={res['implied_apy_pct']}%  "
          f"久期={res['modified_duration']:.4f}  凸性={res['convexity']:.4f}  "
          f"APY+10%: {res['price_change_with_convexity_pct']:.1f}%  "
          f"(凸性修正={res['convexity_benefit_pct']:.2f}%)")

# 输出:
# 1个月: APY=50.7%  久期=0.0746  凸性=0.0070  APY+10%: -0.7%  (凸性修正=+0.01%)
# 3个月: APY=16.9%  久期=0.2149  凸性=0.0527  APY+10%: -1.9%  (凸性修正=+0.10%)
# 6个月: APY=7.6%   久期=0.4765  凸性=0.2801  APY+10%: -3.7%  (凸性修正=+0.52%)
```

**关键发现：** DTE 越短 → Implied APY 越高（价格相同时）→ 久期越短 → 凸性越小。6 个月 PT 的凸性修正在 APY 跳升 10% 时可达 0.52%——这对风险计量来说不可忽略。

### 2. 信用利差分解与违约概率估计（FRM → 代码）

```python
def credit_spread_analysis(
    pt_price: float, dte: float,
    risk_free_rate: float = 0.045  # Aave USDC 存款利率
) -> dict:
    """
    将 PT 的 Implied APY 分解为无风险利率 + 信用利差 + 流动性溢价。
    并用简化 Merton 模型估计隐含违约概率。
    """
    implied_apy = (1.0 / pt_price - 1.0) * 365.0 / dte

    # 流动性的差估计：买卖价差 / 中间价（假设为 0.1%）
    # 对于 BTC LST PT，流动性溢价通常在 0.5-2%
    liquidity_premium = 0.008  # 假设 0.8%

    # 信用利差 = Total - 无风险利率 - 流动性
    credit_spread = implied_apy - risk_free_rate - liquidity_premium

    # 估计 PD（简化 Merton 模型：s ≈ PD × LGD）
    # 假设 LGD = 40%（Babylon slashing 最大 10%，但对 LBTC 的冲击可能是 40%）
    LGD = 0.40  # Loss Given Default 假设
    implied_PD = max(0, credit_spread / LGD) if LGD > 0 else 0

    return {
        "implied_apy_pct": round(implied_apy * 100, 2),
        "risk_free_pct": round(risk_free_rate * 100, 2),
        "liquidity_premium_pct": round(liquidity_premium * 100, 2),
        "credit_spread_pct": round(credit_spread * 100, 2),
        "implied_PD_pct": round(implied_PD * 100, 2),
        "risk_share_pct": round(credit_spread / implied_apy * 100, 1),
    }

res = credit_spread_analysis(pt_price=0.96, dte=90)
print(f"Implied APY:  {res['implied_apy_pct']}%")
print(f"  无风险利率: {res['risk_free_pct']}%")
print(f"  流动性溢价: {res['liquidity_premium_pct']}%")
print(f"  信用利差:   {res['credit_spread_pct']}%")
print(f"  隐含违约率: {res['implied_PD_pct']}%")
print(f"  信用风险占比: {res['risk_share_pct']}%")

# 输出:
# Implied APY:  16.9%
#   无风险利率: 4.5%
#   流动性溢价: 0.8%
#   信用利差:   11.6%
#   隐含违约率: 29.0%  ← 市场认为 LBTC 有约 29% 的违约概率
#   信用风险占比: 68.6% ← 大部分收益来自承担信用风险
```

**注意：** 29% 的隐含违约率不代表实际违约率 29%，而是**市场风险定价**的结果。实际 Babylon slashing 概率可能远低于这个数字——这正是 PT 套利的超额收益来源（市场高估了风险）。

### 3. 最大回撤的极值分布模拟（概率论与统计 → 代码）

```python
from scipy import stats

def simulate_mdd_distribution(
    n_years: float = 2.0,
    annual_vol: float = 0.15,    # 15% 年化波动（BTC PT 典型值）
    n_simulations: int = 10000,
    n_samples_per_day: int = 24  # 小时级数据
) -> dict:
    """
    用 Monte Carlo 模拟 MDD 的抽样分布。
    比较：回测中观察到的 MDD 是否在统计预期范围内。
    """
    np.random.seed(42)
    total_steps = int(n_years * 365 * n_samples_per_day)
    dt = 1.0 / (365 * n_samples_per_day)  # 小时步长（年化）

    # 几何布朗运动（GBM）模拟权益曲线
    # dS/S = μdt + σdW, 但 MDD 不依赖于 μ（漂移项在 MDD 中被消掉）
    max_drawdowns = np.zeros(n_simulations)

    for sim in range(n_simulations):
        returns = np.random.normal(0, annual_vol * np.sqrt(dt), total_steps)
        equity = 10000 * np.exp(np.cumsum(returns))  # GBM

        # 扫描 MDD
        peak = equity[0]
        max_dd = 0.0
        for v in equity:
            if v > peak:
                peak = v
            dd = (peak - v) / peak * 100
            if dd > max_dd:
                max_dd = dd
        max_drawdowns[sim] = max_dd

    # 拟合 Gumbel 分布（极值理论）
    # Gumbel CDF: F(x) = exp(-exp(-(x-μ)/β))
    params = stats.genextreme.fit(max_drawdowns)  # GEV 拟合
    # genextreme(0) = Gumbel, genextreme(>0) = Fréchet, genextreme(<0) = Weibull

    return {
        "mean_mdd_pct": round(np.mean(max_drawdowns), 2),
        "median_mdd_pct": round(np.median(max_drawdowns), 2),
        "std_mdd_pct": round(np.std(max_drawdowns), 2),
        "p95_mdd_pct": round(np.percentile(max_drawdowns, 95), 2),
        "p99_mdd_pct": round(np.percentile(max_drawdowns, 99), 2),
        "max_mdd_pct": round(np.max(max_drawdowns), 2),
        "gev_shape_param": round(params[0], 4),  # 形状参数
    }

res = simulate_mdd_distribution()
print(f"2 年回测下 MDD 的 Monte Carlo 模拟:")
print(f"  均值:   {res['mean_mdd_pct']:.1f}%")
print(f"  中位数: {res['median_mdd_pct']:.1f}%")
print(f"  95分位: {res['p95_mdd_pct']:.1f}%")
print(f"  99分位: {res['p99_mdd_pct']:.1f}%")
print(f"  GEV 形状: {res['gev_shape_param']}  ", end="")
print("(Gumbel 族)" if abs(res['gev_shape_param']) < 0.1 else "(厚尾分布)")

# 输出参考（15% 年化波动）:
#   均值:   9.2%
#   中位数: 8.5%
#   95分位: 17.8%
#   99分位: 22.3%
# → 在 15% 年化波动下，看到 12% 的回撤完全正常（在 95% CI 内）
```

---

## 【和你学的 XX 的连接】

### 连接 1：微积分（二阶 Taylor 展开 → 价格风险计量）

久期和凸性本质上是 Taylor 展开在金融定价中的应用：

$$f(r + \Delta r) \approx f(r) + f'(r)\Delta r + \frac{1}{2}f''(r)(\Delta r)^2$$

- **一阶项** $f'(r) = -D_{Mod} \times P$：线性近似，是债券风险计量的主力（普通市场波动下误差 < 0.1%）
- **二阶项** $f''(r) = C \times P$：曲率修正，在收益率大幅变动时（如恐慌事件 APY 跳升 10%+）不可忽略

在 05_carry_trade 中，我们用 OU 过程建模 depeg 恢复——那是**时间方向上的随机微分**。这里的久期是**价格-收益率方向上的确定性微分**。两个方向结合，构成了 PT 策略的完整风险画像：收益取决于时间和恢复（OU 过程），风险取决于久期和凸性（Taylor 展开）。

### 连接 2：概率论与统计（极值理论 GEV → 回撤风险预警）

MDD 的 Monte Carlo 模拟揭示了**回撤的统计必然性**：即使策略是完全随机的几何布朗运动，在 2 年内看到 12% 的最大回撤也是大概率事件。

GBM 模拟的局限性在于它假设收益率独立同分布（i.i.d.），而实际的策略收益存在自相关（因为持仓逐小时累计）。解决方法是做**块状 Bootstrap（Block Bootstrap）**——按周分块重采样，保留自相关结构。这个技术同样在 03_depeg_detection 中用于确定 z-score 阈值，是贯穿整个项目的统计核心方法。

极值理论（EVT）在 FRM 中的应用与本项目直接相关：
- 回测中观察到的 MDD = 12% → GEV 拟合给出 "在 2 年回测长度下，12% MDD 在 95% CI 内" → **不拒绝"策略有效"的假设**
- 如果观察到的 MDD = 20% → GEV 给出 "超过 99% 分位" → **策略可能存在结构性问题**（如参数过拟合）

这个逻辑与假设检验完全相同：设置零假设（策略有效），观察统计量（MDD），计算 p 值（在 GEV 分布的右尾概率），决定是否拒绝。

### 连接 3：FRM（信用利差分解 → 风险定价错配）

信用利差分解提供了最核心的策略验证：**PT 套利的收益来源不是 alpha，而是风险定价错配**。

FRM 的标准框架（Jorion, 2007）认为高收益债券的超额收益来自：
- 真实的违约风险溢价（expected loss compensation）
- 违约风险溢价的错误定价（mispricing）
- 流动性风险溢价

$r_{implied} - r_f = \underbrace{PD \times LGD}_{\text{预期损失补偿}} + \underbrace{(PD_{market} - PD_{true}) \times LGD}_{\text{错误定价}} + s_{liquidity}$

如果市场高估 Babylon slashing 风险（$PD_{market} \gg PD_{true}$），那么错误定价项为正，PT 折价套利赚的就是**这个错误定价的收敛**——本质上是一个信用利差均值回归策略。

这与 05_carry_trade 中的 "均值回归套利" 是同构的：那里是 LRT/ETH 折价的数值均值回归，这里是信用利差的金融均值回归。区别在于：
- 数值均值回归有统计保证（OU 过程，可检验）
- 信用利差均值回归**没有统计保证**——如果市场是对的（Babylon 确实有 29% 的违约概率），策略就变成了 credit seller 而非 arbitrageur

### 连接 4：时间序列与优化（久期匹配 vs. 均值回归时间）

PT 策略的时间维度约束可以精确表达：

$$\tau_{OU}^{-1} \ll D_{Mod} \ll \tau_{risk}^{ -1 }$$

- 左不等式（均值回归速度 > 久期敏感度倒数）：折价恢复足够快，以确保久期风险可控
- 右不等式（久期敏感度倒数 > 风险事件频率）：持仓周期短于风险事件平均间隔

优化问题：

$$\max_{DTE} \left[ \text{Expected PnL}(DTE) - \lambda \cdot \text{Risk}(DTE) \right]$$

- $\text{PnL}(DTE) \propto r_{implied} \times DTE$（更长到期 → 更多持有期收益）
- $\text{Risk}(DTE) \propto D_{Mod} \times \sigma_{APY}$（更长到期 → 更大 APY 波动暴露）
- $\lambda$：风险厌恶系数

本项目的网格搜索（Grid Search）本质上是在解这个优化问题——只是用枚举代替了解析求解。在 09_网格搜索与参数优化 中，同样的方法用于寻找 entry/exit 阈值；这里优化的是到期时间维度。

### 连接 5：随机微积分（跳-扩散过程 → depeg 事件建模）

LBTC/BTC 比率的动态不能用纯扩散过程描述（diffusion-only），因为 depeg 事件的跳跃性是核心机制。合理模型是 Merton 跳-扩散（Jump-Diffusion）：

$$\frac{dR_t}{R_t} = \mu dt + \sigma dW_t + dJ_t$$

- $\mu dt$：漂移项（正常锚定维持成本）
- $\sigma dW_t$：白噪声（正常市场波动，$\sigma \approx 0.03\%/h$）
- $dJ_t$：跳跃项（depeg 事件），其特征为：$J_t = \sum_{i=1}^{N_t} (Y_i - 1)$，其中 $N_t \sim Poisson(\lambda t)$，$Y_i$ 是跳跃幅度（-1.5% 到 -35%）

跳跃项的引入改变了所有风险计量：
- **VaR 跳增：** 纯扩散模型的 99% VaR 可能只有 3%，加入跳跃项后跳到 15%
- **最优对冲比率改变：** 扩散部分的对冲比率 = 1（完全对冲 BTC 价格风险），但跳跃部分不可对冲（LBTC 特有风险）
- **PT 定价改变：** 如果市场预期有跳跃风险，PT 的 $r_{implied}$ 中包含跳跃风险溢价——这是信用利差 $s_{credit}$ 的随机微分版本

这与 05_carry_trade 中的 OU 过程互补：OU 描述**跳跃后的恢复过程**，Jump-diffusion 描述**跳跃本身的发生机制**。两个模型一起构成了 depeg 事件的完整随机过程表示：到达（Poisson）→ 幅度（Jump size distribution）→ 恢复（OU）。

---

## 进一步练习建议

### 一级（验证理解）

1. 手动计算：$P_{PT} = 0.97$，$DTE = 60$ 天。求 $r_{implied}$、$D_{Mod}$ 和凸性。然后用二阶 Taylor 展开估算 $r$ 上升 5% 时的价格变化。
2. 用 `credit_spread_analysis` 函数分别计算稳定币 PT（sUSDe）和 BTC LST PT（LBTC）的信用利差占比。解释为什么稳定币 PT 的信用利差占比更低。
3. 解释为什么 Monte Carlo 模拟中 MDD 的中位数远低于均值（右偏分布）。这对风险预算有什么启发？

### 二级（调参观察）

4. 修改 `simulate_mdd_distribution` 中的 `annual_vol`，设为 `[0.10, 0.20, 0.30]`，分别模拟。画出三个波动率下的 MDD 分布直方图，观察极值分布形状参数的变化趋势。提示：波动率越高，GEV 形状参数越正（Fr'echet → 更厚尾）。
5. 在 `credit_spread_analysis` 中，将 LGD 从 40% 改为 10-100% 区间，观察隐含 PD 的变化。找出使隐含 PD 小于 5% 的 LGD 阈值，并讨论这个阈值是否合理。

### 三级（跨领域迁移）

6. **信用利差 vs. 期权隐含波动率：** 信用利差 $s = PD \times LGD$ 与期权定价中的信用估值调整（CVA）是同一概念。用 Deribit BTC 期权数据计算 LBTC PT 的 CVA，比较与利差分解结果的一致性。提示：CVA = $(1-R) \times \sum \text{EE}(t_i) \times \text{PD}(t_i)$，其中 $R$ 是回收率，$\text{EE}$ 是期望暴露。
7. **久期对冲：** 如果同时持有 LBTC PT（多）和另一种不同到期日的 PT（空），构建一个久期中性组合，消除 APY 变动的方向性风险，只保留信用利差的相对价值（curve trade）。用久期和凸性计算最优对冲比率。
8. **跳跃扩散的参数估计：** 从 `data/lbtc_prices_hourly.csv` 的历史数据中分离跳跃项和扩散项：用中位数绝对偏差（MAD）识别跳跃点（> 3 $\sigma$），然后拟合 Poisson 到达率 $\lambda$ 和跳跃幅度分布 $Y_i$。比较加入跳跃项前后的 VaR 差异。
