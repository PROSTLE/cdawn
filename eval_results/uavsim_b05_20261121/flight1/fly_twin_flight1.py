"""B05 Flight 1, the twin dry run: the case of the switch-off and combined dry runs (fleet 20, R_COMM 50, T_MAX_BATTERY
20 min, seed 1, conveyor, 3600 s) with Flight 1's own schedule file (`inject_flight1.jsonl`) applied through the twin's
panel methods (`set_param`, `fail_uav`). The uavsim drone is mapped to the twin drone flying the same turn (entry 17).
Prints the hard-constraint counts, the rejoins and bridges, and connectivity; writes `twin_flight1<tag>.json`.
    python eval_results/uavsim_b05_20261121/flight1/fly_twin_flight1.py [--tag _x] [--t-off 800]"""
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from cdawn.backends.uavsim.inject import load_schedule  # noqa: E402
from cdawn.eval import batch  # noqa: E402
ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="")
ap.add_argument("--t-off", type=float, help="move the switch-off to this mission time (to choose it)"); a = ap.parse_args()
here = Path(__file__).resolve().parent
sched = load_schedule(here / "inject_flight1.jsonl")
if a.t_off is not None:
    sched = sorted([{**m, "t": a.t_off} if m["cmd"] == "fail_uav" else m for m in sched], key=lambda m: float(m["t"]))
ENTRY = {"ardupilot_iris_gimbal_16": 17}
job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": 20,
       "params": {"R_COMM": 50.0, "T_MAX_BATTERY": 20.0},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": 3600.0}},
       "log_dir": str(here / f"twin_logs{a.tag}"), "use_tuned": False}
keep, orig = {"k": 0}, batch.make_sim


def make(job_):
    sim = keep["sim"] = orig(job_)
    step0 = sim.step

    def step(*args, **kw):
        while keep["k"] < len(sched) and sim.t >= float(sched[keep["k"]]["t"]):
            m = sched[keep["k"]]; keep["k"] += 1
            if m["cmd"] == "set_param":
                sim.set_param(m["name"], float(m["value"]))
            elif m["cmd"] == "fail_uav":
                sid = sim.conveyor.roster.owner(ENTRY[m["name"]])
                n = next(x for x, ag in sim.agents.items() if ag.sysid == sid)
                keep["victim"] = n
                sim.fail_uav(n)
        return step0(*args, **kw)
    sim.step = step
    return sim


batch.make_sim = make
r = batch.run_one(job)
m = r["metrics"]
ev = keep["sim"].rec.events
res = {"victim": keep.get("victim"), "run_dir": r["run_dir"],
       **{k: m.get(k) for k in ("connectivity", "sites_found", "in_deadline", "detect_to_gcs_p95_s", "min_sep_m",
                                "separation_violations", "collisions", "geofence_exits", "out_of_charge",
                                "longest_sortie_s", "sortie_overtime", "all_home")},
       "turns_missed": [e["entry"] for e in ev if e["ev"] == "conveyor_turn_missed"],
       "bridges": [{k: e.get(k) for k in ("t", "drone", "lost", "entry", "t0", "t_join", "t_leave", "t_land", "rejoin")}
                   for e in ev if e["ev"] == "bridge_ordered"]}
(here / f"twin_flight1{a.tag}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
print(json.dumps(res, indent=1, default=str))
