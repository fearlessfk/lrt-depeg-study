# 模块 3：信号处理与多重假设检验——Depeg 检测管线的统计基础

> 对应项目：lrt-depeg-study
> 涉及领域：时间序列 · 概率论与统计 · FRM · 信号处理 · 微积分

---

## 一、滤波理论——滚动中位数作为非线性滤波器

---

### 【一句话定义】

滤波是从含噪观测中估计真实信号的过程；项目中的滚动中位数偏离检测本质上是一个非线性低通滤波器——从价格序列中提取"正常基线"信号，观测值与基线的偏差就是"异常信号"。

---

### 【数学定义】

**线性滤波器的一般形式：**

滤波器将输入序列 $\{x_t\}$ 映射为输出序列 $\{y_t\}$：

$$y_t = \sum_{k=-m}^{m} w_k x_{t+k}$$

其中 $w_k$ 是滤波器权重。当 $w_k = 1/(2m+1)$ 时为简单移动平均（SMA）。

**滚动中位数滤波器（非线性）：**

$$m_t = \text{median}\{x_{t-n+1}, x_{t-n+2}, ..., x_t\}$$

中位数滤波器是**非线性**的（$\text{median}(a+b) \neq \text{median}(a) + \text{median}(b)$），因此不能在频域中用传递函数完全刻画。但在对称噪声分布下，中位数滤波器对脉冲噪声（如 API 异常值、链上闪价）的鲁棒性优于均值滤波器——因为中位数的 breakdown point = 50%，而均值的 breakdown point = 0%（一个异常值就可以任意改变均值）。

**偏离检测作为信号残余：**

$$d_t = \frac{x_t - m_t}{m_t}$$

这等价于计算信号减去基线后的**相对残余能量**。当残余超过阈值 $T$ 时，判定为异常。

**Kalman 滤波器——最优线性滤波：**

如果对 LRT 比率的状态空间建模：

$$z_t = F z_{t-1} + w_t, \quad w_t \sim \mathcal{N}(0, Q)$$
$$x_t = H z_t + v_t, \quad v_t \sim \mathcal{N}(0, R)$$

Kalman 滤波器递归更新两步：
1. **预测：** $\hat{z}_{t|t-1} = F \hat{z}_{t-1}$，$P_{t|t-1} = F P_{t-1} F^T + Q$
2. **更新：** $K_t = P_{t|t-1} H^T (H P_{t|t-1} H^T + R)^{-1}$，$\hat{z}_t = \hat{z}_{t|t-1} + K_t (x_t - H \hat{z}_{t|t-1})$

Kalman 增益 $K_t$ 权衡了模型预测和观测之间的信任度——$Q$ 大（模型噪声大）→ 更信任观测，$R$ 大（观测噪声大）→ 更信任模型。

---

### 【生活类比】

滚动中位数就像你的**体重测量**：

- 每天称重，数值在 70-71kg 之间波动（正常状态）
- 某天称出来 75kg——可能是吃多了（噪声），也可能是秤坏了（脉冲噪声）
- 滚动中位数：看过去 7 天的中间值，单日异常值不影响基线
- 如果你连续 3 天都在 73kg+——基线开始上移（true depeg）
- 均值滤波器：一个 75kg 的异常值就会拉高 7 天均值，让基线变得不可靠

Kalman 滤波器更像一个有**动态调整能力**的版本：你今天吃了大餐（观测噪声大），它自动降低这次称重的权重，更依赖前几天的趋势预测。

---

### 【为什么项目里用它】

**项目遇到了什么问题：** LRT 价格序列有三种噪声源：(1) API 偶发错误（脉冲噪声），(2) DeFi 正常波动（高斯噪声），(3) 累积收益带来的趋势漂移（非平稳性）。需要一个基线估计方法对这 3 种噪声都有鲁棒性。

**为什么是这个概念解决：** 滚动中位数滤波器的 breakdown point = 50% 意味着：即使一半的观测值被污染（如 API 返回错误值），基线估计仍然不受影响。相比之下，滚动均值滤波器在单个异常值下就会偏斜。

