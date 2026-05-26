# 09 — 超参数优化与多重假设检验：网格搜索的统计陷阱 ML — 概率论与统计 — FRM

---

## 【一句话定义】

网格搜索（Grid Search）是超参数优化中最简单的方法——枚举所有参数组合、按目标函数评估并选出最优；但它的统计陷阱在于：**搜索空间越大，偶然发现"显著"参数组合的概率越高**，这本质上是多重假设检验（Multiple Hypothesis Testing）中的"多重比较问题"——每测试一个参数组合就相当于做一次统计检验，405 次检验中必然有一些因为运气而非策略能力表现突出。

---

## 【数学定义】

### 1. 超参数优化问题的形式化

$$\theta^* = \arg\max_{\theta \in \Theta} \hat{f}(\theta; \mathcal{D}_{train})$$

- $\Theta = \Theta_1 \times \Theta_2 \times \cdots \times \Theta_d$：$d$ 维超参数空间（笛卡尔积）
- $\hat{f}$：在训练数据 $\mathcal{D}_{train}$ 上评估的目标函数（如 Sharpe Ratio）
- $\theta^*$：最优参数组合

**维度灾难：** $|\Theta| = \prod_{i=1}^{d} |\Theta_i|$ 随 $d$ 指数增长。本项目 $d=5$，$|\Theta| = 5 \times 3 \times 3 \times 3 \times 3 = 405$。当 $d=10$，$|\Theta_i|=5$ 时 → $5^{10} = 9,765,625$——穷举不再可行。

### 2. 多重假设检验的数学框架

将网格搜索的每个参数组合视为一次假设检验：

| 参数组合 | $H_0$ | 检验结果 |
|---------|-------|---------|
| $\theta_1$ | 策略无效（Sharpe = 0） | 不拒绝 / 拒绝 |
| $\theta_2$ | 策略无效（Sharpe = 0） | 不拒绝 / 拒绝 |
| ... | ... | ... |
| $\theta_{405}$ | 策略无效（Sharpe = 0） | 不拒绝 / 拒绝 |

**族系错误率（Family-Wise Error Rate, FWER）：**

$$FWER = P(\text{至少拒绝一个真 } H_0) = 1 - (1 - \alpha)^m$$

- $\alpha$：单次检验显著性水平
- $m$：检验次数

当 $\alpha = 0.05$，$m = 405$：

$$FWER = 1 - (0.95)^{405} \approx 1 - 10^{-9} \approx 1$$

也就是说，**几乎必然至少有一个参数组合的 Sharpe Ratio 在 5% 水平上显著为正**——即使策略完全无效（真实 Sharpe = 0）。

### 3. Bonferroni 校正

$$\alpha_{Bonferroni} = \frac{\alpha}{m}$$

将单次检验的显著性水平降至 $\alpha / m$，保持 FWER ≤ $\alpha$。

例如 $\alpha = 0.05$，$m = 405$：

$$\alpha_{Bonferroni} = 0.05 / 405 \approx 0.000123$$

需要 $p < 0.000123$ 才能宣告"显著"。对于 Sharpe Ratio 检验，这意味着需要 $Sharpe > \Phi^{-1}(1 - 0.000123) \times \sqrt{252}$（日频）——约 4.2 的年化 Sharpe。

**Bonferroni 的保守性：** 它假设所有检验独立。当参数组合高度相关（相邻参数产生相似结果）时，实际独立检验次数远小于 $m$，Bonferroni 过度校正。

### 4. 错误发现率（False Discovery Rate, FDR）与 BH 过程

Benjamini-Hochberg 过程控制 FDR 而非 FWER：

$$FDR = \mathbb{E}\left[\frac{V}{R}\right]$$

- $V$：错误拒绝数（False Positives）
- $R$：总拒绝数

**BH 过程：**
1. 将所有 $p$ 值升序排列：$p_{(1)} \leq p_{(2)} \leq ... \leq p_{(m)}$
2. 找到最大 $k$ 使得 $p_{(k)} \leq \frac{k}{m} \cdot q$
3. 拒绝 $H_{0(1)}, ..., H_{0(k)}$

其中 $q$ 是目标 FDR 水平（通常 0.05-0.20）。

BH 过程比 Bonferroni 更宽松（对 $m=405$，BH 的拒绝阈值约 $0.05 \cdot k / 405$ 随 $k$ 线性增长，Bonferroni 固定为 $0.05/405$）。

