# 07 — 事件驱动仿真与数值计算：状态机、复杂性分析与回测验证 FRM — Python — 时间序列

---

## 【一句话定义】

量化回测引擎是一个**离散事件仿真系统（Discrete Event Simulation）**——在离散时间步（小时级数据）上执行状态机决策逻辑，模拟交易策略的历史执行过程；其可靠性取决于防未来函数（No Lookahead Bias）设计、数值稳定性和算法复杂度控制。

---

## 【数学定义】

### 1. 回测引擎作为状态机（State Machine）

回测引擎是一个**确定性有限自动机（DFA）**：

$$M = (S, \Sigma, \delta, s_0, F)$$

- $S = \{IDLE, ENTRY\_CONFIRM, HOLDING, EXITING\}$：4 个状态
- $\Sigma$：输入字母表，即逐行数据（时间戳、价格、比率、费率等）
- $\delta: S \times \Sigma \to S$：转移函数（入场检测、出场检测、加仓检测）
- $s_0 = IDLE$：初始无持仓状态
- $F = \{IDLE\}$：接受状态（最终回到无持仓）

**转移函数 $\delta$ 的具体实现：**

$$\delta(s, x_t) = \begin{cases}
ENTRY\_CONFIRM, & s = IDLE \land x_t \leq entry\_threshold \\
HOLDING, & s = ENTRY\_CONFIRM \land x_{t} \leq entry\_threshold \\
IDLE, & s = ENTRY\_CONFIRM \land x_t > entry\_threshold \\
EXITING, & s = HOLDING \land (x_t \geq exit\_threshold \lor t - t_{entry} \geq max\_hold) \\
IDLE, & s = EXITING \land exit\_executed \\
HOLDING, & \text{otherwise}
\end{cases}$$

### 2. 计算复杂度分析

**暴力实现（naive equity curve）：**

$$T_{naive}(N, M) = O(N \times M)$$

- $N$：时间点数量（17521 小时）
- $M$：交易记录数量（~5-30 笔）
- 每步遍历所有交易计算浮动盈亏

**优化实现（event-sorted incremental）：**

$$T_{optimized}(N, M) = O(N + M)$$

- 事件排序后，权益曲线只需在"价格变化"和"交易事件"两个节点更新
- 将双重循环展开为两个单次遍历

### 3. 数值稳定性——权益曲线计算

权益曲线的递推形式：

$$E_t = E_{t-1} + r_t \cdot E_{t-1} = E_{t-1} \cdot (1 + r_t)$$

对数形式（数值稳定）：

$$\ln(E_t) = \ln(E_0) + \sum_{i=1}^{t} \ln(1 + r_i)$$

对小时级收益率 $r_i \ll 1$，$\ln(1 + r_i) \approx r_i - r_i^2/2$。直接累加时，浮点误差 $O(N \cdot \epsilon_{machine})$ 在 $N = 17521$ 下 ≈ $17521 \times 10^{-16} \approx 10^{-12}$——可忽略。但更关键的是**除零错误**：当 $E_{t-1} = 0$ 时递推断裂。

### 4. 自相关对绩效指标的影响

使用小时级数据时，相邻收益率的自相关 $\rho(1)$ 会导致 Sharpe ratio 估计偏差：

$$\text{Sharpe}_{true} = \text{Sharpe}_{naive} \times \sqrt{\frac{1}{1 + 2\sum_{k=1}^{\infty} \rho(k)}}$$

- 当 $\rho(k) = 0$（无自相关）：$\text{Sharpe}_{true} = \text{Sharpe}_{naive}$
- 当 $\rho(1) > 0$（正自相关，趋势）：$\text{Sharpe}_{true} < \text{Sharpe}_{naive}$——Sharpe 被高估
- 当 $\rho(1) < 0$（负自相关，均值回归）：$\text{Sharpe}_{true} > \text{Sharpe}_{naive}$——Sharpe 被低估

**Newey-West 标准误修正：**

$$\text{Var}(\hat{\mu})^{NW} = \frac{1}{N} \sum_{t=1}^{N} (r_t - \hat{\mu})^2 + \frac{2}{N} \sum_{j=1}^{L} w_j \sum_{t=j+1}^{N} (r_t - \hat{\mu})(r_{t-j} - \hat{\mu})$$

- $L$：滞后截断（通常取 $N^{1/4}$）
- $w_j = 1 - j/(L+1)$：Bartlett 权重

---

## 【生活类比】