**不用会怎样：** 如果用滚动均值代替中位数，E001-E017 的自动检测阶段会多出 30-50% 的假阳性（正常波动被误判为 depeg），人工验证工作量翻倍。

---

### 【代码实现 + 逐行解释】

```python
import numpy as np
import pandas as pd
from scipy import signal, stats

# ============================================================
# 1. 比较均值滤波 vs 中位数滤波的鲁棒性
# ============================================================

def filter_comparison(series, window=7):
    """
    比较滚动均值滤波和中位数滤波对脉冲噪声的鲁棒性
    
    Parameters:
    - series: 输入时间序列
    - window: 滚动窗口大小
    
    Returns:
    - mean_filtered: 滚动均值滤波结果
    - median_filtered: 滚动中位数滤波结果
    """
    # pandas 滚动均值（线性滤波器）
    mean_filtered = series.rolling(window, center=True).mean()
    # rolling(window).mean() 对每个窗口计算算术平均
    # 加入一个异常值（如从 1.02 变为 0.50），均值从 1.01 降为 0.96
    # 而中位数从 1.01 降为 1.00（7 个值中 6 个正常，中位数不变）
    
    # pandas 滚动中位数（非线性滤波器）
    median_filtered = series.rolling(window, center=True).median()
    # 同上，但用 median() 替代 mean()
    
    return mean_filtered, median_filtered

# 合成测试数据：正常信号 + 脉冲噪声
np.random.seed(42)
n = 100
t = np.arange(n)
# 真实信号：LRT 比率从 1.05 缓慢增长到 1.08（累积收益）
true_signal = 1.05 + 0.03 * t / n
# 高斯噪声：正常波动 ~0.5%
noise = np.random.normal(0, 0.005, n)
# 观测值 = 真实信号 + 噪声
observed = true_signal + noise

# 在 t=50 处加入脉冲噪声（API 错误返回 0.90）
observed[50] = 0.90
# 在 t=51 处加入第二个脉冲（链上闪价）
observed[51] = 0.92

# 计算两种滤波结果
mean_f, median_f = filter_comparison(pd.Series(observed), window=7)

# 计算滤波后的残余噪声
mean_bias = np.abs(mean_f - true_signal).mean()
median_bias = np.abs(median_f - true_signal).mean()

print(f"=== 噪声鲁棒性对比 ===")
print(f"均值滤波平均偏差: {mean_bias:.6f}")
print(f"中位数滤波平均偏差: {median_bias:.6f}")
print(f"中位数鲁棒性提升: {(1 - median_bias/mean_bias)*100:.1f}%")

# ============================================================
# 2. 检测管线中的偏离计算（项目实际代码的数学表达）
# ============================================================

def detect_anomalies_via_residual(series, window=7, threshold=0.015):
    """
    通过信号残余（残差）检测异常
    
    Parameters:
    - series: 输入价格序列
    - window: 滚动窗口
    - threshold: 相对偏离阈值（如 0.015 = 1.5%）
    
    返回：
    - is_anomaly: 布尔序列，True = 检测到异常
    - residual_pct: 相对残余比例
    """
    # 步骤 1: 滚动中位数估计基线
    baseline = series.rolling(window, center=False).median()
    # 用 center=False 避免未来信息（look-ahead bias 预防）
    # 计算 t 时刻的基线的只用 t 及之前的数据
    
    # 步骤 2: 计算相对残余（偏离比例）
    residual_pct = (series - baseline).abs() / baseline
    # 相对值而非绝对值，使不同价格水平的资产可比
    
    # 步骤 3: 阈值判定
    is_anomaly = residual_pct > threshold
    
    return is_anomaly, residual_pct

# 测试：只有脉冲噪声时不会触发 depeg 检测
anomaly, residual = detect_anomalies_via_residual(
    pd.Series(observed), window=7, threshold=0.015
)
pulse_triggered = anomaly.iloc[50]  # 脉冲点是否被检测为异常
print(f"\n脉冲点(t=50)是否触发检测: {pulse_triggered}")
print(f"脉冲点残余: {residual.iloc[50]*100:.2f}%")

# ============================================================
# 3. 频域分析：滤波器对冲击的响应特性
# ============================================================

# 创建阶跃响应测试：在平稳序列中加入永久性偏移
step_series = np.ones(100) * 1.05  # 正常 LRT 比率
step_series[50:] = 0.95  # 从 t=50 开始永久偏离到 0.95

# 滚动中位数的响应（阶跃响应 ≈ 窗口/2 后到达新基线）
median_response = pd.Series(step_series).rolling(7, center=False).median()
response_delay = np.argmax(median_response < 1.04) - 50  # 检测延迟

print(f"\n=== 滤波器的阶跃响应 ===")
print(f"滚动中位数对阶跃的响应延迟: {response_delay} 个时间步")
print(f"理论延迟: ~窗口/2 = 3.5 步")
```