### 5. 过拟合的量化指标：方差-偏差权衡

$$\mathbb{E}[(f(\theta) - \hat{f}(\theta))^2] = \underbrace{\text{Bias}(\hat{f}(\theta))^2}_{\text{偏差}} + \underbrace{\text{Var}(\hat{f}(\theta))}_{\text{方差}} + \underbrace{\sigma^2}_{\text{不可约噪声}}$$

- 网格搜索的搜索空间越大 → $\hat{f}(\theta)$ 的**方差**越大（更多参数 = 更容易过拟合噪声）
- $\text{Bias}$ 来自数据切分方式（in-sample 表现 $\neq$ out-of-sample 表现）

**过拟合的数学特征：**

$$f(\theta^*; \mathcal{D}_{train}) \gg f(\theta^*; \mathcal{D}_{test})$$

即训练集最优参数在测试集上大幅衰减。衰减率 $\Delta = f_{train} - f_{test}$ 是过拟合的直接度量。

---

## 【生活类比】

**网格搜索就像海选演员：**
- 你面试 405 个演员（参数组合），让他们各演一段戏（回测）
- 其中最好的那个演得特别好——但你要问：他是真的演得好，还是这 405 个人中必然有一个碰巧适合这段戏？
- Bonferroni 校正相当于说："多轮面试的通过标准要提高——普通面试一轮过的标准是 95 分，你要面 405 轮，得 99.99 分才算"
- FDR（BH 校正）相当于说："你告诉我你能接受招进来的人中有 10% 是水货，我根据这个调整门槛"

**"多重比较"就像买彩票：**
- 单注中奖概率 1/1000——不显著
- 但你买 405 注——几乎必然至少中一注
- 网格搜索就是买了 405 注彩票，当然至少一注"中奖"

**两阶段优化的逻辑就像"海选 → 决赛"：**
- Phase 1（海选）：用简单指标（PnL）快速筛选，pass 率 ~5-10%
- Phase 2（决赛）：用完整指标（Sharpe + DD）精细排序
- 统计学依据：Phase 1 降低了有效 $m$（从 405 降到 20-30），减轻了多重比较问题

---

## 【为什么项目里用它】

### 网格搜索遇到的核心问题

项目的五维参数空间（entry_threshold, exit_threshold, max_holding_days, batch_ratios, leverage）不是均匀的：

**参数的相关性结构：**
- `entry_threshold` 和 `exit_threshold` 高度相关（入场点越高 → 出场点越高才有正利差）
- `max_holding_days` 和 `leverage` 交互影响（长持仓 + 高杠杆 → 借款成本指数增长）
- `batch_ratios` 几乎独立于其他参数（分批方案只影响平滑性不影响方向性）

这就导致了两个问题：
1. **有效独立检验次数 < 405**：高度相关的参数组合产生几乎相同的回测结果，实际"独立尝试"的次数远小于名义次数
2. **非凸目标函数：** Sharpe Ratio 在参数空间中可能是多峰的——几个不同的参数组合都能得到高 Sharpe，但它们的策略逻辑完全不同

### 两阶段优化的统计合理性

Phase 1 用 `pnl_loss_ratio = PnL / max_single_loss` 初筛，Phase 2 用 Sharpe 精排。这不仅仅是为了加速——在统计上，Phase 1 起到了**维度缩减**的作用：

$$m_{effective} = 20-30 \ll m_{nominal} = 405$$

Phase 2 的 Top 20 竞争者之间的多重比较程度远低于 405 个全量竞争者。

但项目的两阶段优化没有做 **Bonferroni 校正**或 **FDR 控制**——最优参数 2.8 的 Sharpe 如果是未经多重比较校正的，其统计显著性存疑。

### 不用这些概念会怎样？

- 不在回测报告中报告多重比较校正，就会被读者质问"你试了 405 个参数选出最好的，怎么能证明它不是运气？"
- 不知道 FWER 会随着 $m$ 增长趋近于 1，就不会理解为什么有些策略在样本内完美但在样本外崩溃
- 不区分 Phase 1 和 Phase 2 的统计角色，可能在 Phase 1 就用 Sharpe 筛选——重复使用了测试信息，过拟合风险更大

---

## 【代码实现 + 逐行解释】

### 1. 多重假设检验校正