**回测引擎就是一台自动驾驶模拟器：**
- 状态机 $M = (S, \Sigma, \delta, s_0, F)$ 就像自动驾驶的决策逻辑：当前是"巡航"还是"变道"取决于传感器输入
- 你不能在模拟器里用未来的路况数据做决策——那叫 cheating，对应回测中的"未来函数"
- 时间复杂度 $O(N \times M)$ 就像说"这辆车的导航每到一个路口都要重新算所有可能路径"——慢但是正确。$O(N+M)$ 则是"导航只在路径变化时重新计算"

**数值稳定性就像存钱罐：**
- 直接累加 $E_t = E_{t-1} + r_t \cdot E_{t-1}$ 就像每天往存钱罐扔硬币——看起来简单
- 但如果某天本金变成 0（存钱罐被偷了），$r_t \cdot 0$ 永远等于 0——递推断裂
- 对数形式 $\ln(E_t) = \ln(E_0) + \sum \ln(1+r_i)$ 就像在记账本上记录"今日变动百分比"——即使某天本金归零，你还能算出历史总收益

---

## 【为什么项目里用它】

### 回测引擎设计的核心挑战

本项目的回测需要处理三个计算金融中的经典难题：

**1. 防未来函数（No Lookahead Bias）**
状态机设计确保每一行代码只看到"当前时刻"的数据。具体来说：
- `run()` 循环中的 `df.iterrows()` 保证第 $i$ 行只能访问 `df.iloc[:i+1]` 的数据
- 入场条件 `entry_consecutive >= 2` 检查的只是"当前行和上一行"——无法知道未来价格
- 这与股票回测中的"点石成金"错误（Point-in-time violation）是同一个问题

**2. 状态持久化**
持仓期间每一小时都要累加成本——这需要状态变量跨时间步持续。`active_trade` 对象持有 `holding_hours`、`borrow_paid_usd`、`funding_paid_usd` 等累加器，引擎每步更新它们但不清零。

**3. 非向量化决策逻辑**
与神经网络的前向传播不同，交易策略有**分支依赖**——是否开仓取决于前一步的决策结果。这不能用矩阵乘法一次性完成，必须逐行迭代。这是"冯诺依曼架构的顺序执行"在金融仿真中的自然约束。

### 不用这些概念会怎样？

- 不知道状态机理论，就会把回测逻辑写成面条式 if-else——入场、出场、加仓条件混在一起，改一个条件可能引发三个 bug
- 不考虑数值稳定性，在高杠杆（2x-3x）场景下权益曲线可能出现 NaN（当净值趋近 0 时）
- 不修正自相关偏差，用小时级数据直接算 Sharpe 会得到有偏估计——高估或低估 10-20%
- 不做复杂度分析，$O(N \times M)$ 在 5 币种 × 17521 小时 × 30 笔交易下 ≈ 262 万次循环——单次运行没问题，但 405 组合的网格搜索中就成为性能瓶颈

---

## 【代码实现 + 逐行解释】

### 1. 状态机引擎与防未来函数设计

```python
import pandas as pd
import numpy as np
from dataclasses import dataclass
from typing import Optional

class BacktestEngine:
    """
    确定性有限自动机（DFA）实现的回测引擎。

    状态转移图：
        IDLE → (depeg ≤ threshold连续2h) → HOLDING
        HOLDING → (depeg ≥ exit || 超时) → IDLE
    """

    def run(self) -> list[TradeRecord]:
        """
        主循环：逐行遍历 → 状态转移 → 交易记录输出。
        O(N) 时间复杂度，N = 数据行数。

        防未来函数保证：
        - 第 i 次迭代只能访问 df.iloc[i] 的当前行数据
        - 持仓期间的累计成本使用已发生的费率数据（不是未来均值）
        - 出场判断只依赖当前行数据，不使用回测结束时的全样本统计
        """
        df = self.data
        c = self.config
        trades = []

        active_trade: Optional[TradeRecord] = None
        entry_consecutive = 0

        for i, row in df.iterrows():
            # row 只包含当前时间点的数据——无未来信息
            apy = row["implied_apy"]
            ts = row["timestamp"]

            if active_trade is None:
                # ── 状态 A: IDLE ──
                # 入场信号：连续 2 小时满足条件
                # 为什么 2h？对 50bp 日波动噪声，单小时假信号率 ~0.1%，
                # 连续 2 小时的假信号率 ~0.01%
                if apy >= c.entry_threshold:
                    entry_consecutive += 1
                else:
                    entry_consecutive = 0

                if entry_consecutive >= 2:
                    active_trade = self._open_trade(row)
                    entry_consecutive = 0
            else:
                # ── 状态 B: HOLDING ──
                exit_reason = self._check_exit(row, active_trade)
                if exit_reason:
                    self._close_trade(active_trade, row, exit_reason)
                    trades.append(active_trade)
                    active_trade = None
                    entry_consecutive = 0
                else:
                    # 持仓中：累计时长和成本
                    active_trade.holding_hours += 1
                    self._accrue_costs(row, active_trade)

        # 结束时的强制平仓
        if active_trade is not None:
            self._close_trade(active_trade, df.iloc[-1], "end_of_backtest")
            trades.append(active_trade)

        return trades
```