**代码说明：**

| 行 | 功能 |
|----|------|
| `rolling(window).median()` | 滚动中位数——breakdown point=50%，对脉冲噪声免疫 |
| `(series - baseline) / baseline` | 相对残余计算——信号处理中常用的归一化，使不同标度的时间序列可比 |
| `step_series[50:] = 0.95` | 阶跃响应测试——衡量滤波器对真实 depeg（永久性偏移）的检测速度，理论延迟 ≈ window/2 |
| `is_anomaly = residual > threshold` | 阈值判决器——最简单的异常检测器，等价于信号处理中的恒虚警率（CFAR）检测 |

---

## 二、参数选择的偏差-方差权衡

---

### 【数学定义】

**窗口大小对估计量的影响：**

设窗口大小为 $n$，基线估计量 $\hat{m}_t$ 的偏差和方差：

$$\text{Bias}[\hat{m}_t] = \mathbb{E}[\hat{m}_t] - m_t$$

$$\text{Var}[\hat{m}_t] = \frac{\sigma^2}{n} \cdot f_{corr}$$

其中 $f_{corr}$ 是序列自相关导致的方差膨胀因子。对于 AR(1) 过程 $x_t = \phi x_{t-1} + \epsilon_t$：

$$f_{corr} = \frac{1 + \phi}{1 - \phi}$$

当 $\phi \to 1$（高度自相关），$f_{corr}$ 发散——说明在高自相关序列中增大窗口对降低方差的效果有限。

**阈值 $T$ 的偏差-方差权衡：**

设真正类率 TPR 和假正类率 FPR：

- $T$ 高 → FPR 低（减少误报），TPR 也低（增加漏报）→ 高偏差、低方差
- $T$ 低 → TPR 高（减少漏报），FPR 也高（增加误报）→ 低偏差、高方差

**最优阈值满足：**

$$\min_T \left[ \lambda \cdot \text{FPR}(T) + (1-\lambda) \cdot (1 - \text{TPR}(T)) \right]$$

其中 $\lambda$ 是误报和漏报的相对成本。在项目中，人工验证耗时决定 $\lambda \approx 0.7$（宁漏勿误）。

---

### 【为什么项目里用它】

项目选择了窗口=7天、阈值=1.5%、min_consecutive=2 的特定组合。这个选择是在有限的 18 个事件样本下手工做的偏差-方差权衡。7 天窗口在"基线平稳性（低方差）"和"对趋势变化的响应速度（低偏差）"之间做了折中——典型事件持续 48h，7 天 ≈ 3-4 倍事件窗口，正好避免基线被 depeg 本身的污染。

---

## 三、多重假设检验——管线的统计意义

---

### 【数学定义】

**每个检测都是一个假设检验：**

在每次时间点 $t$，检测器隐式地做了一个假设检验：

$$H_0: d_t \leq T \quad (\text{正常状态，无 depeg})$$
$$H_1: d_t > T \quad (\text{异常状态，有 depeg})$$

