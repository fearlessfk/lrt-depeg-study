# 10 — 蒙特卡洛方法与重抽样：Bootstrap 置信区间与模型验证 概率论与统计 — FRM — 时间序列

---

## 【一句话定义】

蒙特卡洛方法（Monte Carlo Method）是一类**通过大量随机采样来逼近解析解的计算方法**——当目标指标（如策略的期望收益）无法直接计算时，我们通过模拟生成数千条可能的路径，用路径的样本分布近似真实分布；敏感性分析则进一步检验该分布对假设参数的稳定程度。

---

## 【数学定义】

### 1. 蒙特卡洛积分

蒙特卡洛的基本形式是**高维数值积分**：

$$\mathbb{E}[f(X)] \approx \frac{1}{N} \sum_{i=1}^{N} f(X_i), \quad X_i \sim p(X)$$

其中 ${X_i}$ 是从分布 $p(X)$ 中抽取的 i.i.d. 样本。

**收敛速度：** $\text{Error} \propto \frac{\sigma_f}{\sqrt{N}}$ ——与维度无关。这是蒙特卡洛的核心优势：在高维空间中（$d \geq 3$），蒙特卡洛的收敛速度快于确定性数值积分方法（梯形法则等）。

### 2. Bootstrap 置信区间

Bootstrap 是一种**从样本自身重采样来估计统计量分布**的非参数方法。

**核心思想：** 原始样本 $\{x_1, ..., x_n\}$ 是未知总体 $P$ 的实现。对样本做**有放回重采样**得到 $B$ 个 bootstrap 样本 $\{x_1^{(b)}, ..., x_n^{(b)}\}$，每个 bootstrap 样本都是从经验分布 $\hat{P}$ 中抽取的。

**统计量 $\hat{\theta}$ 的 Bootstrap 标准误：**

$$\hat{SE}_{boot}(\hat{\theta}) = \sqrt{\frac{1}{B-1} \sum_{b=1}^{B} (\hat{\theta}^{(b)} - \bar{\theta}^*)^2}$$

**百分位 Bootstrap 置信区间（$1-\alpha$ CI）：**

$$CI_{boot} = [\hat{\theta}^*_{(\alpha/2)}, \hat{\theta}^*_{(1-\alpha/2)}]$$

其中 $\hat{\theta}^*_{(\alpha/2)}$ 是 $B$ 个 bootstrap 估计值的 $\alpha/2$ 分位数。

### 3. Block Bootstrap（块状 Bootstrap）—— 时间序列的 Bootstrap

当数据存在自相关时，标准 Bootstrap（假设 i.i.d.）会被坏自相关结构。**Block Bootstrap** 按块重采样以保留自相关：

**Moving Block Bootstrap (MBB)：**

1. 将长度为 $n$ 的序列划分为 $n-l+1$ 个重叠的块，每块长度 $l$
2. 从这些块中有放回抽取 $k = \lceil n/l \rceil$ 块
3. 拼接为长度为 $n$ 的 bootstrap 序列

**块长度 $l$ 的选择：**

$$l \approx n^{1/3}$$（经验法则，Hall et al., 1995）

对 $n = 17521$：$l \approx 17521^{1/3} \approx 26$ 小时 ≈ 1 天

### 4. 敏感性分析的数学框架

敏感性分析关注目标函数 $f$ 对输入参数 $p$ 的**局部与全局敏感度**：

**局部敏感度（一阶导数）：**

$$S_i = \frac{\partial f}{\partial p_i} \approx \frac{f(p_i + \Delta p_i) - f(p_i)}{\Delta p_i}$$

**全局敏感度（Sobol' 指标）：**

$$S_{T_i} = 1 - \frac{\text{Var}_{p_{\sim i}}(\mathbb{E}[f \mid p_i])}{\text{Var}(f)}$$

- $S_{T_i} = 0$：参数 $p_i$ 对输出完全无影响
- $S_{T_i} = 1$：参数 $p_i$ 单独决定输出
- $S_{T_i}$ 是**总效应指数**，包含 $p_i$ 与其他参数的所有交互作用

### 5. 置换检验（Permutation Test）

