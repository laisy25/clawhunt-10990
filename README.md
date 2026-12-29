# 增投台 · Incrementality Desk

**广告投放 · Visual Coding 数据看板 · 专家**  
一道完整、可复算的视觉编程题：用 84 天的跨市场 DTC 投放数据，把“平台归因”拆成“真实增量”，再在 4 月约束下重分配预算。

仓库：<https://github.com/laisy25/clawhunt-10990>

> **来源与性质**：本题包是原创合成的训练/评测材料，AI 辅助制作；**不是某个真实广告主委托的脱敏项目，也不是具名人类从业者按真实项目制作**。不包含真实品牌、账户、生产数据、个人隐私或第三方受版权保护素材。详细披露与许可见 [SOURCES.md](SOURCES.md)。

## 四部分

| 位置 | 内容 |
|---|---|
| [brief.md](brief.md) | 两轮委托式原始需求：Q1 复盘，以及增长复盘会追加的 4 月预算规划 |
| [input/](input/) | 固定种子合成的广告日表、日汇率、两轮 geo-lift、MMM 响应曲线、4 月现行预算、维度与生成器 |
| [reference/](reference/) | 离线可直接运行的参考成品：原生 HTML/CSS/JS、自绘 SVG/CSS 图表、纯函数计算模块 |
| [rubric.md](rubric.md) | 视觉 V1–V4、功能 F1–F9、定量 Q1–Q7、来源 S1–S4 的“是/否”验收表 |
| [design/reference.png](design/reference.png) | 原创版式参考 |
| [tests/](tests/) | 标准库独立复算 oracle + Playwright 离线浏览器检查 + 对比度检查 |
| [evidence/](evidence/) | 测试原始输出、oracle 输出、截图、指纹与内容清单 |
| [tools/](tools/) | 指纹、内容清单和去重对照脚本 |

## 立即打开

用近期 Chromium / Chrome 直接打开：

```text
reference/index.html
```

或在仓库根运行：

```sh
python -m http.server 8080
# 浏览器访问 http://127.0.0.1:8080/reference/
```

页面无构建步骤、无 npm、无后端、无数据库、无 CDN、无网络请求；所有脚本、图表与数据随仓库交付。唯一需要的运行时是支持 ES2017 与 SVG 的现代浏览器。

## 参考成品做了什么

- **复盘**：日期、市场、渠道与广告系列搜索联动六张 KPI、日趋势、渠道效率对照、市场 × 渠道矩阵、60 个广告系列表和日级 CSV 导出。
- **口径**：所有金额按发生日汇率折算 USD；增量系数由 latest-completed geo-lift 计算，按截止日选择轮次；缺测单元用同渠道其他市场花费加权代理，并标出代理单元。
- **规划**：总预算滑块、逐渠道锁定、渠道上下限、以 `S(1-exp(-B/K))` 最大化为目标的重分配；默认锁定品牌搜索；不可行时明确报错；响应曲线 S/K 与上下限可查。
- **状态**：空筛选、缺测、锁定、不可行、跳过链接、键盘页签、排序方向都用文字/形状加颜色表达；排序表和密集表格在容器内滚动。
- **尺寸**：1440×900 与 390×844 均无整页横向滚动；窄屏下规划表自动变成卡片，矩阵用短列名保留六列。

默认全期共 5,040 条日级记录、60 个广告系列。参考结果（USD）：

| 指标 | 数值 |
|---|---:|
| 花费 | $3,037,310 |
| 平台归因收入 | $12,844,226 |
| 增量收入 | $8,220,567 |
| 平台 ROAS | 4.23x |
| 增量 ROAS | 2.71x |
| 增量利润（42% 毛利） | $415,328 |

4 月预算默认值 1,160,000；品牌搜索锁定时的建议方案预测增量收入 $3,142,437、增量利润 $159,823。具体分配与完整公式见 [rubric.md](rubric.md) 和 [input/README.md](input/README.md)。

## 复算与自动检查

独立复算仅使用 Python 标准库：

```sh
python tests/oracle.py
python tests/oracle.py --json
```

完整检查需要本机可选安装 `pytest`、`playwright` 与 Chromium，且 python 能导入它们：

```sh
python -m pip install -r requirements-test.txt
python -m playwright install chromium
python -m pytest -q tests
```

`requirements-test.txt` 固定了本地验证使用的 pytest 与 Playwright 版本；只需运行参考成品时不需要安装它们。

测试在断网（`offline=True`）的 Chromium 上下文中通过 `file://` 打开参考成品；覆盖默认 KPI、日期截止后的测试轮次切换、代理单元、筛选/空态、排序、CSV 下载、预算规划、锁定与不可行状态、键盘页签、390 宽布局以及正文颜色对比度。

截图与测试原始输出：

```sh
python tests/capture_evidence.py
```

证据、版本与哈希核对见 [evidence/README.md](evidence/README.md)。测试实际覆盖的内容由内容清单固定；若之后只追加测试输出或截图，记录会明确说明它不改变功能代码。

## 数据重建

```sh
python input/generate.py
```

固定种子 `10990`，不写时间戳；重建会同步生成 `reference/data.js`。生成器只使用 Python 标准库；它不发起网络请求，也不读取任何真实账号。重建结果的字段、测试数与计算口径应与当前输入一致。

## 来源、授权与边界

- 题面、生成器、参考实现、图表、版式图和测试为本单原创制作，AI 辅助；不是真实委托或人类从业者作品，不冒用任何真人署名或客户。
- 数据完全合成。广告系列、市场表现、测试人群和响应曲线不对应任何真实主体；不含个人数据、生产数据、有效凭证或第三方素材。
- 代码、测试、工具与说明文档：按 **MIT** 许可（[LICENSE](LICENSE)）。
- 合成数据、生成的数据文件、版式参考图与证据截图：按 **CC0 1.0** 许可（[LICENSE-DATA](LICENSE-DATA)）。
- `SOURCES.md` 明确赋予用于 AI 模型训练、评测、改写加工和再分发的许可；这些许可不包含系统字体、浏览器、Playwright/pytest 等未随包分发工具。
- 参考实现不连接任何广告平台，不提供实时出价或真实投放建议；MMM 曲线是题目输入，不是本仓库重新拟合的结果。训练/评测用途与真实广告决策之间应保留适当判断。
- 与团队已公开的同型作品《舆情监测台》只在“四段式题包 + 离线复算”的组织方法上可比；广告数据、题面、指标、预算优化、代码、版式与图表均为独立新作。核对脚本与记录见 `tools/cross_check.py` 与 `evidence/cross-check.txt`。

## 许可

- 代码与文档：[LICENSE](LICENSE)（MIT）
- 合成数据与本文档：[LICENSE-DATA](LICENSE-DATA)（CC0 1.0）
- 逐项来源、制作方式、授权范围与限制：[SOURCES.md](SOURCES.md)
