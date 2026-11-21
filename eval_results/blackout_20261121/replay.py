"""Replay of the user's twin console run of 2026-11-21 (seed 688060743, conveyor, fleet 20, R_COMM 50 from params.yaml):
bit-error rate 1e-5 at 86.2 s, 1 at 127.6 s, 1e-2 at 256.6 s, 0 at 298.8 s. Flies it and the same seed undisturbed, and
prints the metrics plus the share of airborne drones with a route to the GCS per 50 s window and the time the airborne
fleet is fully connected again after the radio returns.

    python eval_results/blackout_20261121/replay.py [--seed N] [--tag NAME] [--only blackout|baseline]
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from cdawn.eval.batch import run_one  # noqa: E402

BLACKOUT = [
    {"t": 86.2, "cmd": "set_param", "name": "ber", "value": 1.0e-5},
    {"t": 127.6, "cmd": "set_param", "name": "ber", "value": 1.0},
    {"t": 256.6, "cmd": "set_param", "name": "ber", "value": 1.0e-2},
    {"t": 298.8, "cmd": "set_param", "name": "ber", "value": 0.0},
]
RADIO_BACK = 298.8
KEYS = ("sites_found", "in_deadline", "detect_to_gcs_p95_s", "connectivity", "longest_outage_s", "recoveries",
        "collisions", "separation_violations", "min_sep_m", "geofence_exits", "out_of_charge", "longest_sortie_s",
        "sortie_overtime", "all_home")


def job(seed: int, profile: str, out: Path) -> dict:
    return {"scenario": "uavsim_forest_500", "seed": seed, "profile": profile,
            "schedule": BLACKOUT if profile == "blackout" else [], "fleet": 20, "params": None,
            "overrides": {"policy": {"mode": "conveyor"}}, "log_dir": str(out / "logs")}


def connectivity(run_dir: str) -> tuple[list[str], float | None, dict]:
    ev = [json.loads(line) for line in open(Path(run_dir) / "events.jsonl")]
    rows, whole, counts = {}, None, {}
    for e in ev:
        if e["ev"] in ("drone_lost_detected", "conveyor_launch_held", "conveyor_turn_missed", "bridge_none",
                       "conveyor_turn_withheld"):
            counts[e["ev"]] = counts.get(e["ev"], 0) + 1
        if e["ev"] != "topology" or not isinstance(e.get("airborne"), list):
            continue
        a, c = set(e["airborne"]), set(e.get("connected") or [])
        b = int(e["t"] // 50) * 50
        r = rows.setdefault(b, [0, 0])
        r[0] += len(a)
        r[1] += len(a & c)
        if whole is None and e["t"] >= RADIO_BACK and a and a <= c:
            whole = e["t"]
    lines = [f"{b:5d}-{b + 50:<5d} {100 * c / a:5.1f} %" for b, (a, c) in sorted(rows.items()) if a]
    return lines, whole, counts


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=688060743)
    ap.add_argument("--tag", default="before")
    ap.add_argument("--only", choices=("blackout", "baseline"))
    a = ap.parse_args()
    out = Path(__file__).parent / a.tag
    out.mkdir(parents=True, exist_ok=True)
    profiles = [a.only] if a.only else ["blackout", "baseline"]
    with ProcessPoolExecutor(len(profiles)) as ex:
        recs = list(ex.map(run_one, [job(a.seed, p, out) for p in profiles]))
    with open(out / "runs.jsonl", "w") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    for r in recs:
        lines, whole, counts = connectivity(r["run_dir"])
        m = r["metrics"]
        print(f"== {r['profile']} seed {a.seed} ({r['wall_s']} s wall) {r['provenance']['code_version']}")
        print("  " + ", ".join(f"{k} {m.get(k)}" for k in KEYS))
        print(f"  events {counts}")
        print(f"  airborne fleet fully connected again after {RADIO_BACK} s: "
              f"{'never' if whole is None else f'{whole:.1f} s ({whole - RADIO_BACK:.1f} s later)'}")
        print("  route to the GCS, share of airborne drones per 50 s:")
        for ln in lines[:24]:
            print("   ", ln)


if __name__ == "__main__":
    main()
