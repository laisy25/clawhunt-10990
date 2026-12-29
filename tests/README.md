# 自动检查

## 环境

- Python 3.10+；参考数据生成与 `oracle.py` 只用标准库。
- 完整浏览器测试另需 `pytest`、`playwright` 和 Chromium。它们不随包分发。

```sh
python -m pip install -r requirements-test.txt
python -m playwright install chromium
```

## 命令

在仓库根运行：

```sh
python tests/oracle.py
python tests/oracle.py --json
python -m pytest -q tests
python tests/capture_evidence.py
```

测试使用 `offline=True` 的 Playwright 上下文，通过 `file://` 打开 `reference/index.html`，不访问局域网或互联网。`capture_evidence.py` 在 1440×900 与 390×844 生成复盘/规划截图。

## 覆盖范围

| 文件 | 内容 |
|---|---|
| `oracle.py` | 独立读取 CSV：取测试、算因子、按日期截止切换 W1/W2、缺测代理、聚合指标、预算二分优化 |
| `test_oracle.py` | 数据规模、因子公式、代理权重、默认锚点、W1/W2 切换、预算可行性与等边际、筛选和空态 |
| `test_dashboard.py` | 浏览器默认 KPI、日期切换、代理单元、排序、搜索空态、CSV 下载、规划器、锁定/不可行、390 宽、键盘页签、离线请求 |
| `test_contrast.py` | 说明文字的 CSS 颜色 token 对比度（AA）与热力色阶 |

`test_dashboard.py` 的期望值来自 `oracle.py`，不读取页面计算模块，也不把页面结果当期望值。`python -m pytest -q tests` 的结果、oracle 输出与截图记录在 `../evidence/`。

## 版本与证据

`evidence/tests.txt` 记录测试实际覆盖的内容清单哈希；`evidence/manifest.json` 是 `tools/manifest.py` 对功能与文档文件的逐文件 SHA-256 清单。若之后仅补记测试日志/截图，代码与数据不变，清单仍能验证；若有功能改动，应重新运行测试并更新证据。

Playwright、Chromium 与 pytest 的版本会随环境变化。`evidence/tests.txt` 会记录本地实际版本；测试不依赖某个特定 Chromium 小版本。