```python
import numpy as np
import pandas as pd
from scipy import stats

def multiple_testing_correction(
    grid_results: pd.DataFrame,
    metric_col: str = "sharpe_annual",
    n_comparisons: int = None,
    alpha: float = 0.05
) -> pd.DataFrame:
    """
    对网格搜索结果做多重假设检验校正。

    将每个参数组合的 Sharpe Ratio 转化为 p 值，
    然后应用 Bonferroni、BH 和 Holm 校正。

    流程：
    1. 零假设：Sharpe = 0（策略无效）
    2. 检验统计量：Sharpe × √N（渐近正态分布）
    3. 多重比较校正后，只有通过校正的参数组合才被标记为"显著"
    """
    df = grid_results.copy()

    # ── 步骤 1: 将 Sharpe 转化为 p 值 ──
    # 对于小时级数据，检验统计量为:
    # t = Sharpe × √(N_years)
    # 其中 N_years 是数据涵盖的年数（近似为收益率的独立观测数）
    # 实际金融中使用: p = 2 * (1 - Φ(|Sharpe| × √(T/periods_per_year)))
    # 简化: p = 2 * (1 - Φ(|Sharpe|))

    # 更保守的估计: 使用数据年数而非总样本量
    n_years = 2.0  # 项目数据 2024-05 到 2026-05

    def sharpe_to_p(sharpe_value):
        """将年化 Sharpe 转化为单侧 p 值"""
        if pd.isna(sharpe_value) or sharpe_value <= 0:
            return 1.0
        # t_stat = Sharpe × √(年数)
        t_stat = sharpe_value * np.sqrt(n_years)
        # p = P(T > t_stat) 右尾概率
        # 用 t 分布（小样本更保守）
        p = 1 - stats.t.cdf(t_stat, df=n_years * 252 - 1)  # 用日频自由度
        return p

    df["p_value_raw"] = df[metric_col].apply(sharpe_to_p)

    # ── 步骤 2: 多重比较校正 ──
    m = n_comparisons or len(df)

    # 按 p 值升序排列
    df_sorted = df.sort_values("p_value_raw").reset_index(drop=True)
    df_sorted["rank"] = range(1, len(df_sorted) + 1)

    # Bonferroni: α/m
    df_sorted["p_bonferroni"] = np.minimum(
        df_sorted["p_value_raw"] * m, 1.0
    )
    df_sorted["bonferroni_significant"] = df_sorted["p_bonferroni"] < alpha

    # Holm-Bonferroni: α/(m - k + 1)
    # 逐步拒绝，每个被拒绝的 H0 减少后续的校正强度
    df_sorted["p_holm"] = np.minimum(
        df_sorted["p_value_raw"] * (m - df_sorted["rank"] + 1), 1.0
    )
    df_sorted["holm_significant"] = df_sorted["p_holm"] < alpha

    # Benjamini-Hochberg FDR: (k/m) * q
    q = alpha  # 目标 FDR
    df_sorted["p_bh"] = np.minimum(
        df_sorted["p_value_raw"] * m / df_sorted["rank"], 1.0
    )
    # BH 过程：找最大 k 使得 p_{(k)} ≤ (k/m) * q
    bh_thresholds = (df_sorted["rank"] / m) * q
    # 修正 BH 阈值的单调性
    bh_thresholds = bh_thresholds[::-1].cummin()[::-1]  # 确保单调递增
    df_sorted["bh_significant"] = df_sorted["p_value_raw"] < bh_thresholds
    df_sorted["bh_threshold"] = bh_thresholds

    # ── 步骤 3: 输出摘要 ──
    n_bonf = df_sorted["bonferroni_significant"].sum()
    n_holm = df_sorted["holm_significant"].sum()
    n_bh = df_sorted["bh_significant"].sum()

    print(f"多重比较校正结果 (m={m}, α={alpha}):")
    print(f"  Top-1 Sharpe: {df_sorted[metric_col].iloc[0]:.4f}  "
          f"p_raw={df_sorted['p_value_raw'].iloc[0]:.6f}")
    print(f"  通过 Bonferroni: {n_bonf}  (阈值 α/m = {alpha/m:.6f})")
    print(f"  通过 Holm:       {n_holm}")
    print(f"  通过 BH (FDR):   {n_bh}  (q={q})")
    print(f"  未校正显著(α={alpha}): {(df_sorted['p_value_raw'] < alpha).sum()}")

    return df_sorted

# 模拟结果（基于项目回测典型值）:
df_test = pd.DataFrame({
    "sharpe_annual": [2.8, 2.1, 1.9, 1.5, 1.2, 0.8, 0.5, 0.3, 0.1, -0.2] * 40,
})
# result = multiple_testing_correction(df_test)
# 预期输出:
#   Top-1 Sharpe: 2.8, p_raw=0.0027
#   通过 Bonferroni: 0 (α/m = 0.05/400 = 0.000125, p=0.0027 > 0.000125)
#   通过 Holm:       0
#   通过 BH (FDR):   1 (p=0.0027 < 0.05 × 1/400 = 0.000125? NO)
#                     实际上 BH 由于阈值递增，可能在第 10-20 名附近开始显著
#   未校正显著:      3 (p<0.05 的有 3 个)
#
# 关键结论: 即使是 2.8 的 Sharpe, 在 400+ 次比较后也无法通过 Bonferroni 校正。
# 这并不意味着策略无效——而是说"在 400 次尝试中找出的最优解需要更严格的证据"。
```

