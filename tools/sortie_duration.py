#!/usr/bin/env python3
"""Longest continuous flight per drone in logged runs, against T_MAX_BATTERY (docs/03 C10, docs/05 W3.2).

    python tools/sortie_duration.py <dir containing events.jsonl files>

Reads `state` snapshots only. A drone is in a sortie while its FSM state is not a ground state.
Exit code 1 if any sortie is longer than the T_MAX_BATTERY recorded in that run's provenance.
"""
from __future__ import annotations

import collections
import glob
import json
import sys

GROUND_STATES = {"PAD_READY", "CHARGING", "FAILED"}


def scan(path: str) -> tuple[dict[str, float], float | None]:
    start: dict[str, float] = {}
    longest: dict[str, float] = collections.defaultdict(float)
    t_max = None
    for line in open(path, encoding="utf-8"):
        e = json.loads(line)
        if e.get("ev") == "provenance":
            t_max = (e.get("params") or {}).get("T_MAX_BATTERY_s", t_max)
        elif e.get("ev") == "disturbance" and e.get("name") == "T_MAX_BATTERY":
            t_max = min(t_max or float("inf"), float(e["value"]) * 60.0)
        if e.get("ev") != "state" or "drones" not in e:
            continue
        for name, d in e["drones"].items():
            flying = d["state"] not in GROUND_STATES
            if flying and name not in start:
                start[name] = e["t"]
            elif not flying and name in start:
                longest[name] = max(longest[name], e["t"] - start.pop(name))
    return dict(longest), t_max


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    files = sorted(glob.glob(sys.argv[1] + "/**/events.jsonl", recursive=True))
    if not files:
        print(f"no events.jsonl under {sys.argv[1]}")
        return 2
    bad = 0
    for f in files:
        longest, t_max = scan(f)
        over = [n for n, v in longest.items() if t_max and v > t_max]
        bad += len(over)
        print(f"{f}\n  T_MAX_BATTERY {t_max / 60 if t_max else '?'} min · longest sortie per drone (min): "
              + ", ".join(f"{n}={v / 60:.1f}" for n, v in sorted(longest.items()))
              + f"\n  over the limit: {len(over)} of {len(longest)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
