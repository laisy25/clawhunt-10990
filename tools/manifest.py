#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Create or check a deterministic content manifest for this package.

The manifest excludes evidence/ and transient caches.  It is used to tie a
test run to the exact source/data files that were tested without creating a
new content revision merely to record a log.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_DIRS = {".git", ".pytest_cache", "__pycache__", "node_modules", "evidence"}
EXCLUDED_FILES = {".DS_Store", "Thumbs.db"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 256), b""):
            digest.update(chunk)
    return digest.hexdigest()


def collect(root: Path) -> dict:
    files = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if any(part in EXCLUDED_DIRS for part in relative.parts):
            continue
        if path.name in EXCLUDED_FILES:
            continue
        files[relative.as_posix()] = sha256_file(path)

    root_hash = hashlib.sha256()
    for relative in sorted(files):
        root_hash.update(relative.encode("utf-8"))
        root_hash.update(b"\0")
        root_hash.update(bytes.fromhex(files[relative]))
        root_hash.update(b"\n")
    return {
        "schema": 1,
        "root_sha256": root_hash.hexdigest(),
        "file_count": len(files),
        "files": files,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", help="write the manifest to this path (default: stdout)")
    parser.add_argument("--check", metavar="FILE", help="verify that a manifest file still matches")
    parser.add_argument("--root", default=str(ROOT), help="package root (default: repository root)")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    manifest = collect(root)
    if args.check:
        expected = json.loads(Path(args.check).read_text(encoding="utf-8"))
        same_files = expected.get("files") == manifest["files"]
        same_root = expected.get("root_sha256") == manifest["root_sha256"]
        if same_files and same_root:
            print(f"OK file_count={manifest['file_count']} root_sha256={manifest['root_sha256']}")
            return 0
        print("MISMATCH")
        if not same_root:
            print("root_sha256:", expected.get("root_sha256"), "!=", manifest["root_sha256"])
        for name in sorted(set(expected.get("files", {})) | set(manifest["files"])):
            if expected.get("files", {}).get(name) != manifest["files"].get(name):
                print("changed:", name)
        return 1

    text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        print(f"wrote {out} file_count={manifest['file_count']} root_sha256={manifest['root_sha256']}")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
