#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Browser-level checks for the offline reference dashboard.

The expected numbers come from tests/oracle.py, which reads only the CSV
inputs.  The browser is launched offline and the page is loaded through
file://, matching the documented clean-room startup path.
"""
from __future__ import annotations

import csv
import io
import math
import sys
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oracle

ROOT = Path(__file__).resolve().parents[1]
INDEX_URI = (ROOT / "reference" / "index.html").resolve().as_uri()
CHANNELS = oracle.CHANNELS


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        yield browser
        browser.close()


@pytest.fixture(scope="module")
def data():
    return oracle.load_inputs()


def new_page(browser, width=1440, height=900):
    context = browser.new_context(
        viewport={"width": width, "height": height},
        offline=True,
        accept_downloads=True,
    )
    page = context.new_page()
    errors = []
    requests = []
    page.on("pageerror", lambda exc: errors.append("pageerror: " + str(exc)))
    page.on(
        "console",
        lambda message: errors.append("console " + message.type + ": " + message.text)
        if message.type == "error"
        else None,
    )
    page.on("request", lambda request: requests.append(request.url))
    page.goto(INDEX_URI, wait_until="load")
    page.wait_for_function("document.querySelectorAll('#campaign-body tr[data-campaign]').length === 60")
    return context, page, errors, requests


def summary_for(data, start, end, market="", channel="", search=""):
    data["_factor_map"] = oracle.factor_map(data, end)
    return oracle.aggregate(data, start, end, market, channel, search)


def kpi(page, key):
    raw = page.locator('[data-kpi="' + key + '"]').get_attribute("data-value")
    return None if raw in (None, "") else float(raw)


def assert_close(actual, expected, tolerance, label):
    assert actual is not None, label + " is missing"
    assert math.isclose(actual, expected, abs_tol=tolerance), f"{label}: {actual} != {expected}"


def set_date(page, selector, value):
    page.locator(selector).fill(value)
    page.locator(selector).dispatch_event("change")


def set_slider(page, value):
    page.locator("#total-budget").evaluate(
        "(el, value) => { el.value = value; el.dispatchEvent(new Event('input', {bubbles: true})); }",
        str(value),
    )


def assert_clean(errors, requests):
    assert not errors, "\n".join(errors)
    assert requests, "expected at least the local document request"
    assert all(url.startswith("file://") for url in requests), [u for u in requests if not u.startswith("file://")]


def test_default_review_matches_oracle(browser, data):
    context, page, errors, requests = new_page(browser)
    try:
        expected = oracle.full_summary(data)["metrics"]

        assert page.title() == "增投台 · Incrementality Desk"
        assert page.locator("#campaign-body tr[data-campaign]").count() == 60
        assert page.locator(".kpi").count() == 6
        assert page.locator("[data-chart='heatmap'] td.heat-cell").count() == 30
        assert page.locator("#trend-chart-wrap svg").count() == 1
        assert page.locator("#efficiency-chart-wrap svg").count() == 1

        assert_close(kpi(page, "spend"), expected["spend"], 0.05, "spend")
        assert_close(kpi(page, "platform_revenue"), expected["platform_revenue"], 0.05, "platform revenue")
        assert_close(kpi(page, "incremental_revenue"), expected["incremental_revenue"], 0.05, "incremental revenue")
        assert_close(kpi(page, "platform_roas"), expected["platform_roas"], 1e-5, "platform ROAS")
        assert_close(kpi(page, "iroas"), expected["iroas"], 1e-5, "iROAS")
        assert_close(kpi(page, "incremental_profit"), expected["incremental_profit"], 0.05, "incremental profit")

        assert "5,040" in page.locator("#result-count").inner_text()
        assert page.locator("#cutoff-note").get_attribute("data-round") == "W2"
        assert page.locator("#cutoff-note").get_attribute("data-end") == "2026-03-29"
        assert page.locator("#calibration-note").get_attribute("data-exact") == "28"
        assert page.locator("#calibration-note").get_attribute("data-proxy") == "2"
        assert page.locator("#calibration-note").get_attribute("data-uncalibrated") == "0"
        assert "日本·在线视频" in page.locator("#calibration-note").inner_text()
        assert "澳大利亚·联盟营销" in page.locator("#calibration-note").inner_text()
        assert page.locator("#export-detail").is_enabled()
        assert page.locator("#cutoff-note").inner_text() == "校准批次 W2 · 截至 2026-03-29"
        assert page.locator("#range-note").inner_text() == "2026-01-05 → 2026-03-29"
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
        assert_clean(errors, requests)
    finally:
        context.close()


def test_date_as_of_selection_and_proxy_cell(browser, data):
    context, page, errors, requests = new_page(browser)
    try:
        set_date(page, "#date-end", "2026-01-31")
        page.wait_for_function("document.querySelector('#cutoff-note').dataset.round === 'W1'")
        jan = summary_for(data, "2026-01-05", "2026-01-31")
        assert_close(kpi(page, "iroas"), jan["iroas"], 1e-5, "January iROAS")
        assert page.locator("#cutoff-note").get_attribute("data-end") == "2025-12-21"
        assert "校准批次 W1" in page.locator("#cutoff-note").inner_text()
        assert page.locator("#calibration-note").get_attribute("data-proxy") == "2"

        # Mar 28 still uses the previous completed test wave; Mar 29 uses W2.
        set_date(page, "#date-end", "2026-03-28")
        page.wait_for_function("document.querySelector('#cutoff-note').dataset.round === 'W1'")
        set_date(page, "#date-end", "2026-03-29")
        page.wait_for_function("document.querySelector('#cutoff-note').dataset.round === 'W2'")
        assert "W2" in page.locator("#cutoff-note").inner_text()

        page.locator("#market-filter").select_option("JP")
        page.locator("#channel-filter").select_option("online_video")
        page.wait_for_function("document.querySelector('#calibration-note').dataset.proxy === '1'")
        jp_video = summary_for(data, "2026-01-05", "2026-03-29", market="JP", channel="online_video")
        assert page.locator("#result-count").inner_text().startswith("168 条")
        assert_close(kpi(page, "iroas"), jp_video["iroas"], 1e-5, "JP video iROAS")
        assert page.locator("#calibration-note").get_attribute("data-exact") == "0"
        assert page.locator("#calibration-note").get_attribute("data-proxy") == "1"
        assert page.locator("[data-chart='heatmap'] td.heat-cell").count() == 1
        assert page.locator("[data-chart='heatmap'] td[data-source='proxy']").count() == 1
        assert_clean(errors, requests)
    finally:
        context.close()


def test_sort_search_empty_state_and_csv_export(browser, data):
    context, page, errors, requests = new_page(browser)
    try:
        # Sort by iROAS descending, then ascending.
        page.locator('#campaign-table button[data-sort="iroas"]').click()
        page.wait_for_function(
            "document.querySelector('#campaign-table th[aria-sort=\"descending\"] button')?.dataset.sort === 'iroas'"
        )
        base = summary_for(data, "2026-01-05", "2026-03-29")
        expected_desc = sorted(base["campaigns"], key=lambda c: c["iroas"], reverse=True)
        dom_desc = page.locator("#campaign-body tr[data-campaign]").evaluate_all(
            "rows => rows.slice(0, 8).map(row => row.dataset.campaign)"
        )
        assert dom_desc == [c["campaign_id"] for c in expected_desc[:8]]
        page.locator('#campaign-table button[data-sort="iroas"]').click()
        page.wait_for_function(
            "document.querySelector('#campaign-table th[aria-sort=\"ascending\"] button')?.dataset.sort === 'iroas'"
        )
        expected_asc = sorted(base["campaigns"], key=lambda c: c["iroas"])
        dom_asc = page.locator("#campaign-body tr[data-campaign]").evaluate_all(
            "rows => rows.slice(0, 8).map(row => row.dataset.campaign)"
        )
        assert dom_asc == [c["campaign_id"] for c in expected_asc[:8]]

        # Search miss: zero KPIs, empty table, disabled export and empty charts.
        page.locator("#campaign-search").fill("NO-SUCH-CAMPAIGN")
        page.wait_for_function("document.querySelector('#result-count').textContent.includes('没有符合')")
        assert page.locator("#campaign-body").inner_text().strip() == "没有匹配的广告系列"
        assert page.locator("#export-detail").is_disabled()
        assert page.locator("#trend-empty").is_visible()
        assert page.locator("#efficiency-empty").is_visible()
        assert page.locator("#heatmap-empty").is_visible()
        assert page.locator("#trend-chart-wrap svg").count() == 0
        assert kpi(page, "spend") is None

        # Reset and export a filtered daily detail file.
        page.locator("#reset-filters").click()
        page.wait_for_function("document.querySelector('#campaign-body tr[data-campaign]') !== null")
        set_date(page, "#date-start", "2026-03-01")
        page.locator("#market-filter").select_option("DE")
        page.locator("#channel-filter").select_option("paid_social")
        page.wait_for_function("document.querySelector('#result-count').textContent.includes('58 条')")
        filtered = summary_for(data, "2026-03-01", "2026-03-29", market="DE", channel="paid_social")
        assert filtered["row_count"] == 58

        with page.expect_download() as download_info:
            page.locator("#export-detail").click()
        download = download_info.value
        assert download.suggested_filename == "incrementality-detail.csv"
        content = Path(download.path()).read_text(encoding="utf-8-sig")
        rows = list(csv.DictReader(io.StringIO(content)))
        assert len(rows) == 58
        assert rows[0]["date"] == "2026-03-01"
        assert rows[-1]["date"] == "2026-03-29"
        assert rows[0]["market"] == "DE"
        assert rows[0]["channel"] == "paid_social"
        assert rows[0]["factor_source"] == "exact"
        assert {"date", "spend_usd", "factor_value", "incremental_revenue_usd"} <= set(rows[0])
        assert math.isclose(
            sum(float(row["spend_usd"]) for row in rows),
            filtered["spend"],
            abs_tol=0.05,
        )
        assert_clean(errors, requests)
    finally:
        context.close()


def test_budget_planner_matches_oracle_and_handles_infeasible(browser, data):
    context, page, errors, requests = new_page(browser)
    try:
        page.get_by_role("tab", name="02 预算规划").click()
        page.wait_for_function("!document.querySelector('#panel-plan').hidden")
        assert page.locator("#lock-brand_search").is_checked()
        assert page.locator("input[data-lock]:checked").count() == 1
        assert page.locator("#total-budget-value").get_attribute("data-value") == "1160000"
        assert page.locator("#total-budget-value").inner_text() == "$1,160,000"
        assert page.locator("#plan-warning").is_hidden()

        plan = oracle.optimize_budget(
            data["curves"], data["budget"], data["config"]["default_locked_channels"], 1160000, data["config"]["gross_margin"]
        )
        assert plan["feasible"]
        assert_close(float(page.locator("#plan-revenue").get_attribute("data-value")), plan["revenue"], 0.05, "plan revenue")
        assert_close(float(page.locator("#plan-profit").get_attribute("data-value")), plan["profit"], 0.05, "plan profit")
        for channel in CHANNELS:
            expected_row = next(row for row in plan["rows"] if row["channel"] == channel)
            cell = page.locator(f'[data-plan-channel="{channel}"] [data-plan="recommended"]')
            assert_close(float(cell.get_attribute("data-value")), expected_row["recommended"], 0.02, channel + " recommended")
            assert page.locator(f'[data-plan-channel="{channel}"]').evaluate(
                "el => el.classList.contains('is-locked')"
            ) == expected_row["locked"]

        # Unlock brand search: recommendation changes and must still obey the total.
        page.locator("#lock-brand_search").uncheck()
        page.wait_for_function(
            "document.querySelector('[data-plan-channel=\"brand_search\"] [data-plan=\"recommended\"]').dataset.value !== '180000'"
        )
        unlocked = oracle.optimize_budget(
            data["curves"], data["budget"], [], 1160000, data["config"]["gross_margin"]
        )
        assert_close(
            float(page.locator('[data-plan-channel="brand_search"] [data-plan="recommended"]').get_attribute("data-value")),
            unlocked["allocation"]["brand_search"],
            0.02,
            "unlocked brand recommendation",
        )
        assert page.locator("#lock-brand_search").is_checked() is False

        # Re-lock and move below the locked-plus-floor feasibility boundary.
        page.locator("#lock-brand_search").check()
        set_slider(page, 820000)
        page.wait_for_function("!document.querySelector('#plan-warning').hidden")
        assert "低于" in page.locator("#plan-warning").inner_text()
        assert page.locator("#plan-revenue").get_attribute("data-value") == ""
        assert page.locator("#plan-profit").get_attribute("data-value") == ""
        assert page.locator("#plan-lift").get_attribute("data-value") == ""
        assert page.locator('[data-plan-channel="paid_search"] [data-plan="recommended"]').inner_text() == "—"

        # At the floor total, disabling the brand lock makes the same total feasible.
        page.locator("#lock-brand_search").uncheck()
        set_slider(page, 810000)
        page.wait_for_function("document.querySelector('#plan-warning').hidden")
        floor_plan = oracle.optimize_budget(
            data["curves"], data["budget"], [], 810000, data["config"]["gross_margin"]
        )
        assert floor_plan["feasible"]
        assert_close(
            float(page.locator("#plan-revenue").get_attribute("data-value")),
            floor_plan["revenue"],
            0.05,
            "floor-plan revenue",
        )
        for channel in CHANNELS:
            cell = page.locator(f'[data-plan-channel="{channel}"] [data-plan="recommended"]')
            assert_close(float(cell.get_attribute("data-value")), floor_plan["allocation"][channel], 0.02, channel + " floor recommendation")

        page.locator("#reset-plan").click()
        page.wait_for_function("document.querySelector('#plan-warning').hidden")
        assert page.locator("#total-budget-value").get_attribute("data-value") == "1160000"
        assert page.locator("#lock-brand_search").is_checked()
        assert_close(
            float(page.locator("#plan-revenue").get_attribute("data-value")),
            plan["revenue"],
            0.05,
            "reset plan revenue",
        )
        assert_clean(errors, requests)
    finally:
        context.close()


def test_mobile_layout_keyboard_tabs_and_dom_labels(browser, data):
    context, page, errors, requests = new_page(browser, width=390, height=844)
    try:
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
        assert page.locator(".kpi").count() == 6
        assert page.get_by_label("开始日期").is_visible()
        assert page.get_by_role("combobox", name="市场", exact=True).is_visible()
        assert page.get_by_role("combobox", name="渠道", exact=True).is_visible()
        assert page.get_by_role("searchbox", name="广告系列搜索", exact=True).is_visible()
        heat_table = page.locator("#heatmap table")
        assert heat_table.locator("td.heat-cell").count() == 30
        assert page.evaluate(
            "document.querySelector('#heatmap table').getBoundingClientRect().width <= document.querySelector('#heatmap').clientWidth + 1"
        )
        assert page.locator("#campaign-body tr[data-campaign]").count() == 60
        assert page.locator("#result-count").inner_text().startswith("5,040 条")

        # Keyboard arrow navigation on the tablist.
        page.locator("#tab-review").focus()
        page.locator("#tab-review").press("ArrowRight")
        page.wait_for_function("!document.querySelector('#panel-plan').hidden")
        assert page.locator("#tab-plan").get_attribute("aria-selected") == "true"
        assert page.locator("#panel-review").is_hidden()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
        assert page.locator("#plan-warning").is_hidden()
        assert page.locator("#plan-revenue").get_attribute("data-value") != ""
        assert page.locator("#plan-table tbody tr").count() == 6
        assert page.evaluate(
            "document.querySelector('.table-scroll--plan').scrollWidth <= document.querySelector('.table-scroll--plan').clientWidth + 1"
        )
        assert page.locator("#plan-table thead").evaluate(
            "el => getComputedStyle(el).position === 'absolute'"
        )

        page.locator("#tab-plan").press("ArrowLeft")
        page.wait_for_function("!document.querySelector('#panel-review').hidden")
        assert page.locator("#tab-review").get_attribute("aria-selected") == "true"
        assert page.locator("#tab-review").evaluate("el => document.activeElement === el")

        # A 390px viewport must also fit the plan cards without page overflow.
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
        assert_clean(errors, requests)
    finally:
        context.close()
