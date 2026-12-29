#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render design/reference.svg to the 1440×1740 reference PNG."""
from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "design"


def main() -> None:
    svg = (DESIGN / "reference.svg").read_text(encoding="utf-8")
    html = (
        "<!doctype html><html><head><meta charset='utf-8'><style>"
        "html,body{margin:0;padding:0;background:#f1ebde}"
        "svg{display:block}*{box-sizing:border-box}"
        "</style></head><body>"
        + svg
        + "</body></html>"
    )
    output = DESIGN / "reference.png"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 1740}, device_scale_factor=1)
        page.set_content(html, wait_until="load")
        page.wait_for_timeout(250)
        size = page.evaluate("({width: document.documentElement.scrollWidth, height: document.documentElement.scrollHeight})")
        if size != {"width": 1440, "height": 1740}:
            raise RuntimeError(f"unexpected reference size: {size}")
        page.screenshot(path=str(output), full_page=True)
        browser.close()
    print(f"wrote {output} ({output.stat().st_size:,} bytes, 1440×1740)")


if __name__ == "__main__":
    main()
