"""B04 S7: B10's case in the twin (uavsim_forest_500, 19 drones, R_COMM 50, T_MAX_BATTERY 20 min, seed 1, baseline,
conveyor) with or without each beacon perturbed as uavsim's tracking error (`vehicle.beacon_track_error`, sim.py
`_track_step`). Counts the safety layer's acting interventions (some dv component over 0.01 m/s, the twin's rule) and
splits them by the pair: chain neighbours (consecutive entries) both on station, neighbours with one off station, others.

    python eval_results/b04_worker3_20261119/s7_fly.py --sigma 0.33 --rate 0.17 --seed 1 --out runs/s7/noise_s1
"""
import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from cdawn.autonomy import conveyor as cv  # noqa: E402
from cdawn.eval import batch  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--sigma", type=float, default=0.0)
ap.add_argument("--rate", type=float, default=0.0)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--fleet", type=int, default=19)
ap.add_argument("--rcomm", type=float, default=50.0)
ap.add_argument("--duration", type=float, default=3600.0)
ap.add_argument("--out", required=True)
a = ap.parse_args()
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
ov = {"policy": {"mode": "conveyor"}, "mission": {"duration_s": a.duration}}
if a.sigma > 0:
    ov["vehicle"] = {"beacon_track_error": {"sigma_m": a.sigma, "rate_sigma_mps": a.rate}}
job = {"scenario": "uavsim_forest_500", "seed": a.seed, "profile": "baseline", "schedule": [], "fleet": a.fleet,
       "params": {"R_COMM": a.rcomm, "T_MAX_BATTERY": 20.0}, "overrides": ov,
       "log_dir": str(out / "logs"), "use_tuned": False}
keep = {}
orig = batch.make_sim


def make(job_):
    keep["sim"] = orig(job_)
    return keep["sim"]


batch.make_sim = make
r = batch.run_one(job)
sim = keep["sim"]
s = sim.conveyor
m = r["metrics"]
names = {ag.sysid: n for n, ag in sim.agents.items()}
pads = {n: (float(ag.home[0]), float(ag.home[1])) for n, ag in sim.agents.items()}
entries = {}
for e in sim.rec.events:
    if e.get("ev") == "conveyor_entry":
        entries.setdefault(e["drone"], []).append((e["t"], e["entry"]))


def at(n, t):
    en = [x for x in entries.get(n, []) if x[0] <= t + 1e-6]
    if not en:
        return None, None
    e = en[-1][1]
    return e, cv.PHASE_NAME[s.where(t, e, pads[n]).phase]


rows = []
for x in sim.safety.interventions:
    if max(abs(c) for c in x["dv"]) <= 0.01:
        continue
    na, nb = names.get(x["sysid"]), names.get(x.get("other"))
    ea, pa = at(na, x["t"])
    eb, pb = at(nb, x["t"]) if nb else (None, None)
    nbr = ea is not None and eb is not None and abs(ea - eb) == 1
    kind = ("neighbours on station" if nbr and pa == pb == "station" else
            "neighbours, one off station" if nbr else "other")
    rows.append({"t": x["t"], "drone": na, "other": nb, "entries": [ea, eb], "phases": [pa, pb], "kind": kind,
                 "tag": x["tag"], "dv": x["dv"], "min_cpa_m": x["min_cpa_m"]})
res = {"seed": a.seed, "fleet": a.fleet, "r_comm": a.rcomm, "beacon_track_error": [a.sigma, a.rate],
       "split": bool(s.ch.split), "n_slots": s.ch.n_slots,
       **{k: m.get(k) for k in ("connectivity", "sites_found", "sites_spawned", "in_deadline", "min_sep_m",
                                "separation_violations", "collisions", "geofence_exits", "out_of_charge",
                                "longest_sortie_s", "sortie_overtime", "safety_interventions_acting")},
       "interventions": len(sim.safety.interventions), "acting": len(rows),
       "acting_by_kind": dict(Counter(x["kind"] for x in rows)), "acting_by_tag": dict(Counter(x["tag"] for x in rows)),
       "turns_missed": sum(1 for e in sim.rec.events if e.get("ev") == "conveyor_turn_missed"),
       "wall_s": r["wall_s"], "acting_list": rows}
(out / "result.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
print(json.dumps({k: v for k, v in res.items() if k != "acting_list"}, default=str))
