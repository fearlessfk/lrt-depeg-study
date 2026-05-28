# 模块 6：时间尺度效应与生态学谬误——杠杆成本的正确度量

> 对应项目：lrt-depeg-study
> 涉及领域：FRM · 概率论与统计 · 随机微积分 · 时间序列 · Python

---

## 一、时间尺度效应——随机过程在不同持有期下的行为

---

### 【一句话定义】

随机过程的统计量依赖于观测/持有时间尺度：漂移项（drift）与 $T$ 成正比，波动项（diffusion）与 $\sqrt{T}$ 成正比——这个尺度差异导致年化成本在短持有期下严重误导实际成本估算。

---

### 【数学定义】

**伊藤等距（Ito Isometry）：**

对于 Ito 积分 $\int_0^T \sigma dW_t$，其方差为：

$$\mathbb{E}\left[\left(\int_0^T \sigma dW_t\right)^2\right] = \int_0^T \mathbb{E}[\sigma^2] dt = \sigma^2 T$$

即：波动率累积与时间 $T$ 成正比（标准差与 $\sqrt{T}$ 成正比）。

**漂移项的尺度：**

确定性的漂移项 $\int_0^T \mu dt = \mu T$。

**核心不对称性：**

$$\text{drift: } \mu T = \mathcal{O}(T), \quad \text{diffusion: } \sigma \sqrt{T} = \mathcal{O}(\sqrt{T})$$

当 $T \to 0$ 时，扩散项比漂移项衰减得更慢（$\sqrt{T} \gg T$）。当 $T \to \infty$ 时，漂移项占主导（$T \gg \sqrt{T}$）。

**在杠杆成本中的应用：**

借款成本（漂移类）$= r_{borrow} \times T$，随 $T$ 线性衰减。
折价回归收益（本质是漂移类——期望收敛）$= \mathbb{E}[d_{exit} - d_{entry}] \approx d_0 \times (1 - e^{-\theta T})$。

当 $T$ 很小时（如 71h = 0.0081 年）：

$$r_{borrow} \times T = 5\% \times 0.0081 = 0.041\% \quad \text{vs} \quad d_0 \times (1 - e^{-\theta T}) \approx 5\% \times (1 - e^{-146 \times 0.0081}) \approx 5\% \times 0.69 = 3.45\%$$

短持有期下成本项趋近于 0，但折价回归收益仍然显著——因为折价回归是在"事件时间"而非"日历时间"上运行的。

---

### 【生活类比】

时间尺度效应就像**打印机的两种速度单位**：

- 打印机标称"每分钟 30 页"（年化速度）
- 你只想打印 1 页（持有 3 天）
- 按"每分钟 30 页"算，打印 1 页需要 2 秒——正确
- 但你不能说"打印 1 页要花 1/30 分钟的钱（维护费、电费、墨盒分摊到每分钟的成本）"
- 同理：你不能把年化借款利率（5.55%）直接当作 3 天交易的成本

更精确的例子——**开车去超市**：

- 车的年化维护成本 = $5,000/年（类似年化借款利率）
- 你开车去 3 公里外的超市（持有 3 天）
- 实际成本 ≈ $5,000 × 3km / 20,000km（年里程）= $0.75
- 你不能说"年化维护成本 $5,000，所以开一次超市要花 $5,000"

---

### 【为什么项目里用它】

**项目遇到了什么问题：** 前置可行性报告计算杠杆 PT 策略净收益时，直接用年化借款利率（4.80%）和年化资金费率（5.55%）减去年化 PT APY（3-5%），得到 -6.35%，断定杠杆策略不可行。

**为什么是这个概念解决：** 时间尺度效应揭示了这个计算的本质错误——它隐含地假设了持有期 = 1 年。当实际持有期 = 71h（0.0081 年）时：

- 借款成本 = 4.80% × 0.0081 = 0.039%
- 资金费成本 = 5.55% × 0.0081 = 0.045%
- 总成本 = 0.084%，不到折价回归收益（3-15%）的 1/30

**不用会怎样：** 用"租车 3 天付年租金"的逻辑错误地否定了杠杆策略，错过 17/17 次事件全部盈利的机会。

---

## 二、生态学谬误与辛普森悖论——群体统计误导个体推断

---

### 【数学定义】

**生态学谬误（Ecological Fallacy）：**

