#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the original visual-reference board (SVG + rendered PNG).

The board is a direction artifact, not a screenshot of the reference product.
All copy, geometry and marks are authored for this package.
"""
from __future__ import annotations

import math
from pathlib import Path

DESIGN = Path(__file__).resolve().parent

PAPER = "#f1ebde"
PANEL = "#fbf7ee"
INK = "#102a25"
INK_SOFT = "#34433e"
MUTED = "#60675e"
LINE = "#d7cdbb"
CORAL = "#c9563f"
CORAL_DEEP = "#a9422f"
CORAL_SOFT = "#f0d9d1"
TEAL = "#1e665a"
GOLD = "#ac7b2d"
CREAM = "#f7f1e4"

SERIF = "'Iowan Old Style','Palatino Linotype','Noto Serif CJK SC','SimSun',Georgia,serif"
SANS = "'Avenir Next','Segoe UI','Microsoft YaHei','PingFang SC',sans-serif"
MONO = "'Cascadia Mono','SFMono-Regular',Consolas,'Liberation Mono',monospace"


def esc(text: str) -> str:
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, value, size=12, fill=INK, cls="sans", anchor="start", weight="400", spacing=None, extra=""):
    attrs = [
        f'x="{x}"',
        f'y="{y}"',
        f'font-family="{cls}"',
        f'font-size="{size}"',
        f'fill="{fill}"',
        f'text-anchor="{anchor}"',
        f'font-weight="{weight}"',
    ]
    if spacing is not None:
        attrs.append(f'letter-spacing="{spacing}"')
    if extra:
        attrs.append(extra)
    return f'<text {" ".join(attrs)}>{esc(value)}</text>'


def rect(x, y, w, h, fill, stroke=None, stroke_width=1, rx=0, opacity=None, extra=""):
    attrs = [
        f'x="{x}"',
        f'y="{y}"',
        f'width="{w}"',
        f'height="{h}"',
        f'fill="{fill}"',
        f'rx="{rx}"',
    ]
    if stroke:
        attrs.extend([f'stroke="{stroke}"', f'stroke-width="{stroke_width}"'])
    if opacity is not None:
        attrs.append(f'opacity="{opacity}"')
    if extra:
        attrs.append(extra)
    return f'<rect {" ".join(attrs)}/>'


def line(x1, y1, x2, y2, stroke=LINE, width=1, dash=None, opacity=None):
    attrs = [
        f'x1="{x1}"',
        f'y1="{y1}"',
        f'x2="{x2}"',
        f'y2="{y2}"',
        f'stroke="{stroke}"',
        f'stroke-width="{width}"',
    ]
    if dash:
        attrs.append(f'stroke-dasharray="{dash}"')
    if opacity is not None:
        attrs.append(f'opacity="{opacity}"')
    return f'<line {" ".join(attrs)}/>'


def polyline(points, stroke, width=2.2):
    point_text = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    return f'<polyline points="{point_text}" fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'


def label_value(x, y, label, value, value_size=16, label_size=7.5, anchor="start", value_fill=INK):
    return (
        text(x, y, label, label_size, MUTED, MONO, anchor, "700", "0.06em")
        + text(x, y + value_size + 2, value, value_size, value_fill, MONO, anchor, "700", "-0.03em")
    )


# ---------------------------------------------------------------- header + board

parts = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1740" viewBox="0 0 1440 1740">',
    "<title>增投台 · visual reference board</title>",
    "<desc>Original layout reference for the Incrementality Desk: an editorial trading-desk visual system, review and budget plan.</desc>",
    rect(0, 0, 1440, 1740, PAPER),
    rect(0, 0, 1440, 300, INK),
    line(64, 40, 1376, 40, CREAM, 1, opacity=0.24),
    rect(0, 294, 1440, 6, CORAL),
    text(64, 80, "INCREMENTALITY DESK  /  VISUAL REFERENCE  /  ISSUE 01", 11, "#b9cec7", MONO, weight="700", spacing="0.14em"),
    text(62, 190, "增投台", 102, CREAM, SERIF, weight="700", spacing="0.02em"),
    text(68, 230, "跨渠道投放复盘与增量预算再分配", 19, "#d5e2dd", SANS, spacing="0.03em"),
    text(1376, 78, "Q1 2026  /  84 DAYS", 11, "#b9cec7", MONO, "end", "700", "0.08em"),
    text(1376, 102, "5 MARKETS  ×  6 CHANNELS", 11, "#b9cec7", MONO, "end", "700", "0.08em"),
    rect(1178, 127, 198, 35, INK, CORAL, 1),
    text(1277, 150, "SYNTHETIC DATA", 10, "#f0b4a5", MONO, "middle", "700", "0.1em"),
    text(1376, 246, "EDITORIAL TRADING DESK  /  SELF-DRAWN SVG + CSS", 9, "#95ada5", MONO, "end", "700", "0.06em"),
]

# design principles and palette
parts += [
    text(64, 350, "DESIGN PRINCIPLES", 11, CORAL_DEEP, MONO, weight="700", spacing="0.12em"),
    text(64, 397, "编辑式交易台，而不是数据模板。", 35, INK, SERIF, weight="700"),
    text(64, 431, "米白纸面 / 深墨绿刊头 / 珊瑚强调 · 衬线标题 + 等宽数字 · 图表自绘，无渐变，无外部素材", 14, INK_SOFT, SANS),
    text(760, 340, "PALETTE", 9, MUTED, MONO, weight="700", spacing="0.12em"),
]
swatches = [
    ("PAPER", PAPER, "#d8cebb"),
    ("PANEL", PANEL, "#d8cebb"),
    ("INK", INK, "#d8cebb"),
    ("CORAL", CORAL, CORAL_DEEP),
    ("GOLD", GOLD, "#e5cf9f"),
    ("TEAL", TEAL, "#c7ded8"),
]
for index, (name, color, stroke) in enumerate(swatches):
    x = 760 + index * 102
    parts.append(rect(x, 352, 94, 28, color, stroke, 1))
    parts.append(text(x, 397, name, 8.5, MUTED, MONO, weight="700", spacing="0.06em"))
    parts.append(text(x, 412, color.upper(), 8, MUTED, MONO))

parts += [
    line(64, 448, 1376, 448, LINE, 1),
    text(64, 476, "01 / REVIEW", 11, CORAL_DEEP, MONO, weight="700", spacing="0.12em"),
    text(960, 476, "02 / PLAN", 11, CORAL_DEEP, MONO, weight="700", spacing="0.12em"),
    text(944, 476, "1440 DESKTOP", 9, MUTED, MONO, "end"),
    text(1376, 476, "1440 DESKTOP", 9, MUTED, MONO, "end"),
]

# ---------------------------------------------------------------- review frame

parts += [
    rect(64, 490, 880, 1134, PANEL, LINE, 1),
    rect(64, 490, 880, 78, INK),
    text(86, 522, "增投台", 28, CREAM, SERIF, weight="700", spacing="0.03em"),
    text(86, 543, "INCREMENTALITY DESK", 8, "#b9cec7", MONO, weight="700", spacing="0.1em"),
    text(226, 526, "01 复盘", 12, CREAM, SANS, weight="600", spacing="0.04em"),
    line(226, 539, 277, 539, CORAL, 3),
    text(302, 526, "02 预算规划", 12, "#9bb5ad", SANS, weight="500", spacing="0.04em"),
    text(922, 518, "84 DAYS  ·  5 MARKETS  ·  6 CHANNELS", 8, "#95ada5", MONO, "end", "700", "0.05em"),
    text(88, 591, "01 / REVIEW", 8, CORAL_DEEP, MONO, weight="700", spacing="0.12em"),
    text(88, 623, "先看清楚，再决定加投到哪里", 29, INK, SERIF, weight="700"),
    text(88, 646, "平台 ROAS 回答“被记了多少”，iROAS 回答“多投一元真正带回了多少”。", 11, INK_SOFT, SANS),
    rect(88, 664, 832, 64, "#fbf7ee", "#c9bea9", 1),
    line(88, 664, 920, 664, INK, 2),
]
filter_fields = [
    ("开始日期", "2026/01/05"),
    ("结束日期", "2026/03/29"),
    ("市场", "全部市场"),
    ("渠道", "全部渠道"),
    ("广告系列搜索", "例如 JP-PS-01"),
]
field_widths = [148, 148, 116, 128, 252]
cursor = 100
for (label, value), width in zip(filter_fields, field_widths):
    parts.append(text(cursor, 681, label, 7.5, INK_SOFT, MONO, weight="700", spacing="0.04em"))
    parts.append(text(cursor, 702, value, 10.5, INK if label != "广告系列搜索" else MUTED, SANS if label != "广告系列搜索" else MONO))
    if width < 200:
        parts.append(line(cursor, 710, cursor + width - 12, 710, LINE, 1))
    cursor += width

# KPI strip
kpis = [
    ("投放花费", "$3,037,310"),
    ("平台归因收入", "$12,844,226"),
    ("增量收入", "$8,220,567"),
    ("平台 ROAS", "4.23x"),
    ("增量 ROAS", "2.71x"),
    ("增量利润", "$415,328"),
]
for index, (label, value) in enumerate(kpis):
    x = 88 + index * 140
    fill = INK if index == 4 else PANEL
    value_fill = CREAM if index == 4 else INK
    top = CORAL if index == 4 else INK
    label_fill = "#c7dad3" if index == 4 else INK_SOFT
    parts.append(rect(x, 741, 132, 82, fill, INK if index == 4 else LINE, 1))
    parts.append(line(x, 741, x + 132, 741, top, 3))
    parts.append(text(x + 10, 760, label, 7.2, label_fill, MONO, weight="700", spacing="0.03em"))
    parts.append(text(x + 10, 791, value, 15.5, value_fill, MONO, weight="700", spacing="-0.03em"))
# proxy note
parts.append(text(90, 841, "单元校准：28 实测  ·  2 代理  ·  0 未校准；代理：日本·在线视频、澳大利亚·联盟营销", 8.2, MUTED, MONO))

# charts
parts += [
    rect(88, 856, 512, 274, "#fbf7ee", LINE, 1),
    rect(608, 856, 312, 274, "#fbf7ee", LINE, 1),
    text(104, 878, "FIG. 01", 7.2, CORAL_DEEP, MONO, weight="700", spacing="0.1em"),
    text(104, 899, "每日花费与收入", 17, INK, SERIF, weight="700"),
    text(582, 880, "USD / 日", 7, MUTED, MONO, "end"),
    text(104, 919, "花费", 7, INK_SOFT, MONO),
    line(128, 916, 148, 916, GOLD, 2.5),
    text(174, 919, "平台收入", 7, INK_SOFT, MONO),
    line(214, 916, 234, 916, TEAL, 2.5),
    text(260, 919, "增量收入", 7, INK_SOFT, MONO),
    line(300, 916, 320, 916, CORAL, 2.5),
    text(622, 878, "FIG. 02", 7.2, CORAL_DEEP, MONO, weight="700", spacing="0.1em"),
    text(622, 899, "渠道效率对照", 17, INK, SERIF, weight="700"),
    text(904, 880, "ROAS", 7, MUTED, MONO, "end"),
    rect(622, 912, 7, 7, TEAL),
    text(633, 919, "平台 ROAS", 7, INK_SOFT, MONO),
    rect(690, 912, 7, 7, CORAL),
    text(701, 919, "iROAS", 7, INK_SOFT, MONO),
]

# trend mini-chart grid and lines
plot_left, plot_right, plot_top, plot_bottom = 124, 582, 946, 1084
parts.append(rect(plot_left, plot_top, plot_right - plot_left, plot_bottom - plot_top, "none"))
for t in range(5):
    y = plot_top + (plot_bottom - plot_top) * t / 4
    value = 200000 * (4 - t) / 4
    parts.append(line(plot_left, y, plot_right, y, LINE, 1, "2 4" if t else None))
    parts.append(text(plot_left - 8, y + 3, "$" + ("0" if t == 4 else f"{int(value / 1000)}k"), 7.2, MUTED, MONO, "end"))
for index, date in enumerate(["01/05", "02/16", "03/29"]):
    x = plot_left + (plot_right - plot_left) * index / 2
    parts.append(text(x, plot_bottom + 17, date, 7.2, MUTED, MONO, "start" if index == 0 else "end" if index == 2 else "middle"))


def series_points(fn, count=40):
    result = []
    for i in range(count):
        x = plot_left + (plot_right - plot_left) * i / (count - 1)
        value = fn(i / (count - 1))
        y = plot_bottom - (value / 200000) * (plot_bottom - plot_top)
        result.append((x, y))
    return result


platform_pts = series_points(lambda p: 150000 + 9000 * math.sin(p * 2 * math.pi * 7) + 4500 * math.sin(p * 2 * math.pi * 13 + 0.5) - 6000 * p)
incremental_pts = series_points(lambda p: 98000 + 5500 * math.sin(p * 2 * math.pi * 7 + 0.3) + 3000 * math.sin(p * 2 * math.pi * 13) - 3500 * p)
spend_pts = series_points(lambda p: 36000 + 1800 * math.sin(p * 2 * math.pi * 7 + 0.2) + 700 * math.sin(p * 2 * math.pi * 17))
parts += [polyline(platform_pts, TEAL), polyline(incremental_pts, CORAL), polyline(spend_pts, GOLD, 2.0)]

# channel efficiency bars
roas = [
    ("品牌搜索", 7.25, 1.72),
    ("效果搜索", 4.61, 3.81),
    ("社交信息流", 3.42, 2.74),
    ("程序化展示", 2.33, 1.22),
    ("在线视频", 2.64, 1.69),
    ("联盟营销", 3.99, 2.90),
]
bar_left, bar_right, bar_top = 686, 886, 956
parts += [text(620, 946, "", 8, MUTED, MONO)]
for t in range(5):
    x = bar_left + (bar_right - bar_left) * t / 4
    parts.append(line(x, bar_top - 2, x, 1095, LINE, 1, "2 4" if t else None))
    parts.append(text(x, 1112, f"{t * 2}x", 7, MUTED, MONO, "middle"))
for index, (name, platform, incremental) in enumerate(roas):
    y = bar_top + index * 23
    parts.append(text(680, y + 11, name, 8, INK, SANS, weight="600"))
    parts.append(rect(bar_left, y + 2, (bar_right - bar_left) * platform / 8, 7, TEAL))
    parts.append(rect(bar_left, y + 11, (bar_right - bar_left) * incremental / 8, 7, CORAL))

# heatmap
parts += [
    rect(88, 1142, 832, 186, "#fbf7ee", LINE, 1),
    text(104, 1164, "FIG. 03", 7.2, CORAL_DEEP, MONO, weight="700", spacing="0.1em"),
    text(104, 1185, "市场 × 渠道增量效率", 17, INK, SERIF, weight="700"),
    text(904, 1166, "iROAS  ·  虚线单元为代理校准", 7, MUTED, MONO, "end"),
]
heat = [
    ("美国", ["1.90", "4.01", "2.90", "1.30", "1.77", "3.02"]),
    ("英国", ["1.56", "3.62", "2.59", "1.13", "1.61", "2.77"]),
    ("德国", ["1.90", "3.98", "3.01", "1.34", "1.90", "3.03"]),
    ("日本", ["1.51", "3.32", "2.21", "1.06", "1.55", "2.49"]),
    ("澳大利亚", ["1.98", "4.34", "3.25", "1.41", "2.02", "3.17"]),
]
heat_colors = {
    "US": ["#eadfbe", "#2f665c", "#c7d7c0", "#eadfbe", "#eadfbe", "#c7d7c0"],
    "UK": ["#eadfbe", "#c7d7c0", "#c7d7c0", "#eadfbe", "#eadfbe", "#c7d7c0"],
    "DE": ["#eadfbe", "#2f665c", "#c7d7c0", "#eadfbe", "#eadfbe", "#c7d7c0"],
    "JP": ["#eadfbe", "#c7d7c0", "#c7d7c0", "#eadfbe", "#eadfbe", "#c7d7c0"],
    "AU": ["#eadfbe", "#2f665c", "#c7d7c0", "#eadfbe", "#eadfbe", "#c7d7c0"],
}
codes = ["US", "UK", "DE", "JP", "AU"]
cell_left, cell_top = 174, 1206
cell_w, cell_h = 118, 22
channels = ["品牌", "效果", "社交", "程序", "视频", "联盟"]
parts.append(text(104, 1196, "市场", 7.5, INK_SOFT, MONO, weight="700"))
for index, channel in enumerate(channels):
    x = cell_left + index * cell_w
    parts.append(text(x + cell_w / 2, 1196, channel, 7.5, INK_SOFT, MONO, "middle", "700"))
for row_index, ((name, values), code) in enumerate(zip(heat, codes)):
    y = cell_top + row_index * cell_h
    parts.append(text(164, y + 14, name, 8, INK, MONO, "end", "700"))
    for col_index, value in enumerate(values):
        x = cell_left + col_index * cell_w
        fill = heat_colors[code][col_index]
        color = "#fdf8ed" if fill == "#2f665c" else INK
        parts.append(rect(x, y, cell_w - 2, cell_h - 2, fill))
        parts.append(text(x + (cell_w - 2) / 2, y + 14, value, 8, color, MONO, "middle", "700"))
        if (row_index == 3 and col_index == 4) or (row_index == 4 and col_index == 5):
            parts.append(rect(x + 2, y + 2, cell_w - 6, cell_h - 6, "none", CREAM, 1, extra='stroke-dasharray="3 2"'))
parts += [
    text(104, 1317, "<1.0", 7, MUTED, MONO),
    rect(128, 1311, 9, 6, "#efd8ce"),
    text(166, 1317, "1–2", 7, MUTED, MONO),
    rect(190, 1311, 9, 6, "#eadfbe"),
    text(228, 1317, "2–3", 7, MUTED, MONO),
    rect(252, 1311, 9, 6, "#c7d7c0"),
    text(290, 1317, "3–4", 7, MUTED, MONO),
    rect(314, 1311, 9, 6, "#87afa1"),
    text(352, 1317, "≥4.0", 7, MUTED, MONO),
    rect(386, 1311, 9, 6, "#2f665c"),
]

# table
parts += [
    rect(88, 1340, 832, 206, "#fbf7ee", LINE, 1),
    text(104, 1362, "FIG. 04", 7.2, CORAL_DEEP, MONO, weight="700", spacing="0.1em"),
    text(104, 1384, "广告系列明细", 17, INK, SERIF, weight="700"),
    rect(800, 1354, 100, 24, INK),
    text(850, 1370, "导出当前日级明细 CSV", 6.8, CREAM, MONO, "middle", "700"),
]
table_x, table_y = 100, 1394
table_w = 808
table_columns = [
    ("广告系列", 198),
    ("花费", 128),
    ("平台 ROAS", 108),
    ("iROAS", 100),
    ("增量收入", 138),
    ("增量利润", 136),
]
parts.append(rect(table_x, table_y, table_w, 24, INK))
cursor = table_x
for name, width in table_columns:
    align_right = name not in ("广告系列",)
    parts.append(text(cursor + width - 8 if align_right else cursor + 8, table_y + 16, name, 7, CREAM, MONO, "end" if align_right else "start", "600"))
    cursor += width
rows = [
    ("US-PS-01", "美国 · 效果搜索", "$226,806", "4.75x", "4.01x", "$910,108", "$155,440"),
    ("US-PS-02", "美国 · 效果搜索", "$177,936", "4.76x", "4.02x", "$714,730", "$122,251"),
    ("US-SO-01", "美国 · 社交信息流", "$174,974", "3.51x", "2.90x", "$508,267", "$38,498"),
    ("US-BS-01", "美国 · 品牌搜索", "$113,659", "7.49x", "1.90x", "$216,495", "−$22,731"),
    ("UK-PS-01", "英国 · 效果搜索", "$87,331", "4.31x", "3.59x", "$313,853", "$44,488"),
]
for row_index, row in enumerate(rows):
    y = table_y + 24 + row_index * 27
    parts.append(rect(table_x, y, table_w, 27, "#f4eee2" if row_index % 2 == 1 else PANEL))
    parts.append(line(table_x, y + 27, table_x + table_w, y + 27, "#e6ddcc", 1))
    parts.append(text(table_x + 8, y + 17, row[0], 8, INK, MONO, weight="700"))
    parts.append(text(table_x + 8, y + 27 - 2, "", 1, MUTED, MONO))
    parts.append(text(table_x + 92, y + 17, row[1], 7, MUTED, SANS))
    values = row[2:]
    widths = [128, 108, 100, 138, 136]
    cursor = table_x + 198
    for value, width in zip(values, widths):
        fill = INK
        if value.startswith("−"):
            fill = CORAL_DEEP
        parts.append(text(cursor + width - 8, y + 17, value, 7.5, fill, MONO, "end"))
        cursor += width
parts.append(text(104, 1596, "当前筛选下 60 个广告系列 · 按花费降序 · 表格可左右滑动", 7.2, MUTED, MONO))
parts.append(text(104, 1618, "Calibration: 28 exact / 2 proxy / 0 uncalibrated  ·  W2 completed 2026-03-29", 7.2, MUTED, MONO))

# ---------------------------------------------------------------- plan frame

parts += [
    rect(960, 490, 416, 1134, PANEL, LINE, 1),
    rect(960, 490, 416, 78, INK),
    text(982, 522, "增投台", 25, CREAM, SERIF, weight="700", spacing="0.03em"),
    text(982, 543, "BUDGET / 2026-04", 8, "#b9cec7", MONO, weight="700", spacing="0.1em"),
    text(1110, 526, "01 复盘", 10.5, "#9bb5ad", SANS, weight="500"),
    text(1176, 526, "02 预算规划", 10.5, CREAM, SANS, weight="600"),
    line(1176, 539, 1240, 539, CORAL, 3),
    text(982, 582, "02 / PLAN", 8, CORAL_DEEP, MONO, weight="700", spacing="0.12em"),
    text(982, 608, "锁定品牌词，", 21.5, INK, SERIF, weight="700"),
    text(982, 635, "把边际预算挪到更有效的地方", 21.5, INK, SERIF, weight="700"),
    text(982, 655, "响应曲线作为已校准输入 · 不重新拟合 MMM", 8.5, INK_SOFT, SANS),
]

# budget panel
parts += [
    rect(980, 668, 376, 176, INK),
    text(998, 690, "INPUT", 7, "#e1a08f", MONO, weight="700", spacing="0.1em"),
    text(998, 711, "4 月总预算", 13, CREAM, SANS, weight="600"),
    text(1340, 690, "约束内优化", 7, "#eadfbe", MONO, "end", "700"),
    text(1000, 745, "$1,160,000", 30, CREAM, MONO, weight="700", spacing="-0.04em"),
    line(1000, 766, 1336, 766, "#526b64", 3),
    line(1000, 766, 1182, 766, CORAL, 3),
    f'<circle cx="1182" cy="766" r="6" fill="{CREAM}"/>',
    text(1000, 784, "$810,000", 7, "#a9c0b8", MONO),
    text(1336, 784, "$1,495,000", 7, "#a9c0b8", MONO, "end"),
    text(1000, 806, "当前锁定 1 个渠道；锁定渠道保留现行计划预算", 7.5, "#b9cec7", SANS),
    rect(996, 817, 70, 20, INK, "#6d877f", 1),
    text(1031, 831, "恢复默认", 7, CREAM, MONO, "middle", "700"),
]

# plan stat cards
stats = [
    ("建议分配后的增量收入", "$3,142,437"),
    ("增量利润", "$159,823"),
    ("较当前计划的增量收入", "+$89,294"),
    ("锁定预算", "$180,000"),
]
stat_positions = [(980, 856), (1172, 856), (980, 926), (1172, 926)]
for (label, value), (x, y) in zip(stats, stat_positions):
    parts.append(rect(x, y, 184, 62, "#fbf7ee", LINE, 1))
    parts.append(line(x, y, x + 184, y, INK, 2))
    parts.append(text(x + 10, y + 17, label, 7, MUTED, MONO, weight="600"))
    parts.append(text(x + 10, y + 45, value, 18, INK, MONO, weight="700", spacing="-0.03em"))

# plan table
parts += [
    text(982, 1016, "PLAN TABLE", 7, CORAL_DEEP, MONO, weight="700", spacing="0.1em"),
    text(982, 1039, "渠道预算重分配", 17, INK, SERIF, weight="700"),
    text(1340, 1023, "金额 USD", 7, MUTED, MONO, "end"),
    rect(980, 1050, 376, 26, INK),
]
plan_cols = [("渠道", 112, "start"), ("锁定", 44, "start"), ("当前计划", 60, "end"), ("建议分配", 60, "end"), ("变化", 48, "end"), ("边际 iROAS", 52, "end")]
cursor = 980
for name, width, anchor in plan_cols:
    x = cursor + (width - 6 if anchor == "end" else 8)
    parts.append(text(x, 1067, name, 6.8, CREAM, MONO, anchor, "600"))
    cursor += width

plan_rows = [
    ("品牌搜索", "锁定", "$180,000", "$180,000", "$0", "0.90x", True),
    ("效果搜索", "可调", "$340,000", "$423,887", "+$83,887", "1.67x", False),
    ("社交信息流", "可调", "$280,000", "$301,347", "+$21,347", "1.67x", False),
    ("程序化展示", "可调", "$140,000", "$80,000", "−$60,000", "1.12x", False),
    ("在线视频", "可调", "$105,000", "$65,000", "−$40,000", "1.32x", False),
    ("联盟营销", "可调", "$115,000", "$109,767", "−$5,233", "1.67x", False),
]
for row_index, row in enumerate(plan_rows):
    y = 1076 + row_index * 39
    locked = row[6]
    parts.append(rect(980, y, 376, 39, "#f8eeea" if locked else ("#f4eee2" if row_index % 2 == 1 else PANEL)))
    parts.append(line(980, y + 39, 1356, y + 39, "#e6ddcc", 1))
    parts.append(text(990, y + 16, row[0], 8, INK, SANS, weight="700"))
    if locked:
        parts.append(text(990, y + 29, "LOCKED", 5.8, CORAL_DEEP, MONO, weight="700", spacing="0.04em"))
    parts.append(rect(1104, y + 12, 9, 9, "none", CORAL if locked else "#b6aa93", 1))
    if locked:
        parts.append(line(1106, y + 15, 1110, y + 19, CORAL_DEEP, 1.5))
        parts.append(line(1110, y + 19, 1115, y + 14, CORAL_DEEP, 1.5))
    parts.append(text(1190, y + 23, row[2], 7.2, INK, MONO, "end"))
    parts.append(text(1250, y + 23, row[3], 7.2, INK, MONO, "end", "700"))
    parts.append(text(1298, y + 23, row[4], 7.2, CORAL_DEEP if row[4].startswith("−") else INK, MONO, "end"))
    parts.append(text(1350, y + 23, row[5], 7.2, INK, MONO, "end"))

# response curve table
parts += [
    text(982, 1344, "RESPONSE CURVES", 7, CORAL_DEEP, MONO, weight="700", spacing="0.1em"),
    text(1340, 1344, "R(B) = S × (1 − exp(−B / K))", 7, MUTED, MONO, "end"),
    rect(980, 1354, 376, 22, "#34433e"),
    text(990, 1369, "渠道", 6.5, CREAM, MONO, "600"),
    text(1210, 1369, "S（增量收入上限）", 6.5, CREAM, MONO, "end", "600"),
    text(1348, 1369, "K（半饱和花费）", 6.5, CREAM, MONO, "end", "600"),
]
curve_rows = [
    ("品牌搜索", "$440,000", "$180,000"),
    ("效果搜索", "$1,980,000", "$340,000"),
    ("社交信息流", "$1,375,000", "$280,000"),
    ("程序化展示", "$277,000", "$140,000"),
    ("在线视频", "$258,000", "$105,000"),
    ("联盟营销", "$500,000", "$115,000"),
]
for index, (name, s_value, k_value) in enumerate(curve_rows):
    y = 1376 + index * 20
    parts.append(rect(980, y, 376, 20, "#f4eee2" if index % 2 == 1 else PANEL))
    parts.append(line(980, y + 20, 1356, y + 20, "#e6ddcc", 1))
    parts.append(text(990, y + 14, name, 7.4, INK, SANS))
    parts.append(text(1210, y + 14, s_value, 7.4, INK, MONO, "end"))
    parts.append(text(1348, y + 14, k_value, 7.4, INK, MONO, "end"))
parts += [
    text(982, 1534, "目标：总预算固定时最大化 ΣR_c(B_c)。锁定渠道保留现行预算，", 7.2, INK_SOFT, SANS),
    text(982, 1550, "未锁定渠道在上下限内按等边际收益重新分配；不可行时明确报错。", 7.2, INK_SOFT, SANS),
    line(980, 1568, 1356, 1568, LINE, 1),
    text(982, 1588, "CURRENT PLAN   $3,053,142  /  +$89,294", 7.2, MUTED, MONO, weight="600"),
    text(982, 1608, "历史口径用实测，前瞻曲线只用于规划，不混加。", 7.2, MUTED, SANS),
]

# ---------------------------------------------------------------- board footer

parts += [
    line(64, 1652, 1376, 1652, LINE, 1),
    text(64, 1688, "VISUAL REFERENCE  /  EDITORIAL TRADING DESK  /  SELF-DRAWN SVG + CSS  /  NO EXTERNAL IMAGERY", 8.8, MUTED, MONO, weight="700", spacing="0.06em"),
    text(1376, 1688, "增投台 · 2026 Q1", 16, INK, SERIF, "end", "700"),
    text(64, 1714, "Direction, not a pixel-for-pixel contract. The reference implementation carries this system into interactive states.", 8.8, MUTED, SANS),
    "</svg>",
]

OUT = DESIGN / "reference.svg"
with OUT.open("w", encoding="utf-8", newline="\n") as handle:
    handle.write("\n".join(parts) + "\n")
print(f"wrote {OUT} ({OUT.stat().st_size:,} bytes)")