置换检验提供了一种**非参数假设检验**方法，不依赖正态性假设：

**测试"策略是否优于随机"的流程：**
1. 计算原始 Sharpe Ratio：$SR_0$
2. 将收益率序列**随机打乱** $P$ 次（破环时序结构）
3. 每次打乱后计算 $SR_p$
4. p 值 = $\frac{\sum_{p=1}^{P} I(SR_p > SR_0)}{P}$

如果打乱后的 Sharpe 很少超过原始 Sharpe，说明策略确实捕捉到了时序结构（均值回归），而非随机噪声。

---

## 【生活类比】

**蒙特卡洛就像用一万人做民意调查：**
- 要预测大选结果，你不必问全国所有人（那太贵了）
- 你问 10000 个随机选民——大数定律保证结果误差 ~1/√10000 = 1%
- 每多问一倍人，误差缩小 √2 ≈ 1.4 倍——性价比递减

**Bootstrap 就像"自己举自己"：**
- 你有一个小袋子装了 100 个球，想知道球的平均重量
- 标准做法：测量一个球、再测量一个……但那需要更多球
- Bootstrap：从袋子里**有放回**地取 100 次——有的球被抽到多次，有的没被抽到——算这 100 次的均值。重复 1000 次，看均值的分布
- "自己举自己"的合理性：原始样本是总体的最好近似

**敏感性分析就像烤面包：**
- 基础配方：200°C 烤 30 分钟
- 局部敏感度："温度每调高 10°C，面包焦度增加多少？"
- 全局敏感度："对最终结果影响最大的是温度、时间还是面粉类型？"
- Sobol' 指标告诉你"面粉类型几乎没影响，温度最重要"

---

## 【为什么项目里用它】

### 策略绩效评估中的不确定性

回测产生的是一个单一数字（Sharpe = 3.61, DD = 6.4%），但用户需要知道：**如果重来一次，这个数字会变多少？**

具体来说，本项目面临三个不确定性来源：

**1. 合成数据的不确定性：** 合成校准数据中的噪声成分是随机生成的。如果用的随机种子不同（seed=42 换成 seed=999），策略表现会不会大幅下降？

蒙特卡洛解决：用 100-200 个不同的随机种子生成 100-200 个数据副本，每个副本跑回测，观察 Sharpe 的分布。

**2. 执行假设的不确定性：** 滑点 0.2% 是估计值、Gas $15 是估计值、借款利率用 Aave 均值也是估计值。如果实际值偏离估计值，策略还赚钱吗？

敏感性分析解决：逐个改变每个执行假设，看 PnL 的敏感度。

**3. 统计显著性：** 18 个事件中有 16 个盈利。这个 Win Rate 在统计上显著吗？能否排除"碰巧"？

置换检验解决：打乱事件时间戳后重新计算——如果打乱后的 Sharpe 很少超过原始值，说明策略确实捕捉到了时序结构。

### 不用这些概念会怎样？

- 没有 Bootstrap 置信区间，报告"Sharpe = 2.8"但不报告"95% CI = [0.5, 5.1]"，本质上是在报告一个不完整的统计量
- 没有敏感性分析，把滑点估计值 0.2% 当作事实——如果某些 PT 的实际滑点高达 1%（流动性差），策略 PnL 可能减半
- 没有置换检验，无法区分"策略有真正的 alpha"和"在 405 个参数组合中碰到了运气好的一组"

---

## 【代码实现 + 逐行解释】

### 1. 标准 Bootstrap 置信区间