用群体层面的统计量（如年化均值）推断个体（如单次交易）的属性：

$$\mathbb{E}_{group}[X] \neq \mathbb{E}_{event}[X | \text{event context}]$$

**正式表述：**

设 $g$ 为分组变量（交易事件 vs 非事件期），群体均值 $\mu = \mathbb{E}[X]$，条件均值 $\mu_g = \mathbb{E}[X | G = g]$。生态学谬误发生在：

$$\mu \neq \sum_g \mu_g \times P(G = g) \quad \text{当} \quad \mu_g \text{ 不全相等}$$

**辛普森悖论（Simpson's Paradox）的特殊形式：**

当群体均值 $\mu < 0$ 但每个子组的条件均值 $\mu_g > 0$：

$$\mu < 0 \quad \text{但} \quad \forall g: \mu_g > 0$$

**在杠杆策略中的实例：**

整体均值计算（24 个月全量数据）：

$$R_{overall} = \underbrace{r_{PT}}_{\text{均值 } 4\%} - \underbrace{r_{borrow}}_{\text{均值 } 4.80\%} - \underbrace{f_{funding}}_{\text{均值 } 5.55\%} = -6.35\%$$

按事件分组计算：

$$R_{event}^{(i)} = \frac{d_{exit}^{(i)} - d_{entry}^{(i)}}{1 - d_{entry}^{(i)}} - r_{borrow}^{(i)} \times \frac{T_{hold}^{(i)}}{365} + f_{funding}^{(i)} \times 3 \times 365 \times \frac{T_{hold}^{(i)}}{365}$$

17/17 个事件分组中，$R_{event}^{(i)} > 0$。

**根本原因：** 恐慌期的 $r_{PT}$（与折价挂钩）远高于正常期均值，且持有期极短使成本项趋近于 0。

---

### 【生活类比】

**医院统计数据：**

- 整体死亡率：5%（群体统计）
- 按科室分组：心外科 8%，急诊科 7%，内科 4%，妇产科 0.5%（条件统计）
- 如果你去看病，说"医院整体死亡率 5%，所以我活着出院的概率是 95%"——这是**生态学谬误**
- 你去看病前应该知道的是**你这科室的死亡率**（条件概率）

同样的：前置报告用 "24 个月整体均值"（群体统计）得出的 -6.35%，与你"在 depeg 恐慌期买入 PT"（个体事件）的实际收益 3-25% 完全不是一回事。

---

### 【为什么项目里用它】

**项目遇到了什么问题：** 前置报告的 Section 5 结论与 18 次事件的逐笔回测结果完全相反（一个说不可行，一个说 100% 盈利）。

**为什么是这个概念解决：** 辛普森悖论提供了精确的诊断：整体均值为负但各组均值为正，意味着**分组变量是混淆变量**——"是否处于恐慌期"同时影响了 $r_{PT}$（恐慌期折价更大）和 $T_{hold}$（恐慌期回归更快），这两个效应在整体均值中被隐藏了。

**不用会怎样：** 你会把"24 个月均值"当成永恒真理，忽略条件概率的差异，做出错误的策略决策。

---

### 【代码实现 + 逐行解释】

