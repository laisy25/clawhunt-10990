#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fingerprint the brief and the synthetic dataset.

The fingerprint is for duplicate checking.  It is not a proof of semantic
difference; reviewers must still compare the scenario, mechanisms and code.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET_FILES = [
    "input/ad_facts.csv",
    "input/fx_rates.csv",
    "input/lift_tests.csv",
    "input/response_curves.csv",
    "input/budget_plan.csv",
    "input/dimensions.csv",
    "input/config.json",
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fingerprint(root: Path) -> dict:
    brief = (root / "brief.md").read_bytes()
    brief_hash = sha256_bytes(brief)

    entries = []
    for name in DATASET_FILES:
        path = root / name
        entries.append((name, sha256_bytes(path.read_bytes())))
    dataset_hash = sha256_bytes(
        "".join(name + "\0" + digest + "\n" for name, digest in entries).encode("utf-8")
    )
    combined_hash = sha256_bytes(
        (brief_hash + "\0" + dataset_hash).encode("utf-8")
    )
    return {
        "brief_sha256": brief_hash,
        "dataset_sha256": dataset_hash,
        "combined_sha256": combined_hash,
        "dataset_files": [{"path": name, "sha256": digest} for name, digest in entries],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit JSON")
    parser.add_argument("--root", default=str(ROOT), help="package root (default: repository root)")
    args = parser.parse_args()
    result = fingerprint(Path(args.root).resolve())
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    print("Incrementality Desk — identifying fingerprint")
    print(f"brief_sha256    {result['brief_sha256']}")
    print(f"dataset_sha256  {result['dataset_sha256']}")
    print(f"combined_sha256 {result['combined_sha256']}")
    for entry in result["dataset_files"]:
        print(f"  {entry['sha256']}  {entry['path']}")
    print("")
    print("Compare these only with packages the reviewer is authorized to inspect.")
    print("Identical hashes indicate identical bytes; semantic similarity needs human review.")


if __name__ == "__main__":
    main()
