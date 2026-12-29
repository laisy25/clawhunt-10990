# 版式参考

`reference.png` 是本包的原创视觉方向板，源图为 `reference.svg`。它不是参考成品的截图，也不复刻任何真实品牌界面。

视觉系统：

- **纸面**：`#F1EBDE`；面板 `#FBF7EE`。
- **墨色**：`#102A25` 刊头与深色 KPI；正文 `#34433E`。
- **强调**：珊瑚 `#C9563F`（数据对比与当前计划变化）、金 `#AC7B2D`（花费）、青 `#1E665A`（平台口径/iROAS 对照）。
- **字体**：展示标题用系统衬线（Iowan/Palatino/Songti 等），界面用系统无衬线，数字用等宽；不加载外部字体。
- **规则**：无渐变、无发光、无圆角模板卡片；粗细分明的横线、轻面板、等宽数字、数据先于装饰。

重建：

```sh
python design/generate_reference.py   # 生成 reference.svg（仅标准库）
python design/render_reference.py     # 用本机 Playwright/Chromium 渲染 1440×1740 PNG
```

`reference.png` 与 `reference.svg` 均为原创；按 `LICENSE-DATA` 以 CC0 1.0 提供。