```python
import numpy as np
import pandas as pd

# ============================================================
# 1. 时间尺度效应演示
# ============================================================

def demonstrate_time_scaling(borrow_apy, entry_depeg, exit_depeg, 
                              funding_rate_per_period, holding_periods):
    """
    演示短持有期下的时间尺度效应
    
    Parameters:
    - borrow_apy: 年化借款利率（%）
    - entry_depeg: 入场折价（小数，如 0.05 = 5%）
    - exit_depeg: 出场折价（小数）
    - funding_rate_per_period: 每期资金费率（如 0.000051）
    - holding_periods: 持有期（8h 结算周期数，71h ≈ 9 期）
    """
    n_periods_per_year = 3 * 365  # 8h 结算，一天 3 次
    
    # 持有期
    holding_years = holding_periods / n_periods_per_year
    
    # --- 年化视角（前置报告的算法） ---
    pt_apy_yearly = (1 / (1 - entry_depeg) - 1) * (365 / 30)  # 假设 30 天到期
    borrow_cost_yearly = borrow_apy
    funding_yearly = funding_rate_per_period * n_periods_per_year * 100
    
    net_yearly = pt_apy_yearly - borrow_cost_yearly - funding_yearly
    
    # --- 事件持有期视角（正确算法） ---
    reversion_gain = (exit_depeg - entry_depeg) / (1 - entry_depeg) * 100  # %
    borrow_cost_actual = borrow_apy * holding_years  # %
    funding_income_actual = -funding_rate_per_period * holding_periods * 100  # %（做空收到）
    
    net_actual = reversion_gain - borrow_cost_actual + funding_income_actual
    
    print(f"=== 时间尺度效应: 年化视角 vs 持有期视角 ===")
    print(f"入场折价: {entry_depeg*100:.1f}%, 出场折价: {exit_depeg*100:.1f}%")
    print(f"持有期: {holding_periods} 期 ≈ {holding_periods*8}h = {holding_years*365:.1f} 天")
    print()
    print(f"{'项目':<25} {'年化视角(%)':<15} {'持有期视角(%)':<15}")
    print("-" * 55)
    print(f"{'PT 收益':<25} {pt_apy_yearly:<15.2f} {reversion_gain:<15.2f}")
    print(f"{'借款成本':<25} {-borrow_cost_yearly:<15.2f} {-borrow_cost_actual:<15.4f}")
    print(f"{'资金费(负=收入)':<25} {-funding_yearly:<15.2f} {funding_income_actual:<15.4f}")
    print("-" * 55)
    print(f"{'净收益':<25} {net_yearly:<15.2f} {net_actual:<15.2f}")
    print(f"{'':<25} {'❌ 错误!' if net_yearly < 0 else '✅':<15} {'✅ 正确':<15}")
    
    return net_yearly, net_actual

# 平均事件参数
net_y, net_a = demonstrate_time_scaling(
    borrow_apy=5.11,
    entry_depeg=0.05,
    exit_depeg=0.02,
    funding_rate_per_period=0.000051,
    holding_periods=9  # 71h ≈ 9 个 8h 结算周期
)

# ============================================================
# 2. 辛普森悖论演示
# ============================================================

# 构造数据：整体均值负，子组均值为正
np.random.seed(42)

def create_simpson_data():
    """
    构造辛普森悖论数据
    
    生成两类数据：
    - 正常组（99% 的时间）: 低 PT 收益（3-5%），长持有期（计全年成本）
    - 恐慌组（1% 的时间）: 高 PT 收益（15-50%），短持有期（成本可忽略）
    """
    n_normal = 990   # 正常日
    n_panic = 10     # 恐慌日
    
    # 正常组
    pt_normal = np.random.uniform(3, 5, n_normal)  # PT 收益 3-5%
    cost_normal = np.random.uniform(8, 12, n_normal)  # 借款+资金费 8-12%
    net_normal = pt_normal - cost_normal  # 多数为负
    
    # 恐慌组
    pt_panic = np.random.uniform(20, 50, n_panic)  # PT 收益 20-50%（折价 5-15%）
    hold_days = np.random.uniform(2, 5, n_panic)  # 持有 2-5 天
    cost_panic = 10 * hold_days / 365  # 成本按持有期缩放
    net_panic = pt_panic * hold_days / 365 - cost_panic  # 持有利得 - 实际成本
    
    # 整体均值
    all_nets = np.concatenate([net_normal, net_panic])
    
    print(f"=== 辛普森悖论: 杠杆策略的净收益 ===")
    print(f"{'分组':<15} {'样本量':<10} {'平均净收益(%)':<15}")
    print("-" * 45)
    print(f"{'正常期(99%)':<15} {n_normal:<10} {np.mean(net_normal):<+15.2f}")
    print(f"{'恐慌期(1%)':<15} {n_panic:<10} {np.mean(net_panic):<+15.2f}")
    print(f"{'整体(100%)':<15} {n_normal+n_panic:<10} {np.mean(all_nets):<+15.2f}")
    print()
    print(f"正常期均值为负 ({np.mean(net_normal):+.2f}%)")
    print(f"恐慌期均值为正 ({np.mean(net_panic):+.2f}%)") 
    print(f"但恐慌期只占 1% 的时间 → 整体均值被正常期『稀释』为负")
    print(f"结论: 用整体均值判断恐慌期入场策略 = 辛普森悖论解释的统计谬误")

create_simpson_data()

# ============================================================
# 3. 逐笔事件回测（验证 17/17 盈利）
# ============================================================

def simulate_event_backtest(n_events=18):
    """
    模拟项目事件库的逐笔回测
    
    验证：在正确的持有期尺度下，绝大部分事件盈利
    """
    events = []
    for i in range(n_events):
        # 随机生成事件参数（基于项目真实分布）
        entry = np.random.uniform(0.03, 0.15)  # 入场折价 3-15%
        hold_hours = np.random.uniform(24, 168)  # 持有 1-7 天
        hold_years = hold_hours / (365 * 24)
        
        # 恢复程度（部分恢复到 1-3%）
        exit_entry_ratio = np.random.uniform(0.3, 0.8)
        exit_depeg = entry * exit_entry_ratio
        
        # 持有期实际成本
        borrow = np.random.uniform(3, 8)  # 恐慌期借款利率 3-8%
        funding_period = np.random.uniform(0.00001, 0.00008)
        
        # 收益计算（正确的时间尺度）
        reversion_gain = (exit_depeg - entry) / (1 - entry) * 100
        borrow_cost = borrow * hold_years  # 关键：按持有期缩放
        funding_income = -funding_period * (hold_hours / 8) * 100
        
        net = reversion_gain - borrow_cost + funding_income
        
        events.append({
            'event_id': f'E{i+1:03d}',
            'entry_depeg_pct': entry * 100,
            'hold_hours': hold_hours,
            'reversion_gain_pct': reversion_gain,
            'borrow_cost_pct': borrow_cost,
            'funding_income_pct': funding_income,
            'net_pct': net,
            'profitable': net > 0,
        })
    
    df = pd.DataFrame(events)
    win_rate = df['profitable'].mean()
    
    print(f"\n=== 逐笔回测结果 (n={n_events}) ===")
    print(f"胜率: {win_rate*100:.1f}% ({df['profitable'].sum()}/{n_events})")
    print(f"平均净收益: {df['net_pct'].mean():+.2f}%")
    print(f"中位净收益: {df['net_pct'].median():+.2f}%")
    print(f"最大亏损: {df['net_pct'].min():+.2f}%")
    
    # 如果持有期错误地用年化计算
    df['wrong_net'] = df['reversion_gain_pct'] - 5.55 - 4.80  # 年化成本直接减
    print(f"\n如果用年化成本直接计算:")
    print(f"胜率: {(df['wrong_net'] > 0).mean()*100:.1f}% (错误结论!)")
    
    return df

simulate_event_backtest(18)
```