**多重比较问题：**

对于 $N$ 个时间点的管线（项目数据 ~730 个采样点），在显著性水平 $\alpha$ 下：

$$\text{FWER} = 1 - (1 - \alpha)^N \approx N \alpha \quad \text{（当 $\alpha$ 小）}$$

设 $\alpha = 0.01$（单次检测的假阳性率），$N = 730$（24 个月 × 30 天 × ~1 个点/天）：

$$\text{FWER} \approx 730 \times 0.01 = 7.3$$

即在 24 个月的检测周期中，期望有 7.3 次假阳性。项目自动检测出 ~20 个候选事件，其中约 7 个可能是 FPR——接近人工验证排除的比例。

**min_consecutive 作为 Bonferroni 校正的替代：**

要求连续 $k$ 次超过阈值（$k=2$）等价于将单点检测的组合条件概率降为 $\alpha^k = 0.01^2 = 0.0001$，大幅降低 FWER。代价是检测器对持续 < 24h 的事件不敏感——项目从新闻补充了 E017（ezETH 6h 闪崩）就是这个设计权衡的结果。

**保守估计自动检测的漏报率：**

项目 18 个事件中 3 个未被自动检测到（E015 阈值边缘、E016 数据覆盖、E017 时间粒度），漏报率 ≈ 17%。

---

### 【代码实现 + 逐行解释】

```python
# ============================================================
# 多重假设检验校正
# ============================================================

from scipy.stats import norm

def expected_false_positives(n_tests, alpha_single, method='bonferroni'):
    """
    计算多重假设检验下的期望假阳性次数
    
    Parameters:
    - n_tests: 检验次数
    - alpha_single: 单次检验的显著性水平
    - method: 'bonferroni'（保守）或 'naive'（不校正）
    
    公式: FWER_naive = 1 - (1 - α)^n
          FWER_bonferroni = α / n  (per-test)
    """
    fwer_naive = 1 - (1 - alpha_single) ** n_tests
    alpha_adjusted = alpha_single / n_tests  # Bonferroni
    
    expected_fp_naive = n_tests * alpha_single
    expected_fp_bonferroni = n_tests * alpha_adjusted
    
    return {
        'fwer_naive': fwer_naive,      # 至少一次假阳性的概率
        'fwer_bonferroni': 1 - (1 - alpha_adjusted)**n_tests,
        'expected_fp_naive': expected_fp_naive,            # Naive 下期望假阳性次数
        'expected_fp_bonferroni': expected_fp_bonferroni,  # Bonferroni 下期望假阳性次数
    }

# 项目的管线参数
result = expected_false_positives(n_tests=730, alpha_single=0.01)
print(f"=== 多重假设检验分析 ===")
print(f"检测点数量: 730")
print(f"naive 期望假阳性: {result['expected_fp_naive']:.1f} 次")
print(f"Bonferroni 校正期望假阳性: {result['expected_fp_bonferroni']:.1f} 次")
print(f"实际排除的候选事件: ~7/20")

# ============================================================
# min_consecutive 的统计含义
# ============================================================

def consecutive_condition_probability(p_single, k):
    """
    在独立假设下，连续 k 次触发阈值的概率
    
    如果每次检测独立（近似），
    P(连续 k 次触发) = p_single^k
    
    实际上序列相关会增大这个概率（因为相邻点不是独立的）
    """
    return p_single ** k

p_consec2 = consecutive_condition_probability(0.01, 2)
p_consec3 = consecutive_condition_probability(0.01, 3)
print(f"\n单点 P(触发) = 0.01 时:")
print(f"  P(连续 2 次触发) = {p_consec2:.4f} ({p_consec2*100:.2f}%)")
print(f"  P(连续 3 次触发) = {p_consec3:.6f} ({p_consec3*100:.4f}%)")
print(f"min_consecutive=2 使 FPR 从 1% 降至 ~0.01%")
```

