#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Independent reference arithmetic for the Incrementality Desk challenge.

This module deliberately does not load reference/data.js or reference/*.js.
It reads the CSV inputs, applies the formulas documented in input/README.md,
and exposes the results used by the browser tests and rubric anchors.
Only the Python standard library is required.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "input"

MARKETS = ["US", "UK", "DE", "JP", "AU"]
CHANNELS = ["brand_search", "paid_search", "paid_social", "programmatic", "online_video", "affiliate"]


def _csv(name: str) -> list[dict[str, str]]:
    with (INPUT / name).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def load_inputs() -> dict[str, Any]:
    config = json.loads((INPUT / "config.json").read_text(encoding="utf-8"))
    fx_rows = _csv("fx_rates.csv")
    fx = {(r["date"], r["currency"]): float(r["local_per_usd"]) for r in fx_rows}
    facts = _csv("ad_facts.csv")
    for row in facts:
        row["spend_local"] = float(row["spend_local"])
        row["platform_revenue_local"] = float(row["platform_revenue_local"])
        row["impressions"] = int(row["impressions"])
        row["clicks"] = int(row["clicks"])
        row["platform_conversions"] = int(row["platform_conversions"])
    tests = _csv("lift_tests.csv")
    for row in tests:
        for key in (
            "treatment_population",
            "control_population",
        ):
            row[key] = int(row[key])
        for key in (
            "treatment_spend_usd",
            "control_spend_usd",
            "treatment_business_revenue_usd",
            "control_business_revenue_usd",
            "treatment_platform_revenue_usd",
        ):
            row[key] = float(row[key])
    curves = {}
    for row in _csv("response_curves.csv"):
        curves[row["channel"]] = {
            "S": float(row["saturation_revenue_usd"]),
            "K": float(row["half_saturation_spend_usd"]),
            "min": float(row["min_budget_usd"]),
            "max": float(row["max_budget_usd"]),
        }
    budget = {r["channel"]: float(r["monthly_budget_usd"]) for r in _csv("budget_plan.csv")}
    dimensions = _csv("dimensions.csv")
    return {
        "config": config,
        "fx": fx,
        "facts": facts,
        "tests": tests,
        "curves": curves,
        "budget": budget,
        "dimensions": dimensions,
    }


def test_factor(test: dict[str, Any]) -> float:
    """Incremental business revenue per treatment platform-revenue dollar."""
    t_pop = test["treatment_population"]
    c_pop = test["control_population"]
    if t_pop <= 0 or c_pop <= 0:
        raise ValueError("test populations must be positive")
    treatment_pc = test["treatment_business_revenue_usd"] / t_pop
    control_pc = test["control_business_revenue_usd"] / c_pop
    incremental_revenue = (treatment_pc - control_pc) * t_pop
    platform_revenue = test["treatment_platform_revenue_usd"]
    if platform_revenue <= 0:
        raise ValueError("platform revenue must be positive")
    return incremental_revenue / platform_revenue


def _latest_tests(tests: Iterable[dict[str, Any]], cutoff: str) -> dict[tuple[str, str], dict[str, Any]]:
    chosen: dict[tuple[str, str], dict[str, Any]] = {}
    for test in tests:
        if test["end_date"] > cutoff:
            continue
        key = (test["market"], test["channel"])
        if key not in chosen or test["end_date"] > chosen[key]["end_date"]:
            chosen[key] = test
    return chosen


def factor_map(data: dict[str, Any], cutoff: str) -> dict[tuple[str, str], dict[str, Any]]:
    """Select the latest completed test per cell, with a spend-weighted proxy.

    A missing cell borrows the spend-weighted factor of the same channel's
    other markets, using only tests completed by ``cutoff``.  If no exact or
    proxy test exists the factor is None and the source is "uncalibrated".
    """
    latest = _latest_tests(data["tests"], cutoff)
    exact = {key: test_factor(test) for key, test in latest.items()}
    cells: dict[tuple[str, str], dict[str, Any]] = {}
    for market in MARKETS:
        for channel in CHANNELS:
            key = (market, channel)
            if key in latest:
                test = latest[key]
                cells[key] = {
                    "factor": exact[key],
                    "source": "exact",
                    "test_id": test["test_id"],
                    "round": test["round"],
                    "end_date": test["end_date"],
                    "basis": "",
                }
                continue
            weighted = []
            for other_market in MARKETS:
                if other_market == market:
                    continue
                other = latest.get((other_market, channel))
                if other is not None:
                    weighted.append((exact[(other_market, channel)], other["treatment_spend_usd"]))
            if weighted:
                total_weight = sum(weight for _, weight in weighted)
                factor = sum(factor * weight for factor, weight in weighted) / total_weight
                cells[key] = {
                    "factor": factor,
                    "source": "proxy",
                    "test_id": "",
                    "round": "",
                    "end_date": max(latest[(m, channel)]["end_date"] for m in MARKETS if (m, channel) in latest),
                    "basis": "same-channel spend-weighted markets",
                }
            else:
                cells[key] = {
                    "factor": None,
                    "source": "uncalibrated",
                    "test_id": "",
                    "round": "",
                    "end_date": "",
                    "basis": "",
                }
    return cells


def latest_completed_test(data: dict[str, Any], cutoff: str) -> dict[str, Any] | None:
    completed = [t for t in data["tests"] if t["end_date"] <= cutoff]
    if not completed:
        return None
    return max(completed, key=lambda t: t["end_date"])


def fact_usd(fact: dict[str, Any], data: dict[str, Any]) -> tuple[float, float, float]:
    rate = data["fx"][(fact["date"], fact["currency"])]
    spend = fact["spend_local"] / rate
    platform_revenue = fact["platform_revenue_local"] / rate
    factor_info = data["_factor_map"][(fact["market"], fact["channel"])]
    factor = factor_info["factor"]
    incremental_revenue = platform_revenue * factor if factor is not None else 0.0
    return spend, platform_revenue, incremental_revenue


def select_facts(
    data: dict[str, Any],
    start: str,
    end: str,
    market: str = "",
    channel: str = "",
    search: str = "",
) -> list[dict[str, Any]]:
    needle = (search or "").strip().casefold()
    out = []
    for fact in data["facts"]:
        if not (start <= fact["date"] <= end):
            continue
        if market and fact["market"] != market:
            continue
        if channel and fact["channel"] != channel:
            continue
        if needle and needle not in fact["campaign_id"].casefold():
            continue
        out.append(fact)
    return out


def aggregate(
    data: dict[str, Any],
    start: str,
    end: str,
    market: str = "",
    channel: str = "",
    search: str = "",
) -> dict[str, Any]:
    rows = select_facts(data, start, end, market, channel, search)
    margin = data["config"]["gross_margin"]
    daily: dict[str, dict[str, float]] = defaultdict(lambda: {"spend": 0.0, "platform": 0.0, "incremental": 0.0})
    by_channel: dict[str, dict[str, float]] = defaultdict(lambda: {"spend": 0.0, "platform": 0.0, "incremental": 0.0})
    by_market: dict[str, dict[str, float]] = defaultdict(lambda: {"spend": 0.0, "platform": 0.0, "incremental": 0.0})
    by_campaign: dict[str, dict[str, Any]] = {}
    spend = platform = incremental = 0.0
    cell_keys: set[tuple[str, str]] = set()
    uncalibrated_cells: set[tuple[str, str]] = set()
    for fact in rows:
        s, p, i = fact_usd(fact, data)
        spend += s
        platform += p
        incremental += i
        daily[fact["date"]]["spend"] += s
        daily[fact["date"]]["platform"] += p
        daily[fact["date"]]["incremental"] += i
        by_channel[fact["channel"]]["spend"] += s
        by_channel[fact["channel"]]["platform"] += p
        by_channel[fact["channel"]]["incremental"] += i
        by_market[fact["market"]]["spend"] += s
        by_market[fact["market"]]["platform"] += p
        by_market[fact["market"]]["incremental"] += i
        cid = fact["campaign_id"]
        if cid not in by_campaign:
            by_campaign[cid] = {
                "campaign_id": cid,
                "market": fact["market"],
                "channel": fact["channel"],
                "spend": 0.0,
                "platform": 0.0,
                "incremental": 0.0,
            }
        by_campaign[cid]["spend"] += s
        by_campaign[cid]["platform"] += p
        by_campaign[cid]["incremental"] += i
        key = (fact["market"], fact["channel"])
        cell_keys.add(key)
        if data["_factor_map"][key]["source"] == "uncalibrated":
            uncalibrated_cells.add(key)
    for camp in by_campaign.values():
        camp["platform_roas"] = camp["platform"] / camp["spend"] if camp["spend"] else 0.0
        camp["iroas"] = camp["incremental"] / camp["spend"] if camp["spend"] else 0.0
        camp["incremental_profit"] = camp["incremental"] * margin - camp["spend"]
    exact_cells = sorted(k for k in cell_keys if data["_factor_map"][k]["source"] == "exact")
    proxy_cells = sorted(k for k in cell_keys if data["_factor_map"][k]["source"] == "proxy")
    uncalibrated = sorted(k for k in cell_keys if data["_factor_map"][k]["source"] == "uncalibrated")
    return {
        "has_data": bool(rows),
        "row_count": len(rows),
        "spend": spend,
        "platform_revenue": platform,
        "incremental_revenue": incremental,
        "incremental_profit": incremental * margin - spend,
        "platform_roas": platform / spend if spend else 0.0,
        "iroas": incremental / spend if spend else 0.0,
        "daily": dict(sorted(daily.items())),
        "by_channel": dict(by_channel),
        "by_market": dict(by_market),
        "campaigns": list(by_campaign.values()),
        "coverage": {
            "exact": len(exact_cells),
            "proxy": len(proxy_cells),
            "uncalibrated": len(uncalibrated),
            "proxy_cells": [f"{m}|{c}" for m, c in proxy_cells],
            "uncalibrated_cells": [f"{m}|{c}" for m, c in uncalibrated],
            "total": len(cell_keys),
        },
    }


def channel_revenue(curve: dict[str, float], budget: float) -> float:
    if budget <= 0:
        return 0.0
    return curve["S"] * (1.0 - math.exp(-budget / curve["K"]))


def channel_marginal(curve: dict[str, float], budget: float) -> float:
    return (curve["S"] / curve["K"]) * math.exp(-budget / curve["K"])


def current_plan_metrics(curves: dict[str, dict[str, float]], budget: dict[str, float], margin: float) -> dict[str, Any]:
    total = sum(budget.values())
    revenue = sum(channel_revenue(curves[c], budget[c]) for c in CHANNELS)
    return {
        "total": total,
        "revenue": revenue,
        "profit": revenue * margin - total,
        "rows": [
            {
                "channel": c,
                "budget": budget[c],
                "revenue": channel_revenue(curves[c], budget[c]),
                "marginal": channel_marginal(curves[c], budget[c]),
            }
            for c in CHANNELS
        ],
    }


def optimize_budget(
    curves: dict[str, dict[str, float]],
    current: dict[str, float],
    locks: Iterable[str],
    total: float,
    margin: float,
) -> dict[str, Any]:
    """Maximize sum S(1-exp(-B/K)) subject to total and box bounds.

    Locked channels stay at their current budget.  The remaining channels
    receive the residual total; a bisection finds the common marginal return
    after clamping each channel to its [min, max] interval.  Returns
    feasible=False with a human-readable reason rather than modifying the
    user's total silently.
    """
    locked = [c for c in CHANNELS if c in set(locks)]
    unlocked = [c for c in CHANNELS if c not in locked]
    locked_total = sum(current[c] for c in locked)
    remaining = total - locked_total
    minimum = sum(curves[c]["min"] for c in unlocked)
    maximum = sum(curves[c]["max"] for c in unlocked)
    if remaining < minimum - 1e-6:
        return {
            "feasible": False,
            "reason": f"Total {total:,.0f} is below locked budgets {locked_total:,.0f} plus unlocked floors {minimum:,.0f}.",
            "locked_total": locked_total,
            "remaining": remaining,
        }
    if remaining > maximum + 1e-6:
        return {
            "feasible": False,
            "reason": f"Total {total:,.0f} is above locked budgets {locked_total:,.0f} plus unlocked caps {maximum:,.0f}.",
            "locked_total": locked_total,
            "remaining": remaining,
        }
    if not unlocked:
        if abs(remaining) > 1e-6:
            return {
                "feasible": False,
                "reason": "All channels are locked; the total must equal the sum of locked budgets.",
                "locked_total": locked_total,
                "remaining": remaining,
            }
        allocation = {c: current[c] for c in CHANNELS}
    else:
        lam_low = min(
            curves[c]["S"] / (curves[c]["K"] * math.exp(curves[c]["max"] / curves[c]["K"])) for c in unlocked
        )
        lam_high = max(
            curves[c]["S"] / (curves[c]["K"] * math.exp(curves[c]["min"] / curves[c]["K"])) for c in unlocked
        )

        def budget_at(c: str, lam: float) -> float:
            raw = curves[c]["K"] * math.log(curves[c]["S"] / (curves[c]["K"] * lam))
            return min(curves[c]["max"], max(curves[c]["min"], raw))

        for _ in range(120):
            mid = (lam_low + lam_high) / 2.0
            if sum(budget_at(c, mid) for c in unlocked) > remaining:
                lam_low = mid
            else:
                lam_high = mid
        allocation = {c: current[c] for c in locked}
        allocation.update({c: budget_at(c, (lam_low + lam_high) / 2.0) for c in unlocked})
    revenue = sum(channel_revenue(curves[c], allocation[c]) for c in CHANNELS)
    return {
        "feasible": True,
        "allocation": allocation,
        "total": total,
        "revenue": revenue,
        "profit": revenue * margin - total,
        "margin": margin,
        "locked": locked,
        "rows": [
            {
                "channel": c,
                "locked": c in locked,
                "current": current[c],
                "recommended": allocation[c],
                "delta": allocation[c] - current[c],
                "marginal": channel_marginal(curves[c], allocation[c]),
            }
            for c in CHANNELS
        ],
    }


def full_summary(data: dict[str, Any], cutoff: str | None = None) -> dict[str, Any]:
    start = data["config"]["analysis_start"]
    end = data["config"]["analysis_end"]
    cutoff = cutoff or end
    data["_factor_map"] = factor_map(data, cutoff)
    agg = aggregate(data, start, end)
    latest = latest_completed_test(data, cutoff)
    return {
        "period": {"start": start, "end": end},
        "cutoff": cutoff,
        "latest_test": {
            "test_id": latest["test_id"],
            "round": latest["round"],
            "end_date": latest["end_date"],
        }
        if latest
        else None,
        "metrics": {
            "spend": agg["spend"],
            "platform_revenue": agg["platform_revenue"],
            "incremental_revenue": agg["incremental_revenue"],
            "platform_roas": agg["platform_roas"],
            "iroas": agg["iroas"],
            "incremental_profit": agg["incremental_profit"],
            "row_count": agg["row_count"],
            "coverage": agg["coverage"],
        },
        "channels": {c: agg["by_channel"].get(c, {}) for c in CHANNELS},
    }


def report() -> dict[str, Any]:
    data = load_inputs()
    summary = full_summary(data)
    current = current_plan_metrics(data["curves"], data["budget"], data["config"]["gross_margin"])
    locks = data["config"]["default_locked_channels"]
    total = sum(data["budget"].values())
    optimized = optimize_budget(data["curves"], data["budget"], locks, total, data["config"]["gross_margin"])
    return {
        "default": summary,
        "planner": {
            "total": total,
            "locked_by_default": locks,
            "current": current,
            "recommended": optimized,
        },
        "data_counts": {
            "facts": len(data["facts"]),
            "lift_tests": len(data["tests"]),
            "fx": len(data["fx"]),
            "campaigns": len({f["campaign_id"] for f in data["facts"]}),
        },
    }


def _print_human(result: dict[str, Any]) -> None:
    m = result["default"]["metrics"]
    print("Incrementality Desk — independent oracle")
    print(f"period: {result['default']['period']['start']}..{result['default']['period']['end']}")
    print(
        f"spend=${m['spend']:,.2f} platform=${m['platform_revenue']:,.2f} "
        f"incremental=${m['incremental_revenue']:,.2f} iROAS={m['iroas']:.4f} "
        f"profit=${m['incremental_profit']:,.2f}"
    )
    print(f"platform ROAS={m['platform_roas']:.4f} rows={m['row_count']} coverage={m['coverage']}")
    p = result["planner"]
    print(f"planner total=${p['total']:,.0f} locks={','.join(p['locked_by_default'])}")
    for row in p["current"]["rows"]:
        print(f"  {row['channel']:<14} plan=${row['budget']:>10,.0f} revenue=${row['revenue']:>12,.2f} marginal={row['marginal']:.4f}")
    rec = p["recommended"]
    if rec["feasible"]:
        print(f"recommended revenue=${rec['revenue']:,.2f} profit=${rec['profit']:,.2f}")
        for row in rec["rows"]:
            print(f"  {row['channel']:<14} recommend=${row['recommended']:>10,.2f} delta=${row['delta']:>10,.2f} marginal={row['marginal']:.4f}")
    else:
        print("infeasible:", rec["reason"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit JSON instead of a human summary")
    args = parser.parse_args()
    result = report()
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        _print_human(result)


if __name__ == "__main__":
    main()