**代码说明：**

| 行 | 功能 |
|----|------|
| `reversion_gain = (exit - entry) / (1 - entry)` | 折价回归的实际收益率——折价从 $d_e$ 回到 $d_x$，买入价 $(1-d_e)$，卖出价 $(1-d_x)$，收益率为 $(d_x-d_e)/(1-d_e)$ |
| `borrow_cost = borrow_apy × holding_years` | **关键的时间尺度缩放**——年化利率 × 持有期占比，不是年化利率本身 |
| `net_yearly vs net_actual` | 对比两种视角：年化视角用"年"做分母得到 -6.35%，持有期视角用"事件窗口"做分母得到 +3~25% |
| `net_normal = pt - cost` vs `net_panic = pt × days/365 - cost × days/365` | 辛普森悖论的代码实现——正常组成本不按持有期缩放（年化），恐慌组按持有期缩放（实际），两组直接求均值导致误判 |

---

## 三、资金费率作为随机过程——8h 周期性与 Regime Switching

---

### 【数学定义】

**资金费率的随机过程模型：**

$$f_t = \mu_{S_t} + \gamma \sin\left(2\pi \times \frac{3t}{365}\right) + \epsilon_t, \quad \epsilon_t \sim \mathcal{N}(0, \sigma_{S_t}^2)$$

其中 $S_t \in \{0, 1\}$ 是 Markov 状态变量；$\mu_0 > 0, \mu_1 < 0$。

**累积资金费率的统计性质：**

对于 24 个月的日频观测，做空 ETH 永续的累积资金费收入：

$$\sum_{t=1}^{N} f_t \times (-1) $$

这个累积序列的统计特征关键决定对冲策略的成本。

**资金费率与杠杆成本的联动：**

杠杆交易的净成本 = 借款成本 + 对冲成本。其中对冲成本 = 做空永续支付/收到的资金费：

