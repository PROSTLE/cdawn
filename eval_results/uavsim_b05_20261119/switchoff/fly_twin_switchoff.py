"""B05 step 2: the twin dry run of the switch-off flight. B10's `fly_twin.py` case (seed 1, baseline, conveyor) at
fleet 20 (the analyser's 19 + D144's spare), R_COMM 50, T_MAX_BATTERY 20 min, 3600 s, with the panel's switch off
(`Simulation.fail_uav`, B04's D145 path) of DRONE at mission time T. Writes the result JSON and the twin's events.
    python eval_results/uavsim_b05_20261119/switchoff/fly_twin_switchoff.py --entry 17 --t 700"""
import argparse, json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from cdawn.eval import batch  # noqa: E402
ap = argparse.ArgumentParser()
ap.add_argument("--drone"); ap.add_argument("--entry", type=int, help="switch off the twin drone that flies this turn"); ap.add_argument("--t", type=float); ap.add_argument("--fleet", type=int, default=20)
ap.add_argument("--rcomm", type=float, default=50.0); ap.add_argument("--tmax-min", type=float, default=20.0)
ap.add_argument("--duration", type=float, default=3600.0); ap.add_argument("--tag", default="")
a = ap.parse_args()
out = Path(__file__).resolve().parent
job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": a.fleet,
       "params": {"R_COMM": a.rcomm, "T_MAX_BATTERY": a.tmax_min},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": a.duration}},
       "log_dir": str(out / f"twin_logs{a.tag}"), "use_tuned": False}
keep, orig = {}, batch.make_sim
def make(job_):
    sim = keep["sim"] = orig(job_)
    if a.drone or a.entry:
        step0 = sim.step
        def step(*args, **kw):
            if not keep.get("done") and sim.t >= a.t:
                keep["done"] = True
                if a.entry:                       # the twin's names differ from uavsim's: the same turn's holder
                    sid = sim.conveyor.roster.owner(a.entry)
                    a.drone = next(n for n, ag in sim.agents.items() if ag.sysid == sid)
                    keep["slot"] = sim._slot_of(a.drone)
                sim.fail_uav(a.drone)
            return step0(*args, **kw)
        sim.step = step
    return sim
batch.make_sim = make
r = batch.run_one(job)
sim, m = keep["sim"], r["metrics"]
ev = sim.rec.events
res = {"drone": a.drone, "entry": a.entry, "slot_at_cmd": keep.get("slot"), "t_cmd": a.t, "fleet": a.fleet, "split": bool(sim.conveyor.ch.split),
       **{k: m.get(k) for k in ("connectivity", "sites_found", "sites_spawned", "in_deadline", "min_sep_m", "min_sep_pair",
                                "separation_violations", "collisions", "geofence_exits", "out_of_charge",
                                "longest_sortie_s", "sortie_overtime", "safety_interventions_acting", "all_home")},
       "metric_keys": sorted(m)}
pick = ("disturbance", "switched_off", "drone_lost_detected", "switch_off_route", "switch_route_taken",
        "switch_route_refused", "switch_off_home", "conveyor_land_out", "bridge_order", "bridge_taken",
        "bridge_refused", "conveyor_bridge", "loss", "conveyor_recovery", "drone_recovered")
res["events"] = [e for e in ev if e.get("ev") in pick or (e.get("drone") == a.drone and e.get("ev") not in ("state",))
                 and e.get("t", 0) >= (a.t or 0) - 1][:200]
res["judge_sorties_victim"] = [j for j in sim.rec.judge if j.get("drone") == a.drone]
(out / f"twin_switchoff{a.tag}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
print(json.dumps({k: v for k, v in res.items() if k not in ("events", "metric_keys")}, indent=1, default=str))
print("event kinds:", sorted({e["ev"] for e in res["events"]}))