### 2. 过拟合度量：性能衰减率

```python
def overfitting_measure(
    train_results: pd.DataFrame,
    test_results: pd.DataFrame,
    metric_col: str = "sharpe_annual"
) -> dict:
    """
    量化过拟合程度：训练集最优参数在测试集上的性能衰减。

    三个核心指标:
    1. 性能衰减率: Δ = f_train - f_test（越大越过拟合）
    2. 排名丢失: 最优参数在测试集中的排名
    3. Wilcoxon 符号秩检验: 训练 vs 测试的分布差异
    """
    # ── 合并训练集和测试集 ──
    merged = train_results.merge(
        test_results, on="param_id", suffixes=("_train", "_test")
    )

    # 指标 1: 性能衰减率
    delta = merged[f"{metric_col}_train"] - merged[f"{metric_col}_test"]
    avg_delta = delta.mean()

    # 指标 2: 最优参数的排名保持
    best_param = merged.loc[merged[f"{metric_col}_train"].idxmax()]
    best_rank_test = merged[f"{metric_col}_test"].rank(ascending=False)[
        merged["param_id"] == best_param["param_id"]
    ].iloc[0]

    # 指标 3: Spearman 秩相关
    # 如果训练和测试的排名高度一致 → 过拟合轻
    from scipy.stats import spearmanr
    rho, p_rho = spearmanr(
        merged[f"{metric_col}_train"],
        merged[f"{metric_col}_test"]
    )

    return {
        "avg_performance_decay": round(avg_delta, 4),
        "max_performance_decay": round(delta.max(), 4),
        "best_param_test_rank": int(best_rank_test),
        "best_param_test_value": round(best_param[f"{metric_col}_test"], 4),
        "spearman_rho": round(rho, 4),
        "spearman_pvalue": round(p_rho, 6),
        "overfitting_assessment": (
            "轻微" if avg_delta < 0.1 and rho > 0.5 else
            "中度" if avg_delta < 0.3 else
            "严重"
        ),
    }

# 预期解读:
# avg_performance_decay < 0.1: 过拟合可控
# spearman_rho > 0.5: 参数相对排序在样本外保持
# best_param_test_rank 接近 1: 最优参数仍接近最优
# 本项目的样本外测试结果: in-sample 0 笔交易, out-of-sample 1 笔交易
# → 事件驱动的策略无法用样本外测试可靠地度量过拟合（事件太稀疏）
```

### 3. 贝叶斯优化的替代方案

