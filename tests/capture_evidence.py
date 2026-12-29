#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Capture the reference screenshots at the two contract viewports."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "reference" / "index.html"


def capture(browser, width: int, height: int, outdir: Path) -> list[Path]:
    context = browser.new_context(
        viewport={"width": width, "height": height},
        offline=True,
        reduced_motion="reduce",
        device_scale_factor=1,
    )
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on(
        "console",
        lambda message: errors.append(message.type + ": " + message.text)
        if message.type == "error"
        else None,
    )
    page.goto(INDEX.resolve().as_uri(), wait_until="load")
    page.wait_for_function("document.querySelectorAll('#campaign-body tr[data-campaign]').length === 60")
    page.wait_for_function("document.querySelector('#trend-chart-wrap svg') !== null")
    page.evaluate("document.fonts.ready")
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(250)

    suffix = f"{width}x{height}"
    paths = [
        outdir / f"review-{suffix}.png",
        outdir / f"review-{width}-full.png",
    ]
    page.screenshot(path=str(paths[0]))
    page.screenshot(path=str(paths[1]), full_page=True)

    page.get_by_role("tab", name="02 预算规划").click()
    page.wait_for_function("document.querySelector('#plan-revenue').dataset.value.length > 0")
    page.wait_for_function("document.querySelector('#plan-warning').hidden || document.querySelector('#plan-warning').textContent.length > 0")
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(250)
    plan_paths = [
        outdir / f"plan-{suffix}.png",
        outdir / f"plan-{width}-full.png",
    ]
    page.screenshot(path=str(plan_paths[0]))
    page.screenshot(path=str(plan_paths[1]), full_page=True)

    if errors:
        raise RuntimeError("browser errors while capturing: " + " | ".join(errors))
    context.close()
    return paths + plan_paths


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--outdir",
        default=str(ROOT / "evidence" / "screenshots"),
        help="screenshot directory (default: evidence/screenshots)",
    )
    args = parser.parse_args()
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    captured = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            captured.extend(capture(browser, 1440, 900, outdir))
            captured.extend(capture(browser, 390, 844, outdir))
        finally:
            browser.close()
    for path in captured:
        print(path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
