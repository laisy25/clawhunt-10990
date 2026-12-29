#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic generator for the Incrementality Desk dataset.

Only the Python standard library is used.  Running this file rewrites the
CSV inputs and reference/data.js; it contains no timestamps, and repeated runs
produce byte-identical files.
"""
from __future__ import annotations

import csv
import json
import math
import random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "input"
REFERENCE = ROOT / "reference"
SEED = 10990
START = date(2026, 1, 5)
END = date(2026, 3, 29)

MARKETS = [
    ("US", "美国", 0.44, "USD", 1.00),
    ("UK", "英国", 0.17, "GBP", 0.96),
    ("DE", "德国", 0.16, "EUR", 1.02),
    ("JP", "日本", 0.15, "JPY", 0.94),
    ("AU", "澳大利亚", 0.08, "AUD", 1.04),
]
MARKET_ORDER = {m[0]: i for i, m in enumerate(MARKETS)}
MARKET_CVR = {"US": 1.00, "UK": 0.98, "DE": 1.02, "JP": 0.96, "AU": 1.02}
MARKET_AOV = {"US": 1.00, "UK": 0.94, "DE": 0.99, "JP": 0.90, "AU": 1.05}
MARKET_FACTOR = {"US": 1.00, "UK": 0.96, "DE": 1.02, "JP": 0.93, "AU": 1.04}

CHANNELS = [
    # code, label, daily spend USD, CPC, CTR, CVR, AOV, factor, test ROAS
    ("brand_search", "品牌搜索", 5500, 2.10, 0.075, 0.120, 130.0, 0.240, 7.43),
    ("paid_search", "效果搜索", 11000, 1.25, 0.035, 0.058, 101.3, 0.820, 4.70),
    ("paid_social", "社交信息流", 8500, 0.80, 0.012, 0.029, 96.6, 0.780, 3.50),
    ("programmatic", "程序化展示", 4200, 0.50, 0.0035, 0.0105, 114.3, 0.520, 2.40),
    ("online_video", "在线视频", 3200, 0.95, 0.0040, 0.017, 150.9, 0.640, 2.70),
    ("affiliate", "联盟营销", 4000, 0.60, 0.020, 0.030, 82.0, 0.710, 4.10),
]
CHANNEL_ORDER = {c[0]: i for i, c in enumerate(CHANNELS)}
CHANNEL_BY_CODE = {c[0]: c for c in CHANNELS}
CHANNEL_CODE = {
    "brand_search": "BS",
    "paid_search": "PS",
    "paid_social": "SO",
    "programmatic": "PR",
    "online_video": "VD",
    "affiliate": "AF",
}

CURRENCY_BASE = {"USD": 1.0, "GBP": 0.79, "EUR": 0.92, "JPY": 150.0, "AUD": 1.52}
MISSING_TEST_CELLS = {("AU", "affiliate"), ("JP", "online_video")}

ROUNDS = [
    ("W1", date(2025, 11, 24), date(2025, 12, 21), 0.94),
    ("W2", date(2026, 3, 2), date(2026, 3, 29), 1.03),
]

CURVES = {
    "brand_search": {"S": 440000, "K": 180000, "min": 150000, "max": 220000},
    "paid_search": {"S": 1980000, "K": 340000, "min": 240000, "max": 440000},
    "paid_social": {"S": 1375000, "K": 280000, "min": 200000, "max": 380000},
    "programmatic": {"S": 277000, "K": 140000, "min": 80000, "max": 170000},
    "online_video": {"S": 258000, "K": 105000, "min": 65000, "max": 135000},
    "affiliate": {"S": 500000, "K": 115000, "min": 75000, "max": 150000},
}
BUDGET_PLAN = {
    "brand_search": 180000,
    "paid_search": 340000,
    "paid_social": 280000,
    "programmatic": 140000,
    "online_video": 105000,
    "affiliate": 115000,
}
CONFIG = {
    "analysis_start": START.isoformat(),
    "analysis_end": END.isoformat(),
    "gross_margin": 0.42,
    "budget_plan_month": "2026-04",
    "default_locked_channels": ["brand_search"],
}
WEEKDAY_FACTOR = [1.04, 1.03, 1.02, 1.01, 0.98, 0.92, 0.90]


def money(value: float, currency: str) -> float | int:
    if currency == "JPY":
        return int(round(value))
    return round(value, 2)


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def make_fx(rng: random.Random) -> list[dict]:
    rows: list[dict] = []
    phases = {"GBP": 0.2, "EUR": 1.1, "JPY": 2.4, "AUD": 0.7}
    slopes = {"GBP": 0.006, "EUR": -0.004, "JPY": 0.010, "AUD": -0.008}
    for i in range((END - START).days + 1):
        d = START + timedelta(days=i)
        for code, base in CURRENCY_BASE.items():
            if code == "USD":
                rate = 1.0
            else:
                phase = phases[code]
                wave = 0.012 * math.sin((2 * math.pi * (i + phase * 10)) / 42)
                trend = slopes[code] * ((i - 41.5) / 41.5)
                rate = base * (1 + wave + trend)
            rows.append(
                {
                    "date": d.isoformat(),
                    "currency": code,
                    "local_per_usd": round(rate, 6),
                }
            )
    return rows


def make_facts(rng: random.Random, fx_rows: list[dict]) -> list[dict]:
    rate_by_day = {(r["date"], r["currency"]): r["local_per_usd"] for r in fx_rows}
    rows: list[dict] = []
    for i in range((END - START).days + 1):
        d = START + timedelta(days=i)
        day_iso = d.isoformat()
        trend = 0.975 + 0.065 * (i / 83)
        seasonal = 1 + 0.018 * math.sin((2 * math.pi * i) / 84)
        weekday = WEEKDAY_FACTOR[d.weekday()]
        for market, _label, share, currency, _mkt_factor in MARKETS:
            rate = rate_by_day[(day_iso, currency)]
            for channel, _clabel, daily, cpc, ctr, cvr, aov, _factor, _roas in CHANNELS:
                channel_wave = 1 + 0.025 * math.sin((2 * math.pi * (i + CHANNEL_ORDER[channel] * 7)) / 31)
                cell_noise = rng.uniform(0.95, 1.05)
                cell_usd = daily * share * trend * seasonal * weekday * channel_wave * cell_noise
                split_one = 0.56 + 0.02 * math.sin((2 * math.pi * (i + MARKET_ORDER[market])) / 23)
                split_one += rng.uniform(-0.015, 0.015)
                for idx, camp_share in enumerate((split_one, 1 - split_one), start=1):
                    spend_usd = cell_usd * camp_share
                    click_noise = rng.uniform(0.92, 1.08)
                    clicks = max(1, int(round((spend_usd / cpc) * click_noise)))
                    impr_noise = rng.uniform(0.94, 1.06)
                    impressions = max(clicks, int(round((clicks / ctr) * impr_noise)))
                    conv_rate = cvr * MARKET_CVR[market] * rng.uniform(0.92, 1.08)
                    conversions = max(0, int(round(clicks * conv_rate)))
                    order_value = aov * MARKET_AOV[market] * rng.uniform(0.94, 1.06)
                    revenue_usd = conversions * order_value
                    campaign_id = f"{market}-{CHANNEL_CODE[channel]}-{idx:02d}"
                    rows.append(
                        {
                            "date": day_iso,
                            "market": market,
                            "channel": channel,
                            "campaign_id": campaign_id,
                            "currency": currency,
                            "spend_local": money(spend_usd * rate, currency),
                            "impressions": impressions,
                            "clicks": clicks,
                            "platform_conversions": conversions,
                            "platform_revenue_local": money(revenue_usd * rate, currency),
                        }
                    )
    rows.sort(key=lambda r: (r["date"], MARKET_ORDER[r["market"]], CHANNEL_ORDER[r["channel"]], r["campaign_id"]))
    return rows


def make_lift_tests(rng: random.Random) -> list[dict]:
    rows: list[dict] = []
    for round_code, start, end, round_mult in ROUNDS:
        for market, _label, share, _currency, _mkt in MARKETS:
            for channel, _clabel, daily, _cpc, _ctr, _cvr, _aov, factor_base, roas in CHANNELS:
                if (market, channel) in MISSING_TEST_CELLS:
                    continue
                spend = daily * 28 * share * (0.86 if round_code == "W1" else 1.0) * rng.uniform(0.93, 1.07)
                platform_rev = spend * roas * MARKET_FACTOR[market] * (0.94 if round_code == "W1" else 1.04) * rng.uniform(0.95, 1.05)
                factor = factor_base * MARKET_FACTOR[market] * round_mult * rng.uniform(0.96, 1.04)
                target_incremental = platform_rev * factor
                treatment_pop = int(rng.uniform(900_000, 6_000_000))
                control_pop = int(treatment_pop * rng.uniform(0.88, 1.14))
                baseline_per_capita = rng.uniform(32, 68)
                control_rev = baseline_per_capita * control_pop
                treatment_rev = control_rev / control_pop * treatment_pop + target_incremental
                rows.append(
                    {
                        "test_id": f"{market}-{CHANNEL_CODE[channel]}-{round_code}",
                        "round": round_code,
                        "market": market,
                        "channel": channel,
                        "start_date": start.isoformat(),
                        "end_date": end.isoformat(),
                        "treatment_population": treatment_pop,
                        "control_population": control_pop,
                        "treatment_spend_usd": round(spend, 2),
                        "control_spend_usd": round(spend * rng.uniform(0.86, 1.14), 2),
                        "treatment_business_revenue_usd": round(treatment_rev, 2),
                        "control_business_revenue_usd": round(control_rev, 2),
                        "treatment_platform_revenue_usd": round(platform_rev, 2),
                    }
                )
    rows.sort(key=lambda r: (r["end_date"], MARKET_ORDER[r["market"]], CHANNEL_ORDER[r["channel"]]))
    return rows


def make_curves() -> list[dict]:
    return [
        {
            "channel": channel,
            "saturation_revenue_usd": CURVES[channel]["S"],
            "half_saturation_spend_usd": CURVES[channel]["K"],
            "min_budget_usd": CURVES[channel]["min"],
            "max_budget_usd": CURVES[channel]["max"],
        }
        for channel, *_ in CHANNELS
    ]


def make_budget() -> list[dict]:
    return [{"channel": channel, "monthly_budget_usd": BUDGET_PLAN[channel]} for channel, *_ in CHANNELS]


def make_dimensions() -> list[dict]:
    rows = []
    for order, (code, label, _share, currency, _mod) in enumerate(MARKETS):
        rows.append({"kind": "market", "code": code, "label": label, "sort_order": order, "currency": currency})
    for order, (code, label, *_rest) in enumerate(CHANNELS):
        rows.append({"kind": "channel", "code": code, "label": label, "sort_order": order, "currency": ""})
    return rows


def make_data_js(fx: list[dict], facts: list[dict], tests: list[dict], curves: list[dict], budget: list[dict], dims: list[dict]) -> str:
    payload = {
        "meta": {
            "title": "增投台 / Incrementality Desk",
            "analysis_start": START.isoformat(),
            "analysis_end": END.isoformat(),
            "gross_margin": CONFIG["gross_margin"],
            "budget_plan_month": CONFIG["budget_plan_month"],
            "default_locked_channels": CONFIG["default_locked_channels"],
            "markets": [{"code": c, "label": l, "currency": cu} for c, l, _s, cu, _m in MARKETS],
            "channels": [{"code": c, "label": l} for c, l, *_rest in CHANNELS],
            "missing_test_cells": [list(x) for x in sorted(MISSING_TEST_CELLS)],
        },
        "fx": fx,
        "facts": facts,
        "liftTests": tests,
        "curves": curves,
        "budgetPlan": budget,
        "dimensions": dims,
    }
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return "/* Generated by input/generate.py from the synthetic CSVs. Do not edit by hand. */\n" + "window.AD_DATA = " + body + ";\n"


def main() -> None:
    rng = random.Random(SEED)
    fx = make_fx(rng)
    facts = make_facts(rng, fx)
    tests = make_lift_tests(rng)
    curves = make_curves()
    budget = make_budget()
    dims = make_dimensions()

    write_csv(
        INPUT / "ad_facts.csv",
        ["date", "market", "channel", "campaign_id", "currency", "spend_local", "impressions", "clicks", "platform_conversions", "platform_revenue_local"],
        facts,
    )
    write_csv(INPUT / "fx_rates.csv", ["date", "currency", "local_per_usd"], fx)
    write_csv(
        INPUT / "lift_tests.csv",
        ["test_id", "round", "market", "channel", "start_date", "end_date", "treatment_population", "control_population", "treatment_spend_usd", "control_spend_usd", "treatment_business_revenue_usd", "control_business_revenue_usd", "treatment_platform_revenue_usd"],
        tests,
    )
    write_csv(
        INPUT / "response_curves.csv",
        ["channel", "saturation_revenue_usd", "half_saturation_spend_usd", "min_budget_usd", "max_budget_usd"],
        curves,
    )
    write_csv(INPUT / "budget_plan.csv", ["channel", "monthly_budget_usd"], budget)
    write_csv(INPUT / "dimensions.csv", ["kind", "code", "label", "sort_order", "currency"], dims)
    with (INPUT / "config.json").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(CONFIG, ensure_ascii=False, indent=2) + "\n")
    REFERENCE.mkdir(parents=True, exist_ok=True)
    with (REFERENCE / "data.js").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(make_data_js(fx, facts, tests, curves, budget, dims))

    print(f"facts={len(facts)} fx={len(fx)} liftTests={len(tests)} curves={len(curves)} budgetRows={len(budget)}")
    print(f"dates={START.isoformat()}..{END.isoformat()} campaigns={len({f['campaign_id'] for f in facts})}")
    total_spend_local = sum(float(f["spend_local"]) for f in facts)
    print(f"rows in 5 currencies (local sum, not meaningful)={total_spend_local:,.2f}")


if __name__ == "__main__":
    main()