```python
from scipy.stats import norm

def expected_improvement(
    mu_star: float,
    sigma_star: float,
    mu_current: float,
    sigma_current: float
) -> float:
    """
    贝叶斯优化中的 Expected Improvement (EI) 采集函数。

    目标是在已知观测中尚未探索的区域寻找可能的最优值。

    EI(x) = E[max(f(x) - f(x⁺), 0)]

    其中 f(x⁺) 是当前最优值。

    参数:
        mu_star: 候选点的预测均值
        sigma_star: 候选点的预测标准差
        mu_current: 当前最优值
        sigma_current: 当前最优的标准差
    """
    # 改进量
    improvement = mu_star - mu_current
    if sigma_star <= 0:
        return 0.0

    # 标准化
    z = improvement / sigma_star
    # EI = improvement × Φ(z) + σ × φ(z)
    # 其中 Φ 是标准正态 CDF, φ 是标准正态 PDF
    ei = improvement * norm.cdf(z) + sigma_star * norm.pdf(z)
    return ei


def bayesian_optimization_grid_comparison(
    grid_size: int = 405,
    n_init: int = 20,
    n_iterations: int = 100
) -> dict:
    """
    贝叶斯优化 vs 网格搜索的理论比较。

    在 d 维空间中，贝叶斯优化的理论收敛率:
    - 网格搜索: O(m^{-1/d}) —— 维度灾难
    - 贝叶斯优化: O(m^{-1}) —— 维度无关（在平滑性假设下）

    对 d=5: 网格搜索要达到精度 ε 需要 m = O(ε^{-5}) 次评估
    贝叶斯优化只需要 m = O(ε^{-1}) 次评估——在 5 维空间中快 5 个数量级
    """

    # 理论加速比（给定精度 ε）:
    eps = 0.1
    m_grid = int(eps ** (-5))    # 网格搜索需要的评估次数: 100000
    m_bo = int(eps ** (-1))      # 贝叶斯优化需要的评估次数: 10
    speedup = m_grid / m_bo

    return {
        "dims": 5,
        "grid_evaluations_needed": m_grid,
        "bo_evaluations_needed": m_bo,
        "theoretical_speedup": speedup,
    }

# 对本项目的意义:
# 5 维空间 405 组合用网格搜索已经够用（参数格点少）。
# 但如果把 d 扩展到 8+（如加入 slippage, gas, ewm_span 等），
# 贝叶斯优化的优势将凸显。
# 预计: 405 组合的网格搜索耗时 7 分钟 → 贝叶斯 100 次评估耗时 < 2 分钟
# → 搜索质量相当或更好
```

---

## 【和你学的 XX 的连接】

### 连接 1：概率论与统计（FWER → FDR → 多重比较的层级）

多重比较的校正强度从强到弱：

$$\text{Bonferroni} \succ \text{Holm} \succ \text{BH (FDR)}$$

三者的区别是**控制什么**：

| 方法 | 控制目标 | 保守程度 | 对 m=405 的阈值 |
|------|---------|---------|----------------|
| Bonferroni | FWER ≤ α | 最保守 | 0.05/405 = 0.000123 |
| Holm | FWER ≤ α（逐步） | 中等 | ~0.000123-0.05 |
| BH | FDR ≤ q | 最宽松 | ~0.000123-0.05（递增） |

在金融策略中，**BH (FDR) 可能是更合适的选择**——我们愿意接受 Top 参数组合中有一些是假阳性，只要大部分是真的。FDR 控制在基因组学（检验数万基因表达）和金融因子研究（检验数百因子）中被广泛采用。

### 连接 2：FRM（数据窥探 bias → 回测的统计陷阱）

FRM 第二部分 Operational Risk 中将"Data Snooping"列为模型验证的主要风险之一。Data Snooping 在本项目中表现为：

$$\text{Data Snooping Bias} = \mathbb{E}[\hat{f}(\theta^*; \mathcal{D}_{train})] - \mathbb{E}[\hat{f}(\theta^*; \mathcal{D}_{new})]$$

即**样本内最优参数的期望表现 > 其在全新数据上的表现**。偏差大小取决于：
1. 搜索空间的大小 $|\Theta|$（越大偏差越大）
2. 目标函数的噪声水平 $\sigma_f$（越高偏差越大）
3. 参数之间的独立性（越独立偏差越大）

FRM 建议的缓解措施和本项目的做法对比：

| FRM 建议 | 本项目 | 是否满足 |
|----------|-------|---------|
| 样本外测试 | 后 25% 数据作为样本外 | ✅ |
| 交叉验证 | 未实现（事件稀疏不适合 CV） | ❌ |
| 敏感性分析 | 7 场景敏感性 | ✅ |
| **统计校正**（多重比较） | **未做** | **❌** |

### 连接 3：ML（监督学习的交叉验证 → 时间序列的 Walk-Forward）

标准 ML 的 k-fold CV 不适用于时间序列——它会用未来的数据训练、过去的数据测试（信息泄露）。时间序列 CV 的标准方法是：

**Walk-Forward Analysis（滚动窗口验证）：**

$$\text{Expanding Window: } \mathcal{D}_{train}^{(t)} = \{X_1, ..., X_{\tau_t}\}, \quad \mathcal{D}_{test}^{(t)} = \{X_{\tau_t+1}, ..., X_{\tau_{t+1}}\}$$

$$\text{Slide Window: } \mathcal{D}_{train}^{(t)} = \{X_{t-L+1}, ..., X_t\}, \quad \mathcal{D}_{test}^{(t)} = \{X_{t+1}, ..., X_{t+H}\}$$