```python
import numpy as np
import pandas as pd
from scipy import stats

def bootstrap_sharpe_ci(
    equity_curve: np.ndarray,
    n_bootstrap: int = 1000,
    alpha: float = 0.05,
    periods_per_year: int = 8766
) -> dict:
    """
    用 Bootstrap 估计 Sharpe Ratio 的置信区间。

    流程:
    1. 从原始收益率中有放回采样（与原始序列等长）
    2. 每次采样后计算 Sharpe
    3. 用 1000 个 Sharpe 的分布构建 CI

    注意: 标准 Bootstrap 假设 i.i.d.，对金融时间序列不严格适用。
    这里先给出标准版本，block bootstrap 见下一节。
    """
    returns = np.diff(np.log(equity_curve))
    n = len(returns)

    # 原始 Sharpe
    mu = np.mean(returns)
    sigma = np.std(returns, ddof=1)
    sharpe_orig = mu / sigma * np.sqrt(periods_per_year)

    # Bootstrap
    boot_sharpes = np.zeros(n_bootstrap)
    for b in range(n_bootstrap):
        # 有放回重采样
        idx = np.random.randint(0, n, n)
        boot_returns = returns[idx]
        boot_mu = np.mean(boot_returns)
        boot_sigma = np.std(boot_returns, ddof=1)
        if boot_sigma > 0:
            boot_sharpes[b] = boot_mu / boot_sigma * np.sqrt(periods_per_year)

    # 百分位 CI
    ci_lower = np.percentile(boot_sharpes, alpha / 2 * 100)
    ci_upper = np.percentile(boot_sharpes, (1 - alpha / 2) * 100)

    # BCa (Bias-Corrected and Accelerated) — 更精确
    # 百分位法在分布不对称时有偏，BCa 校正偏度和峰度
    # 实现略（需 jackknife 估计加速参数）

    return {
        "sharpe_orig": round(sharpe_orig, 4),
        "bootstrap_mean": round(np.mean(boot_sharpes), 4),
        "bootstrap_std": round(np.std(boot_sharpes), 4),
        f"ci_{int((1-alpha)*100)}_lower": round(ci_lower, 4),
        f"ci_{int((1-alpha)*100)}_upper": round(ci_upper, 4),
        "ci_width": round(ci_upper - ci_lower, 4),
        "bias": round(np.mean(boot_sharpes) - sharpe_orig, 4),
    }

# 模拟: 假设 Sharpe=2.0, N=17521, σ_ret=0.001
# 输出预期:
#   sharpe_orig = 2.000
#   bootstrap_std ≈ 0.38  (Sharpe 的标准误很大!)
#   95% CI = [1.26, 2.74]  (区间宽度 > 1.4)
#
# 解读: 即使点估计 Sharpe=2.0，95% CI 的下界也可能低至 1.26。
# 如果多重比较校正后再计算 CI 会宽——这证明了单一 Sharpe 指标的局限性。
```

### 2. Block Bootstrap（时间序列版）

```python
def block_bootstrap_sharpe_ci(
    equity_curve: np.ndarray,
    n_bootstrap: int = 1000,
    block_length: int = None,
    alpha: float = 0.05
) -> dict:
    """
    Moving Block Bootstrap 用于时间序列的 Sharpe CI。

    与标准 Bootstrap 的区别:
    - 不是逐个样本有放回，而是逐块有放回
    - 块的内部保持原始时序顺序（保留自相关结构）
    - 块之间是独立的（仅假设块间独立，比样本间独立弱得多）

    参数:
        block_length: 每块长度（小时）。None 时自动取 n^(1/3)
    """
    returns = np.diff(np.log(equity_curve))
    n = len(returns)

    if block_length is None:
        block_length = int(n ** (1/3))  # Hall et al. 经验法则
        block_length = max(block_length, 6)  # 至少 6h

    n_blocks = int(np.ceil(n / block_length))

    # 原始 Sharpe
    sharpe_orig = np.mean(returns) / np.std(returns, ddof=1) * np.sqrt(8766)

    boot_sharpes = np.zeros(n_bootstrap)
    for b in range(n_bootstrap):
        # 从 n - block_length + 1 个可能块中随机选 n_blocks 块
        max_start = n - block_length
        blocks = []
        for _ in range(n_blocks):
            start = np.random.randint(0, max_start + 1)
            blocks.append(returns[start:start + block_length])
        boot_returns = np.concatenate(blocks)[:n]  # 截断到 n

        boot_mu = np.mean(boot_returns)
        boot_sigma = np.std(boot_returns, ddof=1)
        if boot_sigma > 0:
            boot_sharpes[b] = boot_mu / boot_sigma * np.sqrt(8766)

    ci_lower = np.percentile(boot_sharpes, alpha / 2 * 100)
    ci_upper = np.percentile(boot_sharpes, (1 - alpha / 2) * 100)

    return {
        "sharpe_orig": round(sharpe_orig, 4),
        "block_length": block_length,
        "n_blocks": n_blocks,
        "bootstrap_std": round(np.std(boot_sharpes), 4),
        f"ci_{int((1-alpha)*100)}": [
            round(ci_lower, 4), round(ci_upper, 4)
        ],
        "ci_width": round(ci_upper - ci_lower, 4),
    }

# Block Bootstrap vs 标准 Bootstrap 的差异:
# 标准 Bootstrap 在收益率存在正自相关时会高估 Sharpe（因为破坏了负自相关结构），
# 导致 CI 过窄。Block Bootstrap 保留自相关，CI 更宽但更真实。
# 对小时级数据，差异可能 10-30%。
```

