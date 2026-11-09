#!/usr/bin/env python3
"""Update checker: compare the organisers' repos against the facts pinned in our ledger.

    python tools/check_upstream.py                 # clone/pull into a cache dir, compare
    python tools/check_upstream.py --repos DIR     # use existing checkouts under DIR/<name>
    python tools/check_upstream.py --offline       # compare only, never touch the network

Prints, per repo, the newest upstream commit versus the pinned one and every watched item that
no longer matches (DRIFT) or can no longer be found (MISSING). Exit code 1 if anything drifted,
so it can gate CI. The pins live in tools/upstream_pins.json; edit them only after updating
docs/03_SOURCE_OF_TRUTH.md (the ledger is the source of truth, the pins are its echo).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINS = HERE / "upstream_pins.json"


def git(args: list[str], cwd: Path | None = None) -> str:
    out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=300)
    if out.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {out.stderr.strip()}")
    return out.stdout.strip()


def ensure_checkout(name: str, url: str, root: Path, offline: bool) -> Path:
    path = root / name
    if path.exists():
        if not offline:
            git(["fetch", "--depth", "50", "origin"], cwd=path)
            git(["reset", "--hard", "origin/HEAD"], cwd=path)
    else:
        if offline:
            raise RuntimeError(f"{path} missing and --offline given")
        root.mkdir(parents=True, exist_ok=True)
        git(["clone", "--depth", "50", url, str(path)])
    return path


def check_repo(name: str, spec: dict, path: Path) -> list[str]:
    problems: list[str] = []
    head = git(["log", "-1", "--format=%h %ad %s", "--date=short"], cwd=path)
    pinned = spec["pinned_commit"]
    print(f"\n== {name}\n   upstream HEAD: {head}\n   pinned:        {pinned}")
    if not head.startswith(pinned):
        newer = git(["log", "--format=%h %ad %s", "--date=short", f"{pinned}..HEAD"], cwd=path)
        if newer:
            print("   commits since pin:")
            for line in newer.splitlines():
                print(f"     {line}")
    for item in spec["items"]:
        f = path / item["file"]
        tag = f"[{item['ledger']}] {item['file']} /{item['regex']}/"
        if not f.exists():
            problems.append(f"MISSING FILE {tag}")
            continue
        m = re.search(item["regex"], f.read_text(encoding="utf-8", errors="replace"), re.MULTILINE)
        if not m:
            problems.append(f"MISSING      {tag}")
        elif m.group(1).strip() != item["expect"]:
            problems.append(f"DRIFT        {tag}\n               pinned:   {item['expect']}"
                            f"\n               upstream: {m.group(1).strip()}")
        else:
            print(f"   ok   {item['ledger']:<4} {item['file']}: {item['expect']}")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repos", type=Path,
                    default=Path(os.environ.get("CDAWN_UPSTREAM_CACHE",
                                                Path(tempfile.gettempdir()) / "cdawn_upstream")))
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    pins =json.loads(PINS.read_text(encoding="utf-8"))
    print(f"pins verified on {pins['verified_on']}; checkouts in {args.repos}")
    all_problems: list[str] = []
    for name, spec in pins["repos"].items():
        try:
            path = ensure_checkout(name, spec["url"], args.repos, args.offline)
            all_problems += [f"{name}: {p}" for p in check_repo(name, spec, path)]
        except RuntimeError as exc:
            all_problems.append(f"{name}: ERROR {exc}")
    print()
    if all_problems:
        print("UPSTREAM DRIFT — update docs/03_SOURCE_OF_TRUTH.md, then code, then pins:")
        for p in all_problems:
            print(f"  {p}")
        return 1
    print("no drift: every pinned organiser fact still matches upstream")
    return 0


if __name__ == "__main__":
    sys.exit(main())
