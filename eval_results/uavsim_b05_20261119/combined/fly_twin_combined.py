"""B05: the twin dry run of the combined uavsim flight (07 D175). The case of the switch-off dry run (fleet 20, R_COMM 50,
T_MAX_BATTERY 20 min, seed 1, conveyor) with the uavsim flight's own schedule file (`inject_combined.jsonl`, panel
messages with mission times), applied through the twin's own panel methods: `set_radio`, `emergency` with no site
placed (`uavsim` cannot place one), `set_param`. A `uavsim` drone name is mapped to the twin drone that holds the same
turn at that moment (the twin names its drones uav_N). Writes `twin_combined<tag>.json` and keeps the twin's logs.
Gate (B04 via the user): no `conveyor_turn_heard` with late_s > 0, 0 hard-constraint events, every drone home.
    python eval_results/uavsim_b05_20261119/combined/fly_twin_combined.py [--tag _x]"""
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from cdawn.backends.uavsim.inject import load_schedule  # noqa: E402
from cdawn.eval import batch  # noqa: E402
ap = argparse.ArgumentParser(); ap.add_argument("--tag", default=""); ap.add_argument("--fleet", type=int, default=20)
ap.add_argument("--tmax-t", type=float, help="move the T_MAX_BATTERY drop to this mission time (to choose it)")
ap.add_argument("--tmax-min", type=float, help="drop T_MAX_BATTERY to this many minutes instead")
ap.add_argument("--only-drop", action="store_true", help="fly the T_MAX_BATTERY drop alone (is a result the drop's own?)")
a = ap.parse_args()
here = Path(__file__).resolve().parent
sched = load_schedule(here / "inject_combined.jsonl")
if a.tmax_t is not None:
    sched = sorted([{**m, "t": a.tmax_t} if m.get("name") == "t_max_battery_min" else m for m in sched],
                   key=lambda m: float(m["t"]))
if a.tmax_min is not None:
    sched = [{**m, "value": a.tmax_min} if m.get("name") == "t_max_battery_min" else m for m in sched]
if a.only_drop:
    sched = [m for m in sched if m.get("name") == "t_max_battery_min"]
# the uavsim drone -> its turn (entry) at the command's time, from the schedule pick (pick_victim.py, T 450)
ENTRY = {"ardupilot_iris_gimbal_13": 14}
job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": a.fleet,
       "params": {"R_COMM": 50.0, "T_MAX_BATTERY": 20.0},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": 3600.0}},
       "log_dir": str(here / f"twin_logs{a.tag}"), "use_tuned": False}
keep, orig = {"k": 0, "names": {}}, batch.make_sim


def twin_name(sim, n):
    if n not in keep["names"]:
        sid = sim.conveyor.roster.owner(ENTRY[n])
        keep["names"][n] = next(x for x, ag in sim.agents.items() if ag.sysid == sid)
    return keep["names"][n]


def make(job_):
    sim = keep["sim"] = orig(job_)
    if sim.conveyor is not None and sim.conveyor.last_landing_s() is not None:
        sim.duration = max(sim.duration, sim.conveyor.last_landing_s() + 30.0)
    step0 = sim.step

    def step(*args, **kw):
        while keep["k"] < len(sched) and sim.t >= float(sched[keep["k"]]["t"]):
            m = sched[keep["k"]]; keep["k"] += 1
            if m["cmd"] == "radio":
                sim.set_radio(twin_name(sim, m["name"]), bool(m["on"]))
            elif m["cmd"] == "emergency":
                sim.emergency(float(m["x"]), float(m["y"]), spawn_site=False)
            elif m["cmd"] == "set_param":
                sim.set_param(m["name"], float(m["value"]))
        return step0(*args, **kw)
    sim.step = step
    return sim


batch.make_sim = make
r = batch.run_one(job)
sim, m = keep["sim"], r["metrics"]
ev = sim.rec.events
heard = [e for e in ev if e.get("ev") == "conveyor_turn_heard"]
per = {}
for e in ev:
    if e.get("ev") == "conveyor_entry":
        per.setdefault((e.get("tag"), e["entry"]), []).append(e["drone"])
res = {"names": keep["names"], "fleet": a.fleet,
       **{k: m.get(k) for k in ("connectivity", "sites_found", "sites_spawned", "in_deadline", "min_sep_m", "min_sep_pair",
                                "separation_violations", "collisions", "geofence_exits", "out_of_charge", "longest_sortie_s",
                                "sortie_overtime", "sortie_overtime_tolerated", "safety_interventions_acting", "all_home",
                                "emergency_response_s")},
       "turn_heard": len(heard), "turn_heard_late": [e for e in heard if e["late_s"] > 0],
       "double_launches": [[k[0], k[1], v] for k, v in per.items() if len(v) > 1],
       "events": [e for e in ev if e.get("ev") in ("disturbance", "sweep_turn", "drone_lost_detected", "drone_recovered",
                                                    "turn_handover", "bridge_order", "bridge_taken", "conveyor_land_out",
                                                    "conveyor_landed_out", "conveyor_tmax")]}
(here / f"twin_combined{a.tag}.json").write_text(json.dumps(res, indent=1, default=str))
print(json.dumps({k: v for k, v in res.items() if k != "events"}, default=str))
for e in res["events"]:
    print(json.dumps(e, default=str)[:200])