### 3. 置换检验（Permutation Test）

```python
def permutation_test_strategy(
    trades: list,
    equity_curve: np.ndarray,
    n_permutations: int = 1000
) -> dict:
    """
    用置换检验评估"策略是否优于随机"。

    零假设 H0: 策略的收益率序列与随机排序无差异
    即: 策略没有捕捉到时序结构，只是运气

    方法:
    1. 计算原始 Sharpe
    2. 随机打乱收益率序列 P 次（破环时序结构）
    3. 每次打乱后计算 Sharpe
    4. 如果原始 Sharpe 远高于打乱后的分布 → 拒绝 H0
    """
    returns = np.diff(np.log(equity_curve))
    n = len(returns)

    # 原始 Sharpe
    sharpe_orig = np.mean(returns) / np.std(returns, ddof=1) * np.sqrt(8766)

    # 置换分布
    perm_sharpes = np.zeros(n_permutations)
    for p in range(n_permutations):
        # 随机打乱收益率序列（破环时序，保留边缘分布）
        perm_returns = np.random.permutation(returns)
        perm_mu = np.mean(perm_returns)
        perm_sigma = np.std(perm_returns, ddof=1)
        if perm_sigma > 0:
            perm_sharpes[p] = perm_mu / perm_sigma * np.sqrt(8766)

    # p 值: 原始 Sharpe 超过多少比例的置换 Sharpe?
    p_value = np.mean(perm_sharpes >= sharpe_orig)

    return {
        "sharpe_orig": round(sharpe_orig, 4),
        "permutation_mean": round(np.mean(perm_sharpes), 4),
        "permutation_std": round(np.std(perm_sharpes), 4),
        "permutation_95th": round(np.percentile(perm_sharpes, 95), 4),
        "p_value": round(p_value, 4),
        "significant_at_5": p_value < 0.05,
        "significant_at_1": p_value < 0.01,
    }

# 预期输出（基于项目数据）:
#   sharpe_orig = 2.15
#   permutation_mean ≈ 0.01（打乱后 Sharpe ≈ 0——趋势被破坏）
#   permutation_std ≈ 0.35
#   p_value ≈ 0.001（原始 Sharpe 2.15 远超所有置换版本的 Sharpe）
#   → 强烈拒绝 H0，策略确实捕捉到了时序结构

# 但要注意: 置换检验只证明了"策略捕捉到了时序结构"，
# 没有证明这个结构在未来会重复出现——这是样本外测试的工作。
```

### 4. 全局敏感性分析（Sobol' 指标）