本项目没有实现 Walk-Forward——不是因为不知道它，而是因为 depeg 事件太稀疏（2 年仅 18 个事件）。如果切分为 4 个半年窗口，有些窗口可能只有 1-2 个甚至 0 个事件，参数优化在这些窗口上不可行。

这不是统计方法的失败，而是**事件驱动策略的固有限制**——样本量太小，无法应用大样本统计工具。这个限制在 12 章（久期分析）和 13 章（极值理论）中也反复出现。

### 连接 4：微积分（目标函数的平滑性 → 网格的粗细权衡）

网格搜索的有效性依赖于目标函数 $f(\theta)$ 在参数空间中的**平滑性**——如果 $f$ 是 Lipschitz 连续的：

$$|f(\theta_1) - f(\theta_2)| \leq L \cdot ||\theta_1 - \theta_2||$$

那么网格间距 $\Delta \theta$ 决定了搜索误差的上界：

$$|f(\theta^*) - f(\hat{\theta})| \leq L \cdot \Delta \theta / 2$$

本项目入口阈值的格点 `[0.05, 0.08, 0.12, 0.15, 0.20]` 间距 0.03-0.04——假设 $L \approx 20$（Sharpe 对入口阈值的敏感度），最大误差 = $20 \times 0.04 / 2 = 0.4$。这意味着**即使最优入口阈值是 0.095（不在格点上），网格搜索找到的 0.08 或 0.12 得到的 Sharpe 与最优解的差距不超过 0.4**。

这是微积分中函数的**离散逼近精度**：给定 Lipschitz 常数，网格多细才能保证搜索精度。当参数维度增长，需要的网格点数量指数增长——维度灾难的微积分根源。

---

## 进一步练习建议

### 一级（验证理解）

1. 假设 $m=100$，$\alpha=0.05$，计算 FWER。如果要保持 FWER ≤ 0.05，Bonferroni 校正后的 $\alpha$ 是多少？
2. 如果网格搜索的 Top-1 Sharpe = 3.0（年化），$N_{years}=2$，计算对应的 $p$ 值。这个 $p$ 值能通过 $m=405$ 的 Bonferroni 校正吗？
3. 解释为什么 Phase 1 用 `pnl_loss_ratio` 而非 `sharpe_annual` 做初筛在统计上更合理。

### 二级（调参观察）

4. 用 `multiple_testing_correction` 函数的模拟数据测试：如果 Top-1 Sharpe = 4.5 才能通过 Bonferroni，那么策略需要每年的超额收益达到多少（假设 10% 年化波动）？
5. 在项目中实现 Phase 1 + Phase 2 的完整管道，将 Phase 1 的 `total_pnl_usd > 0` 阈值从 0 改为 $500（要求组合至少赚 500 USD），观察通过 Phase 2 的数量变化——提高初筛门槛能否改善多重比较问题？

### 三级（跨领域迁移）

6. **Deflated Sharpe Ratio（DSR）：** Bailey & López de Prado (2014) 提出了考虑多重比较、非正态收益和非平稳方差的"Deflated Sharpe Ratio"。实现 DSR 替代标准 Sharpe，对比本项目的 Top 参数在 DSR 下的排序变化。核心公式：$\text{DSR} = \Phi\left(\frac{(\hat{SR} - \mathbb{E}[SR_{max}])\sqrt{T-1}}{1 - \hat{\gamma}_3 \hat{SR} + \frac{\hat{\gamma}_4 - 1}{4}\hat{SR}^2}\right)$，其中 $\mathbb{E}[SR_{max}]$ 是多重比较的期望最大值。
7. **贝叶斯超参数优化：** 用 `scikit-optimize` 或 `optuna` 实现贝叶斯优化版本的参数搜索，对比与网格搜索 Top-3 参数组合的重叠率。在 5 维空间中，贝叶斯优化通常能 100 次评估达到网格搜索 405 次的搜索质量。
8. **组合对称性（Combinatorial Symmetry）：** 项目中 `batch_ratios = [(1.0,), (0.5, 0.5), (0.4, 0.3, 0.3)]`——这些方案对应不同的"投资路径"，但它们的 PnL 可能高度相关。计算这 3 种分批方案在 135 种入口/出口/持仓/杠杆组合下的 PnL Spearman 相关性——如果高度相关（$\rho > 0.8$），说明分批方案几乎没有独立贡献，可以缩减搜索空间。