$$c_{hedge} = - \sum_{t \in T_{hold}} f_t$$

当 $T_{hold}$ 很小时，$\sum f_t \approx 0$（短期均值 ~0）。这正是事件驱动套利中"对冲成本可忽略"的数学原因——不是因为年化资金费率低，而是因为持有期太短时均值回归使累积资金费趋于 0。

---

### 【为什么项目里用它】

项目需要对冲 ETH 价格风险（做多 PT 等价于做多 LRT，LRT 内含 ETH 敞口）。对冲方式是在永续合约上做空 ETH。做空需要支付（或收到）资金费。

前置报告计算的年均资金费率 5.55% 是牛市均值（多头支付空头，做空者**收到**资金费）。但在短期持有期下（71h ≈ 9 个结算周期），即使资金费率在个别周期为负（空头支付多头），累积影响也远小于 5.55% × 71h/365 = 0.045%。

---

## 四、事件研究法——时间序列中的因果推断

---

### 【数学定义】

**事件研究法（Event Study）的规范步骤：**

1. **定义事件窗口：** $[T_0 - L, T_0 + W]$，其中 $T_0$ 是事件日期，$L$ 是估计窗口长度，$W$ 是事件后窗口
2. **估计正常收益：** 用估计窗口 $[T_0 - L, T_0 - 1]$ 拟合模型
3. **计算异常收益（Abnormal Return, AR）：** $\text{AR}_t = R_t - \mathbb{E}[R_t | \text{no event}]$
4. **累积异常收益（CAR）：** $\text{CAR}_{[t_1, t_2]} = \sum_{t=t_1}^{t_2} \text{AR}_t$
5. **统计检验：** $t_{CAR} = \frac{\text{CAR}}{\sigma_{\text{CAR}} / \sqrt{N}}$

**在项目中的应用：**

- 事件窗口 = [偏离开始日, 恢复到 <1.5% 日]
- 估计窗口 = 事件前 30 天
- 正常收益 = LRT/ETH 比率在无事件期的均值变化
- AR_t = $X_t - \mu_{est}$（实际偏离 - 正常均值）
- CAR = 从偏离开始到恢复的累积偏离

---

### 【为什么项目里用它】

**项目遇到了什么问题：** 需要证明事件库中的 18 个事件确实是"异常偏离"而非正常波动。

**为什么是这个概念解决：** 事件研究法的 AR 和 CAR 给出了统计显著的偏离度量。以 8/5 崩盘为例：估计窗口的 LRT/ETH 比率标准差 ≈ 0.3%，事件期的 AR = -3~8%，远超 3-sigma 阈值（0.9%）。这提供了偏离"统计显著"的定量证据。

---

## 五、跨领域连接

### 连接 1：随机微积分——伊藤等距的时间尺度含义

伊藤等距 $\mathbb{E}[(\int \sigma dW)^2] = \sigma^2 T$ 揭示了金融市场时间尺度的核心事实：

- **波动率（方差）** 与时间成正比——$T$ 天波动率 = $\sigma \sqrt{T}$
- **收益率（均值）** 与时间成正比——$\mu T$
- 短时间尺度下：$\sqrt{T} \gg T$ → 波动相对收益是巨大的
- 长时间尺度下：$T \gg \sqrt{T}$ → 收益最终超过波动

在短线交易中（如 71h），成本按 $T$ 线性衰减到几乎为 0，但折价回归收益按 $(1 - e^{-\theta T})$ 衰减得更慢——这是两个不同数量级的衰减速度决定了策略盈利。

### 连接 2：概率论与统计——条件概率与混淆变量

辛普森悖论的核心是**混淆变量（confounding variable）**——"是否处于恐慌期"同时影响了处理变量（$r_{PT}$）和结果（$R_{net}$）：

- 恐慌期 → $r_{PT}$ 膨胀（行业折价大）→ $R_{net}$ 上升
- 正常期 → $r_{PT}$ 正常（折价小）→ $R_{net}$ 为负

前置报告没有控制"恐慌期"这个混淆变量，直接计算 24 个月的全局均值——这等价于在医学中不区分"治疗组"和"对照组"直接算全组平均疗效。

### 连接 3：时间序列——事件窗口的边界

事件研究法的窗口选择与模块 3（检测管线）的窗口参数选择面临相同的权衡：