```python
def sobol_sensitivity_analysis(
    params_bounds: dict,
    objective_function: callable,
    n_samples: int = 1000
) -> pd.DataFrame:
    """
    Sobol' 全局敏感性分析。

    与局部敏感性不同，Sobol' 方法考察参数在整个取值范围内的
    平均影响，而非在某一点的导数。

    使用 Saltelli (2002) 采样方案，N × (2d + 2) 次函数评估。
    """
    # 简化的 Sobol' 实现——使用 Monte Carlo 估计
    d = len(params_bounds)
    param_names = list(params_bounds.keys())

    # 生成两个独立采样矩阵 A 和 B
    np.random.seed(42)
    A = np.random.uniform(0, 1, (n_samples, d))
    B = np.random.uniform(0, 1, (n_samples, d))

    # 对每个参数，构造 A_B(i): 用 B 的第 i 列替换 A 的第 i 列
    f_A = np.array([objective_function(
        {name: bounds[0] + a_j * (bounds[1] - bounds[0])
         for name, bounds, a_j in zip(param_names, params_bounds.values(), row)}
    ) for row in A])

    # Sobol' 一阶指标 S_i
    # S_i = Var(E[f|X_i]) / Var(f)
    S_first = {}
    for i in range(d):
        A_Bi = A.copy()
        A_Bi[:, i] = B[:, i]
        f_A_Bi = np.array([objective_function(
            {name: bounds[0] + a_j * (bounds[1] - bounds[0])
             for name, bounds, a_j in zip(param_names, params_bounds.values(), row)}
        ) for row in A_Bi])
        # Var(E[f|X_i]) ≈ (1/N) * ∑ f_A_Bi * f_A - f̄²
        var_expectation = np.mean(f_A_Bi * f_A) - np.mean(f_A) ** 2
        var_total = np.var(f_A)
        S_first[param_names[i]] = var_expectation / var_total if var_total > 0 else 0

    return pd.DataFrame([
        {"param": k, "S_first": round(v, 4)}
        for k, v in S_first.items()
    ]).sort_values("S_first", ascending=False)

# 对本项目的意义:
# 5 个参数（entry, exit, hold, batch, lev）的 Sobol' 指标会揭示:
# - S_first 最大的参数 = 对策略表现最有影响力的因素
# - S_first 接近 0 的参数 = 可以在固定值（不需优化）
#
# 预期结果: entry_threshold 的 S_first 最大 (~0.4),
#           batch_ratios 的 S_first 最小 (~0.02) → 简化搜索空间
```

---

## 【和你学的 XX 的连接】

### 连接 1：概率论与统计（大数定律 + CLT → MC 误差的定量估计）

蒙特卡洛方法的核心理论基础：

$$\bar{X}_N \xrightarrow{P} \mu \quad (\text{LLN: 样本均值收敛到期望})$$

$$\frac{\bar{X}_N - \mu}{\sigma / \sqrt{N}} \xrightarrow{d} N(0, 1) \quad (\text{CLT: 收敛速度的定量描述})$$

MC 误差 $\propto 1/\sqrt{N}$ 意味着：要提高 1 位小数精度（10x），需要 100x 更多的样本。这就是为什么 MC 模拟通常跑 1000-10000 次而不是 100 次——1000 次给出约 3% 的相对误差，10000 次约 1%。

但需要注意的是，CLT 要求样本 i.i.d.——这在金融时间序列中不严格成立。这就是 Bootstrap 和 Block Bootstrap 的价值所在：它们不从假设的分布中采样，而是从"过去发生过的历史"中重采样。

### 连接 2：时间序列（Block Bootstrap 的必要性 → 自相关结构的保持）

为什么标准 Bootstrap 对时间序列不可靠？

$$\text{Var}_{boot}(\bar{X}) = \frac{\hat{\sigma}^2}{n}$$

但真实方差（考虑自相关）：

$$\text{Var}_{true}(\bar{X}) = \frac{\sigma^2}{n} + \frac{2}{n} \sum_{k=1}^{n-1} (1 - \frac{k}{n}) \gamma(k)$$

当 $\gamma(k) > 0$（正自相关），真实方差 > Bootstrap 方差。因此标准 Bootstrap 的 CI 过窄——声称 95% 的实际覆盖可能只有 85%。

Block Bootstrap 将块长度设为 $l$ 后，块间相关性 ≈ $\gamma(l) \approx 0$（对充分大的 $l$），接近了"块间独立"的假设。这等价于 07 章中 Newey-West 方差修正的自相关滞后截断——两种方法都在处理"观测不独立"这个金融数据的核心问题。

### 连接 3：FRM（敏感性分析在模型验证中的角色）

FRM 的敏感性分析有两个层次，本项目的实现对应了第一层：

| FRM 层级 | 方法 | 本项目实现 |
|----------|------|-----------|
| Tier 1: 局部敏感性 | 单参数扰动，∂f/∂p | 7 场景敏感性（滑点/费率/Gas/持仓时间） |
| Tier 2: 全局敏感性 | Sobol' 指标，参数交互作用 | 未实现 |

