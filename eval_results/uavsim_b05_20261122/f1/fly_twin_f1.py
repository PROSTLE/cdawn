"""F1 (fault recovery, 07 D204/D205), the twin dry run: B05's switch-off case (fleet 20, R_COMM 50, R_SAFE 20,
T_MAX_BATTERY 20 min, seed 1, conveyor, 3600 s) with F1's own inject file (`inject_f1.jsonl`) applied through the
twin's panel method `fail_uav`. Each uavsim drone is mapped to the twin drone that owns the same turn (entry 18 and 24)
at the switch-off. Also prints which pad drone's turn takes off next at each switch-off, the hand-over and skip
events, the hard-constraint counts and connectivity; writes `twin_f1.json`. Copy of fly_twin_flight1.py's pattern.
    cd eval_results/uavsim_b05_20261122/f1 && python fly_twin_f1.py"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from cdawn.backends.uavsim.inject import load_schedule  # noqa: E402
from cdawn.eval import batch  # noqa: E402
here = Path(__file__).resolve().parent
sched = load_schedule(here / "inject_f1.jsonl")
ENTRY = {"ardupilot_iris_gimbal_17": 18, "ardupilot_iris_gimbal_4": 24}
job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": 20,
       "params": {"R_COMM": 50.0, "R_SAFE": 20.0, "T_MAX_BATTERY": 20.0},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": 3600.0}},
       "log_dir": "twin_logs", "use_tuned": False}
keep, orig = {"k": 0, "victims": []}, batch.make_sim


def make(job_):
    sim = keep["sim"] = orig(job_)
    step0 = sim.step

    def step(*args, **kw):
        while keep["k"] < len(sched) and sim.t >= float(sched[keep["k"]]["t"]):
            m = sched[keep["k"]]; keep["k"] += 1
            if m["cmd"] == "fail_uav":
                j = ENTRY[m["name"]]
                sid = sim.conveyor.roster.owner(j)
                n = next(x for x, ag in sim.agents.items() if ag.sysid == sid)
                keep["victims"].append({"t": round(sim.t, 2), "uavsim": m["name"], "entry": j, "twin": n,
                                        "sysid": sid, "base_owner_sysid": sim.conveyor.roster.base.owner(j)
                                        if hasattr(sim.conveyor.roster, "base") else sid})
                sim.fail_uav(n)
        return step0(*args, **kw)
    sim.step = step
    return sim


batch.make_sim = make
r = batch.run_one(job)
m = r["metrics"]
ev = keep["sim"].rec.events
pick = lambda e, ks: {k: e.get(k) for k in ks if k in e}  # noqa: E731
res = {"victims": keep["victims"], "run_dir": r["run_dir"],
       **{k: m.get(k) for k in ("connectivity", "sites_found", "in_deadline", "detect_to_gcs_p95_s", "min_sep_m",
                                "separation_violations", "collisions", "geofence_exits", "out_of_charge",
                                "longest_sortie_s", "sortie_overtime", "all_home")},
       "turn_handover": [e for e in ev if e["ev"] == "turn_handover"],
       "conveyor_skip": [e for e in ev if e["ev"] == "conveyor_skip"],
       "conveyor_skip_heard": [pick(e, ("t", "drone", "step")) for e in ev if e["ev"] == "conveyor_skip_heard"],
       "conveyor_entry_18_24": [pick(e, ("t", "drone", "entry", "step")) for e in ev
                                if e["ev"] == "conveyor_entry" and (e.get("entry") in (18, 24) or e.get("step") in (18, 24))],
       "turns_missed": [e["entry"] for e in ev if e["ev"] == "conveyor_turn_missed"]}
(here / "twin_f1.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
print(json.dumps(res, indent=1, default=str))
