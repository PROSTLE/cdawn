"""Brief B09 flight 3: its twin dry run (20 drones, R_COMM 50, T_MAX_BATTERY 20 min) on 487ddea. Copy of the scouting flight's fly_twin.py:
eval_results/b02_review4_20261117/small_fleet/fly_small.py unchanged except this docstring and the repo-root depth.

    python eval_results/uavsim_conveyor2_20261117/fly_twin.py --fleet 16 --rcomm 100 --tmax-min 20 --duration 1500
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from cdawn.eval import batch  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--fleet", type=int, default=8)
ap.add_argument("--rcomm", type=float, default=100.0)
ap.add_argument("--tmax-min", type=float, default=10.0)
ap.add_argument("--duration", type=float, default=1500.0)
a = ap.parse_args()
out = Path(__file__).resolve().parent
job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": a.fleet,
       "params": {"R_COMM": a.rcomm, "T_MAX_BATTERY": a.tmax_min},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": a.duration}},
       "log_dir": str(out / "logs"), "use_tuned": False}
keep = {}
orig = batch.make_sim


def make(job_):
    keep["sim"] = orig(job_)
    return keep["sim"]


batch.make_sim = make
r = batch.run_one(job)
s = keep["sim"].conveyor
m = r["metrics"]
res = {"fleet": a.fleet, "r_comm": a.rcomm, "t_max_min": a.tmax_min, "duration_s": a.duration,
       "n_slots": s.ch.n_slots, "n_link": s.ch.n_link, "period_s": round(s.ch.period_s, 1),
       "fill_period_s": round(s.tm.fill_period_s, 1), "covered": round(s.ch.covered_fraction, 3),
       **{k: m.get(k) for k in ("connectivity", "sites_found", "sites_spawned", "in_deadline", "min_sep_m",
                                "separation_violations", "collisions", "geofence_exits", "out_of_charge",
                                "longest_sortie_s", "sortie_overtime", "safety_interventions_acting")},
       "sorties": sum(1 for j in keep["sim"].rec.judge if j.get("ev") == "sortie"),
       "early_exits": sum(1 for e in keep["sim"].rec.events if e.get("ev") == "conveyor_early_exit"),
       "turns_missed": sum(1 for e in keep["sim"].rec.events if e.get("ev") == "conveyor_turn_missed")}
name = f"fleet{a.fleet}_r{a.rcomm:g}_tmax{a.tmax_min:g}.json"
(out / name).write_text(json.dumps(res, indent=1), encoding="utf-8")
print(json.dumps(res, indent=1))