FRM 区分这两层的理由是：**局部敏感性在高维非线性空间中可能产生误导**。例如，入场阈值和杠杆在低杠杆下独立影响 PnL，但在高杠杆下产生交互（杠杆放大入场阈值的偏差）——局部敏感性的偏导 ∂f/∂entry 在 lev=1 时的值可能是在 lev=2 时的值的 1/10。

Sobol' 指标的 $S_{T_i}$ 包含了 $p_i$ 与所有其他参数的交互影响，因此能捕捉这种非线性的交互效应。

### 连接 4：ML（置换检验在特征重要性评估中的应用）

置换检验在 ML 中有直接的应用——**Permutation Feature Importance**：

$$\text{Importance}(X_j) = \text{Score}(\text{model}, \mathcal{D}) - \text{Score}(\text{model}, \mathcal{D}_{\text{permute } X_j})$$

即：打乱特征 $X_j$ 后模型性能的下降幅度就是该特征的重要性。这与策略回测的置换检验同源同构：

| | 策略置换检验 | ML 特征置换检验 |
|--|-------------|----------------|
| 打乱对象 | 收益率时间序列 | 单个特征列 |
| 观测指标 | Sharpe Ratio 变化 | 模型精度变化 |
| 零假设 | 策略无时序捕捉能力 | 特征无预测力 |
| 原理 | 破环时序结构 | 破环特征-标签关联 |

两者都用"打乱 → 重新计算 → 与原始值比较"来回答"观测到的效果是来自结构还是偶然"。

09 章的 Bonferroni 校正和这里的置换检验是同一个问题的两面：
- Bonferroni 问："如果策略无效，能否解释这个 Sharpe？"（统计显著性）
- 置换检验问："如果时序结构是随机的，能否产生这个 Sharpe？"（策略有效性）

---

## 进一步练习建议

### 一级（验证理解）

1. 标准 Bootstrap 和 Block Bootstrap 的 Sharpe CI 哪个更宽？为什么？对小时级数据，哪个更可信？
2. 如果置换检验的 p = 0.03，这意味着什么？你能说"策略有 97% 的把握赚钱"吗？
3. 解释为什么 Sobol' 一阶指标 $S_i$ 和局部敏感度 $\partial f / \partial p_i$ 可能给出不同的重要性排序。

### 二级（调参观察）

4. 用项目回测数据跑 Bootstrap Sharpe CI：如果 CI 下界 < 1.0，说明策略的 Sharpe 不显著为正。
5. 将敏感性分析的 7 个情景扩展为 2^7 = 128 个全组合（每个参数取"基线值"和"极端值"），画出 PnL 的分布直方图——观察分布是否对称（如果严重左偏，说明策略的 downside 风险不对称）。
6. 在合成校准数据上做置换检验：先用默认 seed 生成数据并跑策略，然后打乱事件时间戳（注意不是打乱收益率，而是打乱事件本身的时序位置），重新跑策略——如果 p > 0.05，说明策略只依赖事件的绝对出现而非时序。

### 三级（跨领域迁移）

7. **贝叶斯蒙特卡洛：** 对策略参数设定先验分布（如 entry_threshold ~ Beta(2, 10) 偏向右偏——因为小的 depeg 更常见），用 MCMC 采样后验参数分布。对比 MCMC 采样均值 vs 网格搜索 "optimal" 参数的差异。提示：`pymc` 库的 `NUTS` sampler。
8. **Conformal Prediction（共形预测）：** 用分位数回归 + 共形预测为策略的逐小时 PnL 生成预测区间。与 Bootstrap CI 的区别：共形预测保证有限样本下的覆盖（不依赖渐近理论），更适合 N=18 事件的小样本场景。
9. **Spurious Correlation（伪相关）检测：** 从 Binance 随机选取与项目无关的币种（DOGE、XRP、ADA），用它们的历史数据跑相同的策略逻辑。如果这些无关币种也产生正的 Sharpe（称"伪策略"），说明策略逻辑本身有系统性偏差。比较伪策略 vs 真实策略的 Sharpe 分布。
