"""Brief B10 step 3: the twin dry run of the split chain's first `uavsim` flight (19 drones, R_COMM 50, T_MAX_BATTERY
20 min, seed 1, baseline, 3600 s). Copy of B09's `eval_results/uavsim_conveyor2_20261118/fly_twin.py` plus: the result
names the split chain, and the twin's `mission_end` event and its safety layer's records (`SafetyLayer.interventions`,
with the drone's name) are kept beside it.

    python eval_results/uavsim_split_20261118/fly_twin.py --fleet 19 --rcomm 50 --tmax-min 20 --duration 3600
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
       "split": bool(s.ch.split), "sweep_mps": round(s.ch.sweep_mps, 2), "n_slots": s.ch.n_slots, "n_link": s.ch.n_link, "period_s": round(s.ch.period_s, 1),
       "fill_period_s": round(s.tm.fill_period_s, 1), "covered": round(s.ch.covered_fraction, 3),
       **{k: m.get(k) for k in ("connectivity", "sites_found", "sites_spawned", "in_deadline", "min_sep_m",
                                "separation_violations", "collisions", "geofence_exits", "out_of_charge",
                                "longest_sortie_s", "sortie_overtime", "safety_interventions_acting")},
       "sorties": sum(1 for j in keep["sim"].rec.judge if j.get("ev") == "sortie"),
       "early_exits": sum(1 for e in keep["sim"].rec.events if e.get("ev") == "conveyor_early_exit"),
       "turns_missed": sum(1 for e in keep["sim"].rec.events if e.get("ev") == "conveyor_turn_missed")}
sim = keep["sim"]
names = {ag.sysid: n for n, ag in sim.agents.items()}
iv = [{"drone": names.get(x["sysid"], x["sysid"]), **{k: x[k] for k in ("t", "min_cpa_m", "dv", "tag")}}
      for x in sim.safety.interventions]
res["safety_interventions"] = len(iv)
res["min_sep_pair"] = m.get("min_sep_pair")
end = [e for e in sim.rec.events if e.get("ev") == "mission_end"]
stem = f"twin_fleet{a.fleet}_r{a.rcomm:g}_tmax{a.tmax_min:g}"
(out / f"{stem}_mission_end.json").write_text(json.dumps({"mission_end": end[-1] if end else None,
                                                          "safety_intervention_list": iv}, indent=1), encoding="utf-8")
name = f"{stem}.json"
(out / name).write_text(json.dumps(res, indent=1), encoding="utf-8")
print(json.dumps(res, indent=1))
