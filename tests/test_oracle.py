#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for the standalone arithmetic used by the challenge and its rubric."""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oracle


def test_dataset_shape_and_coverage():
    data = oracle.load_inputs()
    assert len(data["facts"]) == 5040
    assert len({f["campaign_id"] for f in data["facts"]}) == 60
    assert len(data["fx"]) == 420
    assert len(data["tests"]) == 56
    assert len(data["curves"]) == 6
    assert sum(data["budget"].values()) == 1_160_000

    factors = oracle.factor_map(data, "2026-03-29")
    assert len(factors) == 30
    sources = {}
    for info in factors.values():
        sources[info["source"]] = sources.get(info["source"], 0) + 1
    assert sources == {"exact": 28, "proxy": 2}


def test_factor_formula_and_proxy_weighting():
    data = oracle.load_inputs()
    factors = oracle.factor_map(data, "2026-03-29")
    # Missing cells borrow a spend-weighted factor from the other markets in
    # the same channel, using the latest completed round.
    jp_video = factors[("JP", "online_video")]
    assert jp_video["source"] == "proxy"
    weights = []
    for market in ["US", "UK", "DE", "AU"]:
        test = next(
            t
            for t in data["tests"]
            if t["market"] == market and t["channel"] == "online_video" and t["round"] == "W2"
        )
        exact = next(
            f for f in [factors[(market, "online_video")]] if f["source"] == "exact"
        )
        weights.append((exact["factor"], test["treatment_spend_usd"]))
    expected = sum(f * w for f, w in weights) / sum(w for _, w in weights)
    assert math.isclose(jp_video["factor"], expected, rel_tol=1e-12)

    test = data["tests"][0]
    t_pop = test["treatment_population"]
    c_pop = test["control_population"]
    expected_first = (
        (
            test["treatment_business_revenue_usd"] / t_pop
            - test["control_business_revenue_usd"] / c_pop
        )
        * t_pop
        / test["treatment_platform_revenue_usd"]
    )
    assert math.isclose(oracle.test_factor(test), expected_first, rel_tol=1e-12)


def test_default_metrics_match_fixed_anchors():
    data = oracle.load_inputs()
    summary = oracle.full_summary(data)
    m = summary["metrics"]
    assert math.isclose(m["spend"], 3037310.0679096007, abs_tol=0.01)
    assert math.isclose(m["platform_revenue"], 12844226.206476148, abs_tol=0.01)
    assert math.isclose(m["incremental_revenue"], 8220566.8334911475, abs_tol=0.05)
    assert math.isclose(m["platform_roas"], 4.2288, abs_tol=0.0002)
    assert math.isclose(m["iroas"], 2.7065, abs_tol=0.0002)
    assert math.isclose(m["incremental_profit"], 415328.00, abs_tol=0.2)
    assert m["coverage"]["exact"] == 28
    assert m["coverage"]["proxy"] == 2
    assert m["coverage"]["uncalibrated"] == 0


def test_as_of_cutoff_changes_selected_round():
    data = oracle.load_inputs()
    jan = oracle.factor_map(data, "2026-01-31")
    full = oracle.factor_map(data, "2026-03-29")
    assert jan[("US", "brand_search")]["round"] == "W1"
    assert full[("US", "brand_search")]["round"] == "W2"
    assert math.isclose(jan[("US", "brand_search")]["factor"], 0.2278, abs_tol=0.0002)
    assert math.isclose(full[("US", "brand_search")]["factor"], 0.2543041814790862, abs_tol=0.0002)


def test_planner_constraints_and_locks():
    data = oracle.load_inputs()
    curves = data["curves"]
    budget = data["budget"]
    locks = data["config"]["default_locked_channels"]
    total = sum(budget.values())
    result = oracle.optimize_budget(curves, budget, locks, total, data["config"]["gross_margin"])
    assert result["feasible"]
    assert math.isclose(sum(result["allocation"].values()), total, abs_tol=0.01)
    assert math.isclose(result["allocation"]["brand_search"], budget["brand_search"], abs_tol=1e-9)
    for channel, allocation in result["allocation"].items():
        assert curves[channel]["min"] - 1e-6 <= allocation <= curves[channel]["max"] + 1e-6
    # The equal-marginal condition is visible for the channels with interior
    # allocations at this total.
    interior = [
        result["rows"][i]["marginal"]
        for i, channel in enumerate(oracle.CHANNELS)
        if channel not in locks
        and curves[channel]["min"] + 0.01 < result["allocation"][channel] < curves[channel]["max"] - 0.01
    ]
    assert interior
    assert max(interior) - min(interior) < 0.01

    lower = oracle.optimize_budget(curves, budget, locks, 820000, data["config"]["gross_margin"])
    assert not lower["feasible"]
    at_floor = oracle.optimize_budget(curves, budget, [], 810000, data["config"]["gross_margin"])
    assert at_floor["feasible"]
    assert math.isclose(sum(at_floor["allocation"].values()), 810000, abs_tol=0.01)
    for channel, allocation in at_floor["allocation"].items():
        assert math.isclose(allocation, curves[channel]["min"], abs_tol=1e-6)
    upper = oracle.optimize_budget(curves, budget, locks, 2000000, data["config"]["gross_margin"])
    assert not upper["feasible"]
    all_locks = set(oracle.CHANNELS)
    equal = oracle.optimize_budget(curves, budget, all_locks, total, data["config"]["gross_margin"])
    assert equal["feasible"]
    moved = oracle.optimize_budget(curves, budget, all_locks, total + 5000, data["config"]["gross_margin"])
    assert not moved["feasible"]


def test_filtered_aggregate_and_empty_state():
    data = oracle.load_inputs()
    data["_factor_map"] = oracle.factor_map(data, "2026-03-29")
    jp_video = oracle.aggregate(data, "2026-01-05", "2026-03-29", market="JP", channel="online_video")
    assert jp_video["row_count"] == 84 * 2
    assert jp_video["coverage"]["exact"] == 0
    assert jp_video["coverage"]["proxy"] == 1
    empty = oracle.aggregate(data, "2026-01-05", "2026-03-29", search="NO-SUCH-CAMPAIGN")
    assert not empty["has_data"]
    assert empty["spend"] == 0
    assert empty["row_count"] == 0
