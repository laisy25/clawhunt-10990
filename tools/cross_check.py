#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Byte-level duplicate check against other packages the reviewer can inspect.

This is an aid, not proof of semantic originality.  It deliberately excludes
standard legal texts, generated evidence, caches and VCS metadata so that a
shared MIT license or a test log is not mistaken for copied content.
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_DIRS = {".git", ".github", ".pytest_cache", "__pycache__", "node_modules", "evidence"}
EXCLUDED_FILES = {
    "LICENSE",
    "LICENSE-DATA",
    ".gitignore",
    ".DS_Store",
    "Thumbs.db",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 256), b""):
            digest.update(chunk)
    return digest.hexdigest()


def collect(root: Path) -> dict[str, str]:
    files = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        if any(part in EXCLUDED_DIRS for part in rel.parts):
            continue
        if path.name in EXCLUDED_FILES:
            continue
        files[rel.as_posix()] = sha256_file(path)
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--other", action="append", default=[], metavar="PATH", help="another package root; repeatable")
    parser.add_argument("--out", help="also write the report to this path")
    parser.add_argument("--here-label", default="", help="display label for this package")
    parser.add_argument("--root", default=str(ROOT), help="package root (default: repository root)")
    args = parser.parse_args()
    if not args.other:
        parser.error("provide at least one --other PATH")

    root = Path(args.root).resolve()
    ours = collect(root)
    lines = [
        "Incrementality Desk — byte-level duplicate check",
        "",
        f"Package: {args.here_label or root.name}",
        f"Authored files compared: {len(ours)}",
        "Excluded: evidence/, caches, VCS metadata, and standard LICENSE/LICENSE-DATA text.",
        "",
    ]
    for other_arg in args.other:
        other = Path(other_arg).resolve()
        theirs = collect(other)
        same_path = sorted(
            name for name in set(ours) & set(theirs) if ours[name] == theirs[name]
        )
        hash_to_paths = {}
        for name, digest in theirs.items():
            hash_to_paths.setdefault(digest, []).append(name)
        same_hash = sorted(
            (ours_name, theirs_name, digest)
            for ours_name, digest in ours.items()
            for theirs_name in hash_to_paths.get(digest, [])
        )
        lines.append(f"Other: {other.name} — {len(theirs)} authored files")
        lines.append(f"  same relative path + same bytes: {len(same_path)}")
        lines.append(f"  same content bytes under any path: {len(same_hash)}")
        if same_path:
            for name in same_path[:20]:
                lines.append(f"    SAME PATH: {name}")
            if len(same_path) > 20:
                lines.append(f"    ... {len(same_path) - 20} more")
        if same_hash:
            for ours_name, theirs_name, digest in same_hash[:20]:
                lines.append(f"    SAME BYTES: {ours_name} <> {theirs_name} ({digest[:12]}...)")
            if len(same_hash) > 20:
                lines.append(f"    ... {len(same_hash) - 20} more")
        lines.append("")

    lines.extend(
        [
            "Interpretation: 0 matching substantive files is consistent with independent work.",
            "It does not by itself prove semantic originality; scenario, mechanism and data must be read.",
            "Only packages the reviewer is authorized to inspect should be passed to this script.",
        ]
    )
    report = "\n".join(lines) + "\n"
    print(report, end="")
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