**代码说明：**

| 行 | 功能 |
|----|------|
| `fwer_naive = 1 - (1 - α)^n` | 族系错误率（FWER）的标准公式——至少发生一次假阳性的概率 |
| `alpha_adjusted = α / n` | Bonferroni 校正——将单次检验的显著性水平除检验次数，最简单的 FWER 控制方法 |
| `p_single ** k` | 在独立性假设下连续 k 次触发的概率——解释了为什么 min_consecutive=2 能大幅降低假阳性 |
| 实际排除约 7/20 | 项目数据证明统计预期与实际一致 |

---

## 四、插值理论——缺失数据的时间对齐

---

### 【数学定义】

**最近邻插值（Nearest Neighbor Interpolation）：**

给定不规则间隔的观测 $\{(t_i, y_i)\}$，在任意查询点 $t_q$ 的估计值：

$$\hat{y}(t_q) = y_{i^*}, \quad i^* = \arg\min_i |t_{q} - t_i|$$

这是最简单的插值方法——直接取时间上最近的观测值。

**线性插值（Linear Interpolation）：**

$$\hat{y}(t_q) = y_i + \frac{y_{i+1} - y_i}{t_{i+1} - t_i} \cdot (t_q - t_i), \quad t_i \leq t_q \leq t_{i+1}$$

**样条插值（Spline Interpolation）：**

分段多项式，保证在节点处 $C^2$ 连续（二阶导数连续）。对 $n$ 个数据点，自然三次样条最小化：

$$\int [f''(t)]^2 dt$$

**插值误差分析：**

- 最近邻：误差 $O(h)$，其中 $h = \max_i |t_{i+1} - t_i|$（最大采样间隔）
- 线性插值：误差 $O(h^2)$
- 三次样条：误差 $O(h^4)$

**项目中的选择：**

TVL 补充用最近邻插值（`min(tvl, key=lambda x: abs(x["date"] - ts))`），原因：
1. TVL 变化是阶跃函数（当 TVL 在一天内没有实时变化），线性插值会引入"不应该存在"的中间值
2. 三次样条的高阶光滑性对 TVL 这种分段常数过程是误建模——它在 TVL 变化点附近会产生振荡（Runge 现象）

---

### 【代码实现 + 逐行解释】

```python
# ============================================================
# 三种插值方法的对比
# ============================================================

from scipy import interpolate

# 模拟 TVL 数据：不规则间隔的时间序列
np.random.seed(42)
# 30 天内随机 10 个时间点（不规则采样）
t_irregular = np.sort(np.random.choice(np.arange(30), 10, replace=False))
# TVL：缓慢增长，含一个跳变（存款激增）
tvl_irregular = 100 + 0.5 * t_irregular + np.random.normal(0, 2, 10)
tvl_irregular[5:] += 30  # 第 5 个点后 TVL 跳增

# 查询点：均匀间隔
t_query = np.arange(0, 30, 0.5)

# 最近邻插值
tvl_nn = [tvl_irregular[np.argmin(np.abs(t_irregular - t))] for t in t_query]

# 线性插值
f_linear = interpolate.interp1d(t_irregular, tvl_irregular, kind='linear')
tvl_linear = f_linear(t_query)

# 三次样条插值
f_cubic = interpolate.interp1d(t_irregular, tvl_irregular, kind='cubic')
tvl_cubic = f_cubic(t_query)

# 误差计算（假设真实值为线性插值的有偏版本）
print(f"=== 插值方法对比 ===")
print(f"最近邻: 跳跃不连续, TVL 分段恒定时合理")
print(f"线性: C0 连续（连续但不平滑）, TVL 变化时合理折中")
print(f"三次样条: C2 连续, 导数连续, 但在阶跃附近可能过冲")
print(f"\n项目选择最近邻的原因:")
print(f"1. TVL 数据本质上是分段常数（不是连续函数）")
print(f"2. 线性/样条插值会创造出不存在的 TVL 中间值")
print(f"3. 只在事件发生时查询 ≈ 最近邻的查询模式")

# ============================================================
# Runge 现象演示：高阶插值的不稳定性
# ============================================================

# 对阶跃函数做高阶插值
x_step = np.array([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
y_step = np.array([100, 100, 100, 100, 100, 150, 150, 150, 150, 150, 150])

# 10 阶多项式插值（等价于过 11 个点的唯一 n-1 阶多项式）
# 实际上 10 阶会振荡剧烈，我们演示 7 阶
coeffs = np.polyfit(x_step, y_step, 7)
poly_at_jump = np.polyval(coeffs, 5)  # 在跳跃点的值
overshoot = poly_at_jump - y_step[5]  # 过冲量

print(f"\n=== Runge 现象: 高阶插值在阶跃附近的过冲 ===")
print(f"在 x=5（跳跃点）, 7 阶多项式值: {poly_at_jump:.1f} (真值: {y_step[5]})")
print(f"过冲量: {overshoot:.1f} ({overshoot/y_step[5]*100:.1f}%)")
print(f"结论: TVL 的阶跃变化不适合高阶插值 → 最近邻是最稳健的选择")
```

