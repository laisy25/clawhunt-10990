# 输入数据与口径

本目录只含**固定种子生成的合成广告数据**。品牌、市场表现、广告系列、转化和 geo-lift 测试均不对应任何真实广告主、账户、用户或生产数据。不要修改 `input/` 下的文件；页面中的所有结果都必须能由这些文件重算。

## 文件

| 文件 | 内容 | 粒度 |
|---|---|---|
| `ad_facts.csv` | 花费、展示、点击、平台转化与平台收入 | 日 × 市场 × 渠道 × 广告系列 |
| `fx_rates.csv` | 各币种当日 `local_per_usd` | 日 × 币种 |
| `lift_tests.csv` | 两轮地理对照测试的 treatment/control 汇总 | 测试 × 市场 × 渠道 |
| `response_curves.csv` | 4 月计划的 MMM 响应曲线参数与预算上下限 | 渠道 |
| `budget_plan.csv` | 4 月现行预算 | 渠道 |
| `dimensions.csv` | 市场、渠道编码、中文名与顺序 | 维度 |
| `config.json` | 分析区间、毛利、计划月份、默认锁定渠道 | 标量 |
| `generate.py` | 固定种子生成器（写出上述 CSV 与 `reference/data.js`） | 脚本 |

复核当前数据规模：5 个市场 × 6 个渠道 × 2 个广告系列 × 84 天 = **5,040** 行事实；420 行汇率；**56** 条测试（30 个市场 × 渠道单元 × 2 轮，扣掉 4 条刻意缺失的样本）；6 条响应曲线和 6 行预算。

## 维度

- 市场：`US`、`UK`、`DE`、`JP`、`AU`，币种分别为 USD、GBP、EUR、JPY、AUD。
- 渠道：`brand_search`（品牌搜索）、`paid_search`（效果搜索）、`paid_social`（社交信息流）、`programmatic`（程序化展示）、`online_video`（在线视频）、`affiliate`（联盟营销）。
- 广告系列：每个市场 × 渠道 2 个，例如 `US-BS-01`、`US-BS-02`。`campaign_id` 全局唯一。

## 日期与汇率

- 分析期：`2026-01-05` 至 `2026-03-29`，两端均含。
- 汇率方向：`local_per_usd` 表示 **1 USD 等于多少单位当地货币**。美元行恒为 1。
- 任何金额的 USD 值 = 当地金额 ÷ 同一日、同一币种的 `local_per_usd`。不要先用某一日的汇率统一换算，也不要直接相加不同币种。
- 指标和导出中的 USD 金额保留计算精度，显示时再用 USD 整数或固定小数位。不同实现之间以明确容差复核。

## 增量系数

对一个已完成的市场 × 渠道测试：

```
incremental_business_revenue
  = (treatment_business_revenue / treatment_population
     - control_business_revenue / control_population)
    * treatment_population

factor
  = incremental_business_revenue / treatment_platform_revenue
```

`treatment_spend_usd` 不进入系数公式，只用于缺测单元的加权，并用于核对测试期的投放规模。

### 取哪一条测试

对某个被查看的日期区间，以**结束日期** `analysis_end` 为截止日：

1. 只考虑 `end_date <= analysis_end` 的已完成测试。
2. 对每个 `market × channel`，取 `end_date` 最新的那一条作为“实测”。同一单元在本数据中每个轮次只有一条测试。
3. 如果一个单元没有实测，则借同渠道**其他市场**的实测：对每个可用市场，使用该市场截至 `analysis_end` 的最新测试，按 `treatment_spend_usd` 加权平均。该单元标记为**代理校准**。
4. 如果同渠道一个已完成测试都没有，则该单元**不可校准**，不得静默套用 0、渠道整体 ROAS 或其他默认系数。