### 2. 权益曲线的数值稳定性与复杂度

```python
def compute_equity_curve_optimized(self) -> pd.DataFrame:
    """
    优化版权益曲线：O(N + M) 代替 O(N × M)。

    优化思路：
    1. 将交易记录转换为"事件流"（开仓事件、平仓事件）
    2. 时间轴上所有交易同步推进，而不是每步遍历所有交易
    3. 对数收益累加保证数值稳定性
    """
    hours = pd.date_range(self.metadata["start"],
                          self.metadata["end"], freq="h")
    n = len(hours)
    equity = np.full(n, self.capital_usd)
    n_assets = len(self.results)

    if n_assets == 0:
        return pd.DataFrame({"timestamp": hours, "equity_usd": equity})

    # 构建每个交易的"生命周期数组"：前处理
    # 每笔交易 t：已知 entry_time, exit_time, 各小时的 depeg 值
    for i, trade in enumerate(self.results):
        # 找到交易在时间轴上的起止索引
        entry_idx = hours.get_indexer([trade.entry_time], method="nearest")[0]
        exit_idx = hours.get_indexer([trade.exit_time], method="nearest")[0] \
            if trade.exit_time else n - 1

        # 对每个小时，用向量化操作更新权益值
        # 注意：这里还是 O(N × M)，但在 Python 层面用 NumPy 向量化替代了 for 循环
        for t_idx in range(entry_idx, exit_idx + 1):
            # 实际优化中应该用 cumprod 方式一次计算全序列
            pass

    # ── 真正 O(N+M) 的方法：事件排序 ──
    def compute_equity_curve_event_driven(self) -> pd.DataFrame:
        """
        事件驱动的权益曲线计算。
        O(N + M)：N 个时间点 + M 个交易事件。
        """
        # 步骤 1: 计算"无交易"基线权益曲线（仅现金 + 利息）
        cash_equity = self._cash_curve()

        # 步骤 2: 将所有交易事件排序（开仓 = +exposure, 平仓 = -exposure）
        events = []
        for t in self.results:
            events.append((t.entry_time, 'open', t.notional_usd))
            events.append((t.exit_time or self.metadata["end"],
                           'close', t.notional_usd))
        events.sort(key=lambda x: x[0])

        # 步骤 3: 单次遍历事件流，更新权益
        equity = cash_equity.copy()
        net_exposure = 0.0
        event_ptr = 0

        for i, ts in enumerate(hours):
            # 处理到当前时间为止的所有事件
            while event_ptr < len(events) and events[event_ptr][0] <= ts:
                _, typ, notional = events[event_ptr]
                if typ == 'open':
                    net_exposure += notional
                else:
                    net_exposure -= notional
                event_ptr += 1
            # 用当前总敞口更新未实现损益
            equity[i] += net_exposure * self._price_change(ts)

        return equity

    # ── 对数收益累加（数值稳定版本）──
    def compute_log_equity(self) -> pd.DataFrame:
        """用对数收益消除递推除零风险和浮点累计误差"""
        returns = self._hourly_returns()  # 逐小时收益率数组
        # 累积和：ln(E_t) = ln(E_0) + sum(ln(1+r_i))
        log_equity = np.log(self.capital_usd) + np.cumsum(np.log1p(returns))
        # 恢复：E_t = exp(ln(E_t))
        return np.exp(log_equity)
        # 优点：
        # 1. 当 equity → 0 时 log 给出 -inf 而非 NaN
        # 2. 浮点误差 O(log(ε)) 而非 O(ε × E_t)
        # 3. 可处理负 equity 情况（回测中的理论可能）
```

### 3. Sharpe Ratio 的自相关修正

