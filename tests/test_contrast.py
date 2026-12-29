#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static contrast checks for the reference's text colour tokens."""
from __future__ import annotations

import re
from pathlib import Path

CSS = (Path(__file__).resolve().parents[1] / "reference" / "style.css").read_text(encoding="utf-8")


def token(name: str) -> str:
    match = re.search(r"--" + re.escape(name) + r":\s*(#[0-9a-fA-F]{6})", CSS)
    assert match, "missing CSS token --" + name
    return match.group(1)


def luminance(color: str) -> float:
    channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def ratio(foreground: str, background: str) -> float:
    high, low = sorted([luminance(foreground), luminance(background)], reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_text_tokens_meet_wcag_aa():
    paper = token("paper")
    panel = token("panel")
    ink = token("ink")
    ink_soft = token("ink-soft")
    muted = token("muted")
    cream = token("cream")
    coral_soft = token("coral-soft")
    gold_soft = token("gold-soft")

    pairs = [
        ("body text", ink, paper, 4.5),
        ("panel text", ink, panel, 4.5),
        ("secondary text on paper", ink_soft, paper, 4.5),
        ("secondary text on panel", ink_soft, panel, 4.5),
        ("muted text on paper", muted, paper, 4.5),
        ("muted text on panel", muted, panel, 4.5),
        ("cream text on ink", cream, ink, 4.5),
        ("badge on ink", "#f0b4a5", ink, 4.5),
        ("light badge on ink", gold_soft, ink, 4.5),
        ("iROAS flag", "#5a2319", coral_soft, 4.5),
        ("warning text", "#64271a", "#f1d5ca", 4.5),
        ("heat 0", "#552b22", "#efd8ce", 4.5),
        ("heat 1", "#403720", "#eadfbe", 4.5),
        ("heat 2", "#153b2d", "#c7d7c0", 4.5),
        ("heat 3", "#0c2b25", "#87afa1", 4.5),
        ("heat 4", "#fdf8ed", "#2f665c", 4.5),
        ("positive delta", "#2f6550", panel, 4.5),
        ("negative delta", "#973c2d", panel, 4.5),
        ("ink panel number", "#e1a08f", ink, 4.5),
    ]
    failures = [
        f"{label}: {ratio(fg, bg):.2f}:1 ({fg} on {bg})"
        for label, fg, bg, threshold in pairs
        if ratio(fg, bg) < threshold
    ]
    assert not failures, "\n".join(failures)


def test_chart_text_colour_meets_aa():
    # Chart labels use this colour on the panel background.
    assert ratio("#60675e", token("panel")) >= 4.5
