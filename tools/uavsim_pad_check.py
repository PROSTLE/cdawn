#!/usr/bin/env python3
"""After a run: did every drone end on the ground on its own pad, or on the open-ground spot its own plan named?
(docs/05 W1.2, W2.6; 06 B6.1, B6.7; brief B05 gate H4, 07 D214)

Run **after `uavsim down`** (it reads the judges' pose log, which is off limits during a run, S17):

    python3 tools/uavsim_pad_check.py <run log dir or .tar.gz> [--events <events.jsonl[.gz]>]
                                      [--uavsim /workspace/uavsim] [--tol-m 1.0] [--json out]

Uses the organisers' own loader (`uavsim.review.load`), so the poses are exactly what their `uavsim review` reads.
For each vehicle: first and last pose, and the horizontal distance between them. H4 passes for a vehicle that ends on
the ground (last pose at most `AIRBORNE_M` above its own lowest logged point, as the organisers' review counts a drone
airborne, 03 S47) and

- within `--tol-m` (H4's 1.0 m) of where it started (its pad), or
- within `--tol-m` of the **last** open-ground spot that our runner's event log (`--events`, the runner's
  `events.jsonl`) names for that same vehicle: a drone that a plan sent to a checked spot instead of its pad. The
  events that name one are `SPOT_EVENTS`: a drone switched off from the panel (07 D145), given up by the unwind after a
  `T_MAX_BATTERY` drop (07 D142), a bridge spare recalled onto open ground (07 D175), and a drone that searched the
  area the line never covers (B12, 07 D212: `excursion_to_spot`). Only the last spot counts, so a drone that came down
  on a spot its plan had already left fails.

A drone off both its pad and its spot fails. Without `--events` only the pad counts (as before 07 D214). Exit code 0
only if every vehicle passes. Our event log is read after the run only, like the pose log; nothing here runs during a
flight.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from uavsim_bag_check import AIRBORNE_M  # noqa: E402  (03 S47: airborne above this over its own lowest point)

H4_TOL_M = 1.0        # brief B05 H4: within 1.0 m of its pad (or, 07 D214, of its planned spot) at the end


def _spot_of(e: dict):
    """The open-ground spot (x, y) an event names for its `drone`, or None. One entry per event that plans a
    landing off the pad (07 D142, D145, D175, D212)."""
    ev = e.get("ev")
    if ev in ("excursion_to_spot", "switch_off_route", "switch_route_handed", "bridge_recalled"):
        return e.get("spot")
    if ev == "conveyor_land_out_planned":
        r = e.get("route")
        return None if not r else r.get("spot")
    return None


SPOT_EVENTS = ("excursion_to_spot", "switch_off_route", "switch_route_handed", "bridge_recalled",
               "conveyor_land_out_planned")


def read_events(path: str | Path) -> list[dict]:
    p = Path(path)
    raw = gzip.decompress(p.read_bytes()).decode("utf-8") if p.suffix == ".gz" else p.read_text(encoding="utf-8")
    return [json.loads(x) for x in raw.splitlines() if x.strip()]


def planned_spots(events: list[dict]) -> dict[str, tuple[tuple[float, float], str, float]]:
    """vehicle -> (its last named spot, the event that named it, its time). Events in log order; ties keep the later."""
    out: dict = {}
    for e in sorted(events, key=lambda e: float(e.get("t", 0.0))):
        if e.get("ev") not in SPOT_EVENTS or not e.get("drone"):
            continue
        sp = _spot_of(e)
        if sp is not None:
            out[e["drone"]] = ((float(sp[0]), float(sp[1])), e["ev"], float(e.get("t", 0.0)))
    return out


def judge(tracks: dict, spots: dict, tol_m: float = H4_TOL_M) -> tuple[list[dict], bool]:
    """`tracks`: vehicle -> (first xyz, last xyz, lowest z, last t). `spots`: from `planned_spots`. H4 per vehicle."""
    rows, ok = [], True
    for name, ((x0, y0, z0), (x1, y1, z1), zmin, t_end) in tracks.items():
        d_pad = math.hypot(x1 - x0, y1 - y0)
        down = z1 - zmin <= AIRBORNE_M
        sp = spots.get(name)
        d_spot = None if sp is None else math.hypot(x1 - sp[0][0], y1 - sp[0][1])
        on_pad = down and d_pad <= tol_m
        on_spot = down and d_spot is not None and d_spot <= tol_m
        passed = on_pad or on_spot
        ok &= passed
        rows.append({"vehicle": name, "start": (x0, y0, z0), "end": (x1, y1, z1), "t_end": t_end,
                     "on_ground": down, "offset_m": d_pad, "on_own_pad": on_pad,
                     "spot": None if sp is None else list(sp[0]), "spot_event": None if sp is None else sp[1],
                     "spot_offset_m": d_spot, "on_planned_spot": on_spot and not on_pad, "pass": passed})
    return rows, ok


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("log", help="run log directory or .tar.gz")
    ap.add_argument("--events", help="our runner's events.jsonl[.gz]: planned open-ground spots (07 D214)")
    ap.add_argument("--uavsim", default="/workspace/uavsim", help="organisers' uavsim checkout (for its loader)")
    ap.add_argument("--tol-m", type=float, default=H4_TOL_M, help="H4: within this of the pad or the spot (1.0 m)")
    ap.add_argument("--json", help="also write the result here")
    args = ap.parse_args()

    sys.path.insert(0, args.uavsim)
    from uavsim.review import load          # the organisers' code, read-only use
    from uavsim.site import SiteLayout

    pad_r = SiteLayout().pad_radius_m
    run = load(args.log)
    tracks = {name: (tuple(tr.xyz[0]), tuple(tr.xyz[-1]), min(float(p[2]) for p in tr.xyz), float(tr.t[-1]))
              for name, tr in run.tracks.items()}
    spots = planned_spots(read_events(args.events)) if args.events else {}
    rows, ok = judge(tracks, spots, args.tol_m)
    for r in rows:
        (x0, y0, _), (x1, y1, z1) = r["start"], r["end"]
        where = ("ON PAD" if r["on_own_pad"] else f"ON SPOT ({r['spot_event']})" if r["on_planned_spot"]
                 else "AIRBORNE" if not r["on_ground"] else "OFF PAD")
        sp = "" if r["spot"] is None else (f"  spot ({r['spot'][0]:8.2f},{r['spot'][1]:7.2f}) "
                                           f"offset {r['spot_offset_m']:6.2f} m")
        print(f"{r['vehicle']:28s} start ({x0:8.2f},{y0:7.2f}) end ({x1:8.2f},{y1:7.2f},{z1:5.2f})  "
              f"pad offset {r['offset_m']:6.2f} m{sp}  {where}")
    print(f"H4 (tolerance {args.tol_m:g} m; the organisers' pad radius is {pad_r} m): "
          f"{'PASS' if ok else 'FAIL'}; {sum(r['on_own_pad'] for r in rows)} on their pads, "
          f"{sum(r['on_planned_spot'] for r in rows)} on their planned spots, {sum(not r['pass'] for r in rows)} failed")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump({"run": run.info.get("team"), "tol_m": args.tol_m, "pad_radius_m": pad_r,
                       "events": args.events, "vehicles": rows, "pass": ok}, f, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