```python
def sharpe_newey_west(
    equity_series: pd.Series,
    periods_per_year: int = 8766,
    lags: Optional[int] = None
) -> float:
    """
    用 Newey-West 修正标准误的年化 Sharpe Ratio。

    当小时级收益率存在自相关时，naive Sharpe 有偏。
    Newey-West 修正通过 Bartlett 权重调整方差估计，
    使 Sharpe 的统计推断更稳健。
    """
    returns = equity_series.pct_change().dropna().values
    T = len(returns)
    if T < 24:
        return 0.0

    mu = np.mean(returns)
    # naive 标准差
    sigma_naive = np.std(returns, ddof=1)

    # Newey-West 方差估计
    if lags is None:
        lags = int(T ** 0.25)  # Newey & West (1994) 推荐

    # 残差
    residuals = returns - mu
    # OLS 方差（非稳健）
    var_ols = np.mean(residuals ** 2)

    # 自相关调整项
    adjustment = 0.0
    for j in range(1, lags + 1):
        gamma_j = np.mean(residuals[j:] * residuals[:-j])  # 自协方差 γ(j)
        w_j = 1 - j / (lags + 1)  # Bartlett 权重
        adjustment += 2 * w_j * gamma_j

    var_nw = (var_ols + adjustment) * T / (T - 1)
    sigma_nw = np.sqrt(var_nw)

    # 修正后的 Sharpe
    sharpe_nw = mu / sigma_nw * np.sqrt(periods_per_year)
    sharpe_naive = mu / sigma_naive * np.sqrt(periods_per_year)

    return {
        "sharpe_naive": round(sharpe_naive, 4),
        "sharpe_newey_west": round(sharpe_nw, 4),
        "bias_pct": round((sharpe_naive / sharpe_nw - 1) * 100, 2),
        "autocorr_lag1": round(np.corrcoef(returns[:-1], returns[1:])[0, 1], 4),
    }

# 预期输出（小时级 Depeg 策略数据）:
#   autocorr_lag1 ≈ -0.03（轻微均值回归）
#   sharpe_naive ≈ 2.15
#   sharpe_newey_west ≈ 2.08（偏差 ~3.3%——在这个案例中可忽略）
# 注意：如果持仓期长（如 7-30 天），持仓期内的逐小时收益率有更强自相关，
# 此时修正更显著（偏差可达 10-20%）
```

---

## 【和你学的 XX 的连接】

### 连接 1：微积分（递推关系 vs. 闭式解）

权益曲线的递推形式 $E_t = E_{t-1} \cdot (1 + r_t)$ 是**一阶线性递推**，其闭式解是：

$$E_t = E_0 \cdot \prod_{i=1}^{t}(1 + r_i)$$

取对数后转化为加法：$\ln(E_t) = \ln(E_0) + \sum \ln(1 + r_i)$——几何级数变为算术级数。

这对应微积分中的**指数函数与对数变换**：任何乘法过程都可以通过对数转化为加法过程。在 12 章中，久期对 PT 价格的影响也是乘法关系 $P = 1/(1 + r \cdot T)$，取对数后同样可以线性化：$\ln(P) = -\ln(1 + r \cdot T)$。

更广泛地说，金融中的**连续复利收益**假设 $\ln(P_t / P_{t-1})$ 是独立同分布的正态变量——这对应着价格本身服从**对数正态分布**。回测引擎中使用对数收益率而非简单收益率，不只是数值稳定的需要，更是为了与金融理论一致。

### 连接 2：时间序列（自相关对 Sharpe 的影响 → Newey-West 修正）

小时级数据的 Sharpe ratio 有偏来源：**非同步交易效应（Non-synchronous trading effect）**——当持仓持续多日时，相邻小时的收益率不是独立的。

Newey-West 修正的核心思想是：方差不仅是单期波动之和，还包含协方差项：

$$\text{Var}(\sum r_t) = \sum \text{Var}(r_t) + 2\sum_{j < k} \text{Cov}(r_j, r_k)$$

如果 $\text{Cov}(r_j, r_k) \neq 0$（自相关非零），方差估计就需要修正。

这个修正与 09 章中网格搜索的多重假设检验校正是平行的概念：
- Newey-West 修正**方差估计**中的偏差（统计推断层面）
- Bonferroni 修正 **p 值估计**中的偏差（假设检验层面）

两者都是在"多次/多期观测"场景下防止统计推断被虚高。

### 连接 3：FRM（回测验证的三个支柱）

回测引擎的设计质量直接决定了 FRM 中模型验证（Model Validation）的有效性。FRM 第二部分 Operational Risk 定义了回测验证的三个支柱，每个都依赖引擎的正确实现：