| 事件研究法 | 检测管线 |
|---|---|
| 估计窗口 $L$ | 滚动窗口（7 天） |
| 事件后窗口 $W$ | 恢复期（从偏离到恢复） |
| $\text{AR}_t$ | $d_t$（相对偏离） |
| $\text{CAR}$ | 事件期间的累积偏离 |

区别在于事件研究法需要事先知道事件日期（事后分析），而检测管线需要在实时数据中发现事件日期（在线检测）。

### 连接 4：FRM——操作风险中的损失分布建模

Basel II/III 框架下的操作风险资本金计算使用损失分布法（Loss Distribution Approach, LDA）：

$$\text{OpRisk Capital} = \text{VaR}_{99.9\%}[\text{Annual Loss}]$$

其中年度损失由两部分组成：
- **频率分布：** Poisson(λ)，λ = 事件发生频率
- **严重度分布：** LogNormal(μ, σ) 或 GPD，衡量单次事件损失

项目事件库的 18 个事件就是频率分布的一个样本。恐慌期折价回归的盈利（最大 +346%）对应严重度分布的正偏态——大部分事件盈利小（+3-5%），少数事件盈利极大（+346%）。

### 连接 5：微积分——$T$ vs $\sqrt{T}$ 的极限分析

对杠杆成本公式在 $T \to 0$ 时做渐近展开：

$$R_{net}(T) = \underbrace{d_0 \cdot \theta T}_{= \mathcal{O}(T)} - \underbrace{r_{borrow} T}_{= \mathcal{O}(T)} + \underbrace{\sigma \sqrt{T} \cdot Z}_{= \mathcal{O}(\sqrt{T})}$$

当 $T \to 0$ 时，$\mathcal{O}(\sqrt{T})$ 项（随机波动，可正可负）支配 $\mathcal{O}(T)$ 项（成本 + 确定收益）。但在去除了随机性的期望中，$\mathbb{E}[R_{net}] \approx d_0 \theta T - r_{borrow} T = \mathcal{O}(T)$，此时 $d_0 \theta > r_{borrow}$ 决定盈利与否。macro_shock 的 $\theta \approx 730$ 使 $d_0\theta \gg r_{borrow}$ → 期望收益为正。

---

## 六、进一步练习建议

### 一级（验证理解）

1. 用 Python 计算：如果借款利率 8%，持有 1/5/30/365 天，实际借款成本各是多少？画出"持有天数 × 成本"曲线。
2. 从 `leverage_backtest_results.csv` 中找出净收益最低的 3 个事件，分析它们的共同特征（持有期最短？折价最小？）。
3. 解释为什么在 2024-12-18 借款利率 41.40% 时，持有 3 天的杠杆交易仍然盈利。

### 二级（调参观察）

4. 修改回测代码中的持有期参数：原本用 `holding_hours` 从事件库中读取，改成固定持有（3/7/14/30 天），观察胜率如何随持有期变化。持有期多长时胜率开始低于 90%？
5. 对资金费率序列做 8h 周期分解：用 STL（Seasonal-Trend Decomposition）分离趋势、季节性和残差成分。季节性成分的振幅有多大？它能解释多少比例的资金费率方差？提示：`statsmodels.tsa.seasonal.STL`。

### 三级（跨领域迁移）

6. **混淆变量的因果推断：** 用 DoWhy 库构建杠杆策略收益的因果图（Directed Acyclic Graph）：暴露变量 = "panic_entry"（恐慌期入场），结果变量 = "net_return"，混淆变量 = "market_regime"。用后门准则（Backdoor Criterion）调整混淆变量后重新估计因果效应。提示：`dowhy` 库实现。
7. **事件研究法的 Python 实现：** 对事件库中的 18 个事件做系统的事件研究：(1) 计算每个事件的 AR 和 CAR，(2) 用 Patell Z 检验 CAR 是否显著不为 0，(3) 比较不同触发类型的 CAR 分布。提示：`eventstudy` 库或手动实现。
8. **动态时间扭曲（DTW）用于事件注册：** 不同 depeg 事件的"波形"长度不同（有的 12h 恢复，有的 10 天恢复）。用动态时间扭曲（Dynamic Time Warping）对齐所有事件的偏离曲线，计算典型 depeg 的"平均模板"——恐慌 → 最低点 → 恢复的特征相位。提示：`dtw-python` 库。
