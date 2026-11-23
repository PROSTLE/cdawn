#!/usr/bin/env python3
"""How long does coming home take in the organisers' simulator, against what the agents budget?
(W3.2 follow-up after the W2.1 runs, where the last drone flew past T_MAX_BATTERY.)

    python3 tools/uavsim_landing_times.py <events.jsonl> [<events.jsonl> ...] [--scenario uavsim_forest_1000]

Reads only the runner's `events.jsonl` (our own log). For every sortie that ends in a landing:
  return   RETURNING or the last MULE leg → HOLDING (transit home)
  wait     HOLDING → LANDING (waiting for apron clearance)
  cross    LANDING → `pilot_centre` (hold point to over the pad, descending)
  centre   `pilot_centre` → `pilot_land` (position target over the pad)
  touch    `pilot_land` → `sortie_end` (ArduCopter LAND from the hand-off height to disarm)
and the budget the agents use for "LANDING → on the pad" (`return_energy_j`'s crossing and descent
terms with the scenario's `land_speed_mps`, `descent_max_mps`, from the hold height) plus
`policy.landing_reserve_s`.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdawn.config import load_scenario  # noqa: E402


def budget_s(dz: float, d2: float, land_speed: float, descent: float) -> float:
    """Time the agents budget from the hold point to touchdown (energy.return_energy_j, hover terms)."""
    t_desc = max(dz - 2 * descent, 0.0) / descent + 2.0 * math.log(max(min(dz, 2 * descent), 0.6) / 0.6) + 2.0
    return d2 / max(land_speed, 0.1) + t_desc


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("events", nargs="+")
    ap.add_argument("--scenario", default="uavsim_forest_1000")
    ap.add_argument("--json")
    args = ap.parse_args()
    sc = load_scenario(args.scenario)
    land_speed, descent = sc.num("vehicle.land_speed_mps"), sc.num("vehicle.descent_max_mps")
    reserve = sc.num("policy.landing_reserve_s")

    out = []
    for path in args.events:
        rows = [json.loads(line) for line in open(path, encoding="utf-8")]
        snaps = [r for r in rows if r.get("ev") == "state" and "drones" in r]
        t_max = next(r for r in rows if r.get("ev") == "provenance")["params"]["T_MAX_BATTERY_s"]

        def pos_at(drone: str, t: float):
            best = min(snaps, key=lambda r: abs(r["t"] - t))
            return best["drones"][drone]["pos"]

        drones = sorted({r["drone"] for r in rows if r.get("ev") == "pilot_takeoff"})
        for d in drones:
            ev = [r for r in rows if r.get("drone") == d and r.get("ev") in
                  ("state", "pilot_takeoff", "pilot_centre", "pilot_land", "sortie_end") and "drones" not in r]
            t_up = None
            marks: dict = {}
            for r in ev:
                e, t = r["ev"], r["t"]
                if e == "pilot_takeoff":
                    t_up, marks = t, {}
                elif e == "state" and r.get("to") in ("RETURNING", "MULE") and "hold" not in marks:
                    if r.get("to") == "RETURNING" or "ret" not in marks:
                        marks["ret"] = t
                elif e == "state" and r.get("to") == "HOLDING":
                    marks["hold"] = t
                elif e == "state" and r.get("to") == "LANDING":
                    marks["landing"], marks["landing_why"] = t, r.get("why")
                elif e == "pilot_centre":
                    marks["centre"] = t
                elif e == "pilot_land":
                    marks["land"] = t
                elif e == "sortie_end" and t_up is not None:
                    m = marks
                    rec = {"run": Path(path).parent.name, "drone": d, "sortie_s": round(t - t_up, 1),
                           "t_max_s": t_max, "over_s": round(t - t_up - t_max, 1),
                           "landing_why": m.get("landing_why"), "pad_err_m": r.get("pad_err_m")}
                    if "hold" in m and "ret" in m:
                        rec["return_s"] = round(m["hold"] - m["ret"], 1)
                    if "landing" in m and "hold" in m:
                        rec["wait_s"] = round(m["landing"] - m["hold"], 1)
                    if "landing" in m:
                        p = pos_at(d, m["landing"])
                        pad = next(x for x in rows if x.get("ev") == "drone_ready" and x["drone"] == d)["pad"]
                        rec["landing_to_disarm_s"] = round(t - m["landing"], 1)
                        rec["budget_s"] = round(budget_s(p[2] - pad[2], math.dist(p[:2], pad[:2]),
                                                         land_speed, descent), 1)
                        rec["hold_height_m"] = round(p[2] - pad[2], 1)
                    if "centre" in m and "landing" in m:
                        rec["cross_s"] = round(m["centre"] - m["landing"], 1)
                    if "land" in m and "centre" in m:
                        rec["centre_s"] = round(m["land"] - m["centre"], 1)
                    if "land" in m:
                        rec["touch_s"] = round(t - m["land"], 1)
                    out.append(rec)
                    t_up, marks = None, {}
    cols = ["run", "drone", "sortie_s", "over_s", "return_s", "wait_s", "hold_height_m", "landing_to_disarm_s",
            "budget_s", "cross_s", "centre_s", "touch_s", "landing_why"]
    print("  ".join(cols))
    for r in out:
        print("  ".join(str(r.get(c, "-")) if c != "drone" else r["drone"][-1] for c in cols))
    print(f"budget reserve on top: policy.landing_reserve_s = {reserve} s")
    if args.json:
        Path(args.json).write_text(json.dumps(out, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