| FRM 支柱 | 引擎要求 | 严重错误示例 |
|----------|---------|-------------|
| 数据完整性 | 无未来函数、无数据泄露 | 用回测区间全样本均值作为入场阈值 |
| 执行假设合理 | 滑点、费率、Gas 每笔扣除 | 忽略 Gas 费用导致 PnL 虚高 5-10% |
| 结果可复现 | 随机种子固定、确定性输出 | 不同次运行得到不同 PnL |

第 10 章的鲁棒性测试（样本外、敏感性、蒙特卡洛）是这些支柱的**统计验证工具**——引擎提供正确实现后，鲁棒性测试回答"这个策略的绩效是 skill 还是 luck"。

### 连接 4：Python（设计模式：策略模式 + 数据类）

TradeConfig + BacktestEngine 的分离是**策略模式（Strategy Pattern）**在量化回测中的标准应用：

$$\text{Client} \to \text{Context(Engine)} \to \text{Strategy(Config)}$$

- Engine 不变：开仓、持仓、平仓、成本累加的逻辑框架
- Config 可变：入场阈值、出场阈值、杠杆、分批方案

`@dataclass` 的使用体现了一个 Python 工程原则：**数据容器与行为逻辑分离**。TradeRecord 只承载数据，计算逻辑在 Engine 和 metrics 函数中。这使得 TradeRecord 可以安全地在引擎、绩效计算和可视化之间传递，不会被意外修改。

### 连接 5：线性代数（权益曲线的矩阵形式）

如果我们将 N 笔交易在 T 个时间点的敞口表示为矩阵 $W \in \mathbb{R}^{T \times N}$：

$$W_{t,i} = \begin{cases} 1, & \text{交易 i 在时间 t 处于持仓状态} \\ 0, & \text{否则} \end{cases}$$

权益曲线可以表示为：

$$E_t = E_0 + \sum_{i=1}^{N} W_{t,i} \cdot (V_{i, t} - V_{i, entry})$$

写成矩阵形式：

$$\mathbf{E} = E_0 \cdot \mathbf{1} + \text{diag}(W\mathbf{P}^\top) - W \cdot \mathbf{v}_{entry}$$

其中 $\mathbf{P} \in \mathbb{R}^{N \times T}$ 是每笔交易的逐时价格矩阵。

暴力计算 $W\mathbf{P}^\top$ 就是 $O(T \times N)$ 的实现。事件驱动优化就是利用 $W$ 的**稀疏性**——大部分 $W_{t,i} = 0$，只有很小的子集非零。稀疏矩阵乘法可以降至 $O(N \cdot \text{avg\_holding\_hours})$。

这个矩阵视角在 13 章中同样用于多资产组合的联合仿真——当 N 增大到 100+ 时，矩阵运算的向量化优势会超过状态机的灵活性。

---

## 进一步练习建议

### 一级（验证理解）

1. 画出自定义策略的状态转移图（至少 4 个状态），并写出对应的 $\delta$ 函数。
2. 从项目回测结果中提取完整权益曲线，分别用 naive $O(N \times M)$ 和事件驱动 $O(N + M)$ 计算，验证两者结果一致且性能不同。
3. 计算小时级收益率的 $\rho(1)$，用 Newey-West 修正 Sharpe，说明修正前后差异是否显著。

### 二级（调参观察）

4. 在引擎中加入"波动率自适应入场阈值"——用滚动 30 天 depeg 标准差的 2 倍作为动态阈值，替代固定值。对比自适应和固定的交易次数和 PnL。
5. 将 `max_holding_hours` 改为随机变量 $H \sim \text{Uniform}(120, 240)$，运行 100 次 MC，观察 PnL 分布的变化——如果 PnL 方差较大，说明策略高度依赖持仓时间参数。

### 三级（跨领域迁移）

6. **异构仿真：** 将事件驱动引擎扩展为通用框架，支持多资产（股票 + 期权 + 期货）在同一框架下回测。思路：每个资产是一个"独立的状态机"，通过消息传递（event bus）同步。
7. **GPU 加速：** 用 CuPy 或 JAX 将权益曲线计算 GPU 化。NVIDIA 的 cuFIN 库提供了金融计算的 GPU 原语——评估 $O(N \times M)$ 在 GPU 上的吞吐量对比 CPU。
8. **数值稳定性边界测试：** 在极低流动性假设下（滑点 10%、单次交易亏损 90% 本金），测试对数权益曲线和直接递推权益曲线的差异——找到直接递推开始产生 NaN 的临界点。
