"""B05 Flight 1's uavsim layout replayed in the twin (07 D201 step 1): the case of `fly_twin_flight1.py` (fleet 20,
R_COMM 50, T_MAX_BATTERY 20 min, conveyor, 3600 s, Flight 1's own inject file) with the flight's own layout: the pads and
the GCS of its manifest (the same as the twin's `uavsim_forest_500`, checked below) and its ten markers at their
positions and appearance times from its ground truth, read after the run (`flight1_sites.json`). The twin's trees and
ground stay the twin's own (seed 1). The switched-off drone is the one flying entry 17, as in the flight.
Writes `<out>/layout<tag>.json` (hard-constraint counts, bridges, the spare's state at the switch-off, connectivity).
    python eval_results/b05_airbridge_20261122/fly_layout_flight1.py --root <worktree> --out <dir> [--tag _x] [--t-off 700]
"""
import argparse, json, sys
from dataclasses import replace
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--root", required=True, help="the worktree whose cdawn/ is flown")
ap.add_argument("--out", required=True)
ap.add_argument("--tag", default="")
ap.add_argument("--t-off", type=float, help="move the switch-off to this mission time")
ap.add_argument("--seed", type=int, default=1, help="the twin's seed (trees, radio draws)")
a = ap.parse_args()
sys.path.insert(0, str(Path(a.root).resolve()))
from cdawn.backends.uavsim.inject import load_schedule  # noqa: E402
from cdawn.eval import batch  # noqa: E402
from cdawn.twin import sim as tsim  # noqa: E402
from cdawn.twin.world import Site  # noqa: E402

here = Path(__file__).resolve().parent
up = here.parent
man = json.loads((up / "uavsim_b05_20261122/flight1/flight_2329628/b05flight1_20261121T191640Z_manifest.json").read_text())
sites = json.loads((here / "flight1_sites.json").read_text())["sites"]
sched = load_schedule(up / "uavsim_b05_20261121/flight1/inject_flight1.jsonl")
if a.t_off is not None:
    sched = sorted([{**m, "t": a.t_off} if m["cmd"] == "fail_uav" else m for m in sched], key=lambda m: float(m["t"]))
ENTRY = {"ardupilot_iris_gimbal_16": 17}

orig_build = tsim.build_world


def build_world(sc, seed):
    w = orig_build(sc, seed)
    pads = [tuple(v["spawn"]["enu"][:2]) for v in man["vehicles"]]
    assert [p[:2] for p in w.pads[:len(pads)]] == pads, "the manifest's pads are not the twin's"
    assert tuple(man["gcs"]["pose_enu"][:2]) == tuple(w.gcs_pose[:2]), "the manifest's GCS is not the twin's"
    w.sites = [Site(index=s["index"], marker_id=s["marker_id"], type=s["type"], x=s["marker_enu"][0],
                    y=s["marker_enu"][1], z=w.ground_z(*s["marker_enu"]), appear_s=s["appear_s"], under_canopy=False,
                    vertical_transmittance=1.0) for s in sites]
    return w


tsim.build_world = build_world
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
job = {"scenario": "uavsim_forest_500", "seed": a.seed, "profile": "baseline", "schedule": [], "fleet": 20,
       "params": {"R_COMM": 50.0, "T_MAX_BATTERY": 20.0},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": 3600.0}},
       "log_dir": str(out / f"logs{a.tag}"), "use_tuned": False}
keep, orig = {"k": 0}, batch.make_sim


def make(job_):
    sim = keep["sim"] = orig(job_)
    step0 = sim.step

    def step(*args, **kw):
        while keep["k"] < len(sched) and sim.t >= float(sched[keep["k"]]["t"]):
            m = sched[keep["k"]]
            keep["k"] += 1
            if m["cmd"] == "set_param":
                sim.set_param(m["name"], float(m["value"]))
            elif m["cmd"] == "fail_uav":
                sid = sim.conveyor.roster.owner(ENTRY[m["name"]])
                n = next(x for x, ag in sim.agents.items() if ag.sysid == sid)
                keep["victim"] = n
                keep["at_off"] = {x: {"state": ag.state, "bridge": None if ag.conv_bridge is None else
                                      ag.conv_bridge.entry} for x, ag in sim.agents.items()
                                  if ag.conv_bridge is not None or ag.sysid not in sim.conveyor.roster.sysids}
                sim.fail_uav(n)
        return step0(*args, **kw)
    sim.step = step
    return sim


batch.make_sim = make
r = batch.run_one(job)
m = r["metrics"]
ev = keep["sim"].rec.events
pick = ("t", "drone", "lost", "entry", "by", "t0", "t_join", "t_leave", "t_land", "rejoin", "from_entry", "t_go")
res = {"victim": keep.get("victim"), "spares_and_bridges_at_switch_off": keep.get("at_off"), "run_dir": r["run_dir"],
       **{k: m.get(k) for k in ("connectivity", "sites_found", "in_deadline", "detect_to_gcs_p95_s", "min_sep_m",
                                "separation_violations", "collisions", "geofence_exits", "out_of_charge",
                                "longest_sortie_s", "sortie_overtime", "all_home")},
       "turns_missed": [e["entry"] for e in ev if e["ev"] == "conveyor_turn_missed"],
       "bridge_events": [{"ev": e["ev"], **{k: e.get(k) for k in pick if k in e}} for e in ev
                         if e["ev"] in ("bridge_ordered", "bridge_replaced", "bridge_replace_failed", "bridge_launch",
                                        "bridge_down", "bridge_taken", "bridge_replaced_taken", "bridge_refused",
                                        "bridge_dropped", "turn_handover")]}
(out / f"layout{a.tag}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
print(json.dumps({k: v for k, v in res.items() if k != "bridge_events"}, indent=1, default=str))
for e in res["bridge_events"]:
    print(e)
