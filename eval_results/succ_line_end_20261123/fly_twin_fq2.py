"""FLIGHTS_PENDING row 2 (07 D209, D206, D197), the twin dry run: `uavsim_forest_500`, conveyor, R_COMM 40 at the
start, R_SAFE 20, T_MAX_BATTERY 20 min, fleet 20 (the console's New run: fleet_needed 19 + console.spares 1), seed 1,
3600 s, with an inject file applied through the twin's panel method `set_param` at its mission second (F1's
`fly_twin_f1.py` pattern). Every tick it takes every pair of airborne drones (the twin's own `_airborne`) and keeps the
closest pair and every pair below the live R_SAFE, per window (before 300 s, 300-900 s, after 900 s). Prints the
change events (conveyor_change_kept / _announced, the drones' adoption of a successor line), hard-constraint counts,
sites and connectivity; writes `<name>.json`.
    cd eval_results/uavsim_fq2_20261123 && python fly_twin_fq2.py inject_fq2.jsonl twin_fq2
"""
import json, math, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from cdawn.backends.uavsim.inject import load_schedule  # noqa: E402
from cdawn.eval import batch  # noqa: E402
here = Path(__file__).resolve().parent
inj, name = sys.argv[1], sys.argv[2]
DUR = float(sys.argv[3]) if len(sys.argv) > 3 else 3600.0
if "--patch" in sys.argv:
    import patch_d182  # noqa: F401  (pre-approval probe: D182 rule applied to with_change)
sched = load_schedule(here / inj)
job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": 20,
       "params": {"R_COMM": 40.0, "R_SAFE": 20.0, "T_MAX_BATTERY": 20.0},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": DUR}},
       "log_dir": f"twin_logs/{name}", "use_tuned": False}
keep, orig = {"k": 0, "applied": []}, batch.make_sim
win = {}   # window -> {"min": d, "at": t, "pair": .., "below": n ticks-pairs, "first_below": t}


def wname(t):
    return "a_before_300" if t < 300 else ("b_300_900" if t < 900 else "c_after_900")


def make(job_):
    sim = keep["sim"] = orig(job_)
    step0 = sim.step

    def step(*args, **kw):
        while keep["k"] < len(sched) and sim.t >= float(sched[keep["k"]]["t"]):
            m = sched[keep["k"]]; keep["k"] += 1
            got = sim.set_param(m["name"], float(m["value"]))
            keep["applied"].append({"t": round(sim.t, 2), "name": m["name"], "value": got})
        out = step0(*args, **kw)
        names = [n for n, v in sim.vehicles.items() if sim._airborne(v)]
        if len(names) >= 2:
            P = np.array([sim.vehicles[n].pos for n in names])
            D = np.linalg.norm(P[:, None, :] - P[None, :, :], axis=2)
            iu = np.triu_indices(len(names), 1)
            k = int(np.argmin(D[iu])); d = float(D[iu][k])
            w = win.setdefault(wname(sim.t), {"min": math.inf, "below_pair_ticks": 0, "first_below": None})
            if d < w["min"]:
                w.update(min=round(d, 2), at=round(sim.t, 2), pair=[names[iu[0][k]], names[iu[1][k]]])
            nb = int((D[iu] < sim.live.r_safe_m).sum())
            if nb:
                w["below_pair_ticks"] += nb
                w["first_below"] = w["first_below"] or round(sim.t, 2)
            w["r_safe_live"] = sim.live.r_safe_m
        return out
    sim.step = step
    return sim


batch.make_sim = make
r = batch.run_one(job)
m = r["metrics"]
sim = keep["sim"]
ev = sim.rec.events
judge = sim.rec.judge
EVS = ("conveyor_change_kept", "conveyor_change_announced", "conveyor_schedule")
adopt = [e for e in ev if e["ev"] in ("conveyor_change", "conveyor_tmax")]
res = {"inject": inj, "applied": keep["applied"], "run_dir": r["run_dir"], "fleet": job["fleet"],
       **{k: m.get(k) for k in ("connectivity", "sites_found", "in_deadline", "detect_to_gcs_p95_s", "min_sep_m",
                                "separation_violations", "collisions", "geofence_exits", "out_of_charge",
                                "longest_sortie_s", "sortie_overtime", "all_home")},
       "judge_kinds": sorted({e.get("ev") for e in judge}),
       "windows": win,
       "gcs_change_events": [e for e in ev if e["ev"] in EVS],
       "drone_line_change": {"n": len(adopt), "first": adopt[:2], "last_t": adopt[-1]["t"] if adopt else None,
                             "kinds": sorted({e["ev"] for e in adopt})},
       "entries_after_900": len([e for e in ev if e["ev"] == "conveyor_entry" and e["t"] >= 900]),
       "turns_missed": [e.get("entry") for e in ev if e["ev"] == "conveyor_turn_missed"]}
(here / f"{name}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
print(json.dumps(res, indent=1, default=str))