本数据中 `JP × online_video` 与 `AU × affiliate` 两轮均缺测，所以它们始终使用代理系数；其余 28 个单元使用实测。每个区间截至日的结果需单独标记。缺测情况与权重可在 `lift_tests.csv` 中复核。

`analysis_end` 会影响取数：`2026-01-31` 和 `2026-03-28` 只能看到 W1（截至 2025-12-21），`2026-03-29` 能看到 W2。**不得把 W2 回填到 3 月 29 日之前的分析截止日。**

### 事实行与聚合

- 每行事实使用 `factor(market, channel)`。
- `incremental_revenue_usd = platform_revenue_usd × factor`
- `incremental_profit_usd = incremental_revenue_usd × 0.42 − spend_usd`
- `platform_roas = platform_revenue_usd ÷ spend_usd`
- `iroas = incremental_revenue_usd ÷ spend_usd`
- 区间指标先按筛选条件选出事实，再直接汇总 USD 金额；不要先相加各市场 local 金额。
- 数据质量计数：当前筛选结果中实际出现的不同 `market × channel` 单元，按 `exact / proxy / uncalibrated` 分类。当前数据没有完全不可校准的单元。
- 广告系列表按 `campaign_id` 聚合当前筛选结果，可派生 `platform_roas`、`iroas` 与 `incremental_profit`。

## 4 月预算规划

`response_curves.csv` 给出已由 MMM 校准的渠道级前瞻响应曲线：

```
R_c(B) = S_c × (1 − exp(−B / K_c))
```

- `saturation_revenue_usd` = S，`half_saturation_spend_usd` = K。
- `min_budget_usd`、`max_budget_usd` 是该渠道 4 月的硬约束。
- `budget_plan.csv` 是现行 4 月计划，默认总预算为 **1,160,000 USD**；允许总预算在 **810,000–1,495,000 USD** 之间调整。参考实现按 5,000 USD 步进，候选实现应至少能表达同一组输入。
- 默认锁定 `brand_search`。锁定渠道保留 `budget_plan.csv` 中的现行预算；未锁定渠道在总预算残值、渠道上下限内重新分配。
- 目标：在总预算固定时最大化所有渠道的预测增量收入 `ΣR_c(B_c)`。由于总预算固定，这也等价于最大化预测增量利润 `ΣR_c(B_c) × 0.42 − 总预算`。
- 如果总预算小于“锁定金额 + 未锁定渠道下限之和”，或大于“锁定金额 + 未锁定渠道上限之和”，必须明确提示不可行，不能改数后继续给一个看似可行的方案。
- 响应曲线、S/K、上下限和预算数字都必须作为输入使用；不要要求或声称重新拟合 MMM。历史增量系数和前瞻曲线是两套口径，不能混加。

参考实现用二分共同边际收益（等边际原则）求解；只要候选实现给出的可行解满足总量、上下限、锁定和最优性，可用其他解法。

## 展示与导出约定

- 金额以 USD 展示；ROAS 通常显示两位小数加 `x`。
- 复盘默认区间为整个分析期；修改区间、市场、渠道或广告系列搜索后，KPI、图、覆盖率说明、表和导出均随之更新。
- 空结果时显示明确空态，KPI 不回退为任意旧值，导出禁用。
- CSV 导出当前筛选下的**日级事实**，列见 `tests/test_dashboard.py`；UTF-8 BOM、CRLF、表头一行，金额与派生字段以可复核的小数位输出。
- 页面应离线工作：无 HTTP 请求、无外部字体、图片、脚本或埋点。

## 重建

```sh
# 在包根执行；只用 Python 标准库
python input/generate.py
```

生成器中的固定种子为 `10990`，不写时间戳；重跑应得到相同的 `input/*.csv` 与 `reference/data.js`。它也会重建 `reference/data.js`，该文件只是 CSV 的浏览器装载版本，不是第二事实源。

来源、制作方式与许可见 `SOURCES.md`、`LICENSE` 与 `LICENSE-DATA`。
