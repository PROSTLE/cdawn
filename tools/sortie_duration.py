#!/usr/bin/env python3
"""Longest continuous flight per drone in logged runs, against T_MAX_BATTERY (docs/03 C10, docs/05 W3.2).

    python tools/sortie_duration.py <dir containing events.jsonl files>

Reads `state` snapshots only. A drone is in a sortie while its FSM state is not a ground state.
Each sortie is held to the T_MAX_BATTERY in force when it ended (the limit can fall mid-mission,
S20). Exit code 1 if any sortie is longer than that.

The one tolerated case (05 W3.2, 07 D50): the limit fell while the drone was airborne to less than
it could still honour. The twin logs it in judge.jsonl next to events.jsonl as `sortie_limit_drop`
with `tolerated: true`; such a sortie is listed apart and does not fail the check. Without a
judge.jsonl nothing is tolerated.
"""
from __future__ import annotations

import collections
import glob
import json
import os
import sys

# LANDED_OUT: set down on open ground off the apron (07 D142 given up after a late drop, D145 switched off); B04 review.
GROUND_STATES = {"PAD_READY", "CHARGING", "FAILED", "LANDED_OUT"}


def scan(path: str) -> tuple[dict[str, float], float | None, list[tuple[str, float, float, float, bool]]]:
    """Returns (longest sortie per drone, last T_MAX_BATTERY, overtime sorties as
    (drone, start, end, limit, tolerated))."""
    tolerated: dict[str, list[float]] = collections.defaultdict(list)     # drone -> times of a tolerated drop
    jpath = os.path.join(os.path.dirname(path), "judge.jsonl")
    if os.path.exists(jpath):
        for line in open(jpath, encoding="utf-8"):
            r = json.loads(line)
            if r.get("ev") == "sortie_limit_drop" and r.get("tolerated"):
                tolerated[r["drone"]].append(float(r["t"]))
    start: dict[str, float] = {}
    longest: dict[str, float] = collections.defaultdict(float)
    over: list[tuple[str, float, float, float, bool]] = []
    t_max = None
    last_t = 0.0

    def close(name: str, t_end: float) -> None:
        t0 = start.pop(name)
        longest[name] = max(longest[name], t_end - t0)
        if t_max and t_end - t0 > t_max:
            ok = any(t0 < td <= t_end for td in tolerated.get(name, []))
            over.append((name, t0, t_end, t_max, ok))

    for line in open(path, encoding="utf-8"):
        e = json.loads(line)
        if e.get("ev") == "provenance":
            t_max = (e.get("params") or {}).get("T_MAX_BATTERY_s", t_max)
        elif e.get("ev") == "disturbance" and e.get("name") == "T_MAX_BATTERY":
            t_max = float(e["value"]) * 60.0
        if e.get("ev") != "state" or "drones" not in e:
            continue
        last_t = e["t"]
        for name, d in e["drones"].items():
            flying = d["state"] not in GROUND_STATES
            if flying and name not in start:
                start[name] = e["t"]
            elif not flying and name in start:
                close(name, e["t"])
    for name in list(start):              # still airborne when the log ends
        close(name, last_t)
    return dict(longest), t_max, over


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    files = sorted(glob.glob(sys.argv[1] + "/**/events.jsonl", recursive=True))
    if not files:
        print(f"no events.jsonl under {sys.argv[1]}")
        return 2
    bad = tol = 0
    worst = 0.0
    for f in files:
        longest, t_max, over = scan(f)
        strict = [o for o in over if not o[4]]
        bad += len(strict)
        tol += len(over) - len(strict)
        worst = max([worst, *longest.values()])
        print(f"{f}\n  T_MAX_BATTERY {t_max / 60 if t_max else '?'} min · longest sortie per drone (min): "
              + ", ".join(f"{n}={v / 60:.1f}" for n, v in sorted(longest.items()))
              + f"\n  over the limit: {len(strict)} sorties"
              + (f" · tolerated after a limit drop: {len(over) - len(strict)}" if len(over) > len(strict) else ""))
        for n, a, b, lim, ok in over:
            print(f"    {n} {a:.0f}-{b:.0f} s = {(b - a) / 60:.2f} min > {lim / 60:.1f} min"
                  + (" (tolerated)" if ok else ""))
    print(f"{len(files)} runs · longest sortie {worst / 60:.2f} min · over the limit {bad} · tolerated {tol}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
