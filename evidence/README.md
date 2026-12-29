# 证据与复核

本目录保存参考成品在**给定内容版本**上的实际验证输出。测试记录、oracle 结果、截图和指纹都是证据，不是新的功能实现；它们不改变 `evidence/` 之外的文件。

## 版本

- 实际测试的 Git 提交：`914172a90c384d9916b60be768f276378ec91636`
- 覆盖的功能/数据/文档内容清单：`bf2381ef63eee3d9378a9b2c9fcff8fdeb38922719d6b55ee18e61e821dee337`（40 个文件；清单在 `evidence/` 之外，因而本目录的日志不改变清单）
- 测试时间：2026-12-29T14:10:36+08:00
- 运行环境：Python 3.14.0、pytest 9.2.0、Playwright 1.62.0、Chromium 151.0.7922.34
- 命令：`python -m pytest -q tests`，结果 `13 passed`，退出码 0

之后若只新增本目录的日志或截图，功能内容清单仍相同；可用下面的命令核对：

```sh
python tools/manifest.py --check evidence/manifest.json
```

若功能文件或数据改变，清单校验会失败，此时必须重新测试并更新证据。

## 文件

| 文件 | 说明 |
|---|---|
| `tests.txt` | 测试提交、内容清单、环境、命令和原始 pytest 输出 |
| `oracle.txt` | `python tests/oracle.py` 的独立复算输出 |
| `oracle.json` | 同一复算的机器可读版本 |
| `identify.txt` | 题面与输入数据的 SHA-256 指纹 |
| `manifest.json` | 40 个功能文件的逐文件 SHA-256 与根哈希 |
| `cross-check.txt` | 与两个公开团队作品的逐文件哈希对照：`10718`（舆情看板）与 `9836`（网页游戏）；只比较可公开访问的文件 |
| `screenshots/` | 1440×900 与 390×844、复盘/规划、视口/整页截图 |

## 重新产生

在仓库根运行：

```sh
python -m pytest -q tests
python tests/oracle.py
python tests/oracle.py --json
python tests/capture_evidence.py
python tools/identify.py
python tools/manifest.py --out evidence/manifest.json
```

`tests/capture_evidence.py` 使用离线浏览器上下文打开 `reference/index.html`；截图前的数据与默认筛选与测试一致。

## 对照与边界

- `tests.txt` 中的提交是功能内容提交。后续提交若只包含 `evidence/` 的日志/截图，功能文件不变；交付说明会给出最终提交号。
- `cross-check.txt` 只说明没有逐字节相同的**实质性文件**；许可证标准文本、缓存和生成的证据未纳入。它不能代替对场景、机制和数据的语义判断；本包的广告数据、增量口径、预算优化、题面和视觉是独立设计。
- 截图只证明视觉呈现与当前版本；数值以 `oracle.json` 和测试断言为准。
- 这些记录不包含客户账号、生产数据、个人数据或凭据；`evidence/` 也不包含投标报价与内部评审信息。