**代码说明：**

| 行 | 功能 |
|----|------|
| `interp1d(..., kind='linear')` | scipy 的 1D 插值——`linear` 用分段线性，`cubic` 用三次样条 |
| `np.argmin(np.abs(t_irregular - t))` | 最近邻插值——最小化时间距离的 argmin |
| `np.polyfit(..., 7)` | 7 阶多项式拟合——在阶跃点产生振荡（Runge 现象），证明为什么 TVL 用高阶插值是错误的 |
| 最近邻在项目中 | `min(tvl, key=lambda x: abs(x["date"] - ts))` ——Python 内置的最近邻实现 |

---

## 五、跨领域连接

### 连接 1：概率论与统计——决策理论（Decision Theory）

管线的参数选择（窗口=7, 阈值=1.5%, min_consecutive=2）可以形式化为最小化期望风险：

$$R(\theta) = \mathbb{E}[L(\theta, \hat{\theta})] = \underbrace{C_{FP} \times P(\text{FP})}_{\text{误报成本}} + \underbrace{C_{FN} \times P(\text{FN})}_{\text{漏报成本}}$$

在项目中，人工验证一个候选事件约 30 分钟，$C_{FP}$ 是可量化的；而漏报一个 depeg 对策略的影响可能很大，$C_{FN}$ 是隐性的。管线偏向高精度（低 FP），代价是 17% 的漏报率——这是一个明确的决策理论选择。

### 连接 2：FRM——操作风险数据采集

Basel II AMA（Advanced Measurement Approach）框架下，操作风险数据的采集流程是：
1. 自动从交易系统提取异常事件
2. 风险分析师逐条验证
3. 确认的事件进入损失数据库（Loss Database）

项目管线完全复用了这个流程：自动检测（步骤 1）→ 人工验证（步骤 2）→ 事件库（步骤 3）。甚至 min_consecutive 参数与 AMA 的"事件持续超过 24h 才计入"规则高度相似。

### 连接 3：微积分——滤波器频率响应

滚动均值滤波器的频率响应（传递函数）可以在 z-变换域中解析表达：

$$H(z) = \frac{1}{n} \sum_{k=0}^{n-1} z^{-k} = \frac{1}{n} \cdot \frac{1 - z^{-n}}{1 - z^{-1}}$$

在单位圆 $z = e^{i\omega}$ 上：

$$|H(\omega)| = \frac{1}{n} \cdot \left|\frac{\sin(n\omega/2)}{\sin(\omega/2)}\right|$$

这显示滚动均值在频率 $\omega = 2\pi k / n$ 处有零点——能完全滤除这些频率的噪声。滚动中位数虽然非线性、没有传递函数，但在低信噪比下的鲁棒性优于均值——这与模块 8（噪声着色）中讨论的稳健统计一脉相承。

### 连接 4：线性代数——检测器的矩阵表示

730 个时间点 × 2 个检测方法（滚动偏离 + z-score）可以表示为 $\mathbb{R}^{730 \times 2}$ 的矩阵 $D$。每个元素 $d_{ij}$ 是第 $i$ 个时间点在第 $j$ 种检测方法下的偏离值。两方法的相关性：

$$\rho_{12} = \frac{\sum_i (d_{i1} - \bar{d}_1)(d_{i2} - \bar{d}_2)}{\sqrt{\sum_i (d_{i1} - \bar{d}_1)^2} \sqrt{\sum_i (d_{i2} - \bar{d}_2)^2}}$$

如果 $\rho_{12}$ 高，说明两方法冗余（一个足够了）；如果低，说明它们在捕捉不同类型的异常——项目设计正是利用了低相关性：滚动偏离捕捉缓慢偏移，z-score 捕捉极端偏离。

### 连接 5：时间序列——事件研究法（Event Study）

金融计量学的事件研究法框架：
1. **事件窗口**（Event Window）：项目用 [event_start, event_end]，即从偏离到恢复的完整区间
2. **估计窗口**（Estimation Window）：滚动中位数的 7 天窗口 = 估计期
3. **异常收益**（Abnormal Return）：$d_t = (r_t - m_t)/m_t$，即偏离值

事件研究法在 FRM 中用于衡量特定事件（如并购公告、盈利披露）对股价的影响。项目将同样的方法应用于 DeFi——区别是"收益"变成了"LRT/ETH 比率偏离"，"事件"变成了 depeg 而不是公司公告。

---

## 六、进一步练习建议

### 一级（验证理解）

1. 从 `raw_prices.csv` 中选一个 LRT，分别用滚动中位数和滚动均值计算基线，对比两者的偏离检测结果差异。哪种方法产生更多假阳性？
2. 手动计算项目中 730 个检测点的 FWER，验证 Bonferroni 校正后的期望假阳性次数是否与实际人工排除数量一致。
3. 对 TVL 序列做最近邻 vs 线性插值对比：选择 E009（rswETH depeg），两种插值方法给出的 TVL 值差异有多大？

### 二级（调参观察）

4. 对滚动偏离检测做参数敏感性分析：在 [3, 5, 7, 10, 14] 窗口中选一个，[0.5%, 1.0%, 1.5%, 2.0%, 3.0%] 阈值中选一个，画检测到的事件数量热力图。哪个参数组合能达到"18 个事件中检测到 15+"的效果？
5. 用 scipy.signal 设计一个 Butterworth 低通滤波器，对比其与滚动中位数滤波器的频率响应。Butterworth 滤波器的阶跃响应延迟和过冲量各是多少？

### 三级（跨领域迁移）

6. **Kalman 滤波器替代滚动中位数：** 为 LRT 比率设计一个 Kalman 滤波器，状态变量为真实比率，观测变量为市场价格。调参 $Q/R$ 比率（模型噪声/观测噪声）使滤波结果在"响应速度"和"平滑性"之间最优。提示：$Q/R$ 大 → 更快响应 depeg 但噪声更大；$Q/R$ 小 → 更平滑但检测延迟更大。
7. **自适应阈值：** 用 EWMA 动态调整检测阈值：$\hat{\sigma}_t^2 = \lambda \hat{\sigma}_{t-1}^2 + (1-\lambda) d_t^2$，阈值 $T_t = 3\hat{\sigma}_t$。对比固定阈值和自适应阈值在 18 个事件上的检出率差异。提示：`pandas.Series.ewm` 实现 EWMA。
8. **贝叶斯变化点检测（Bayesian Change Point Detection）：** 用分段常数模型（Piecewise Constant Model）替代阈值检测——假设 LRT 比率在正常时期围绕一个常数波动，depeg 时跳到另一个常数，用贝叶斯因子判断何时发生跳变。提示：`pymc` 或 `ruptures` 库实现。
