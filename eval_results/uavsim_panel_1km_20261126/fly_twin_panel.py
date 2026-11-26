"""Panel switch-off on 1 km, the twin dry run: flight A's case and layout (`../uavsim_b14_20261124/fly_layout_b14.py`:
fleet 24, R_COMM 50, R_SAFE 20, T_MAX_BATTERY 20 min, conveyor, the flight's pads, GCS and ten markers at
`appear_s - t_start`), with one drone switched off at mission `--t-off` through the twin's panel method `fail_uav`
(the console's Switch off; 07 D145). The victim is the drone on station at `--t-off` whose line entry is `--entry`; with
no `--entry` the run only lists who is on station then (entry, slot coordinate, link or search) and flies undisturbed.
The uavsim drone is the one flying the same entry (the schedule's turn: no hand-over before the switch-off when the
flight is undisturbed until then). Writes `<out>/twin_panel<tag>.json`.
    python fly_twin_panel.py --root <worktree> --manifest M --sites S --t-start 38.742 --t-off 900 [--entry 12]
"""
import argparse, json, sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--root", required=True)
ap.add_argument("--manifest", required=True)
ap.add_argument("--sites", required=True)
ap.add_argument("--rcomm", type=float, default=50.0)
ap.add_argument("--t-start", type=float, required=True, help="the flight's runner t_start (sim s)")
ap.add_argument("--t-off", type=float, required=True, help="mission s of the switch-off")
ap.add_argument("--entry", type=int, help="the victim: the drone flying this line entry at --t-off (-1: the middle on-station drone)")
ap.add_argument("--duration", type=float, default=2400.0)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--out", required=True)
ap.add_argument("--tag", default="")
a = ap.parse_args()
sys.path.insert(0, str(Path(a.root).resolve()))
from cdawn.eval import batch  # noqa: E402
from cdawn.twin import sim as tsim  # noqa: E402
from cdawn.twin.world import Site  # noqa: E402

man = json.loads(Path(a.manifest).read_text())
sites = json.loads(Path(a.sites).read_text())["sites"]
orig_build = tsim.build_world


def build_world(sc, seed):
    w = orig_build(sc, seed)
    pads = [tuple(v["spawn"]["enu"][:2]) for v in man["vehicles"]]
    assert [tuple(p[:2]) for p in w.pads[:len(pads)]] == pads, "the manifest's pads are not the twin's"
    assert tuple(man["gcs"]["pose_enu"][:2]) == tuple(w.gcs_pose[:2]), "the manifest's GCS is not the twin's"
    w.sites = [Site(index=s["index"], marker_id=s["marker_id"], type=s["type"], x=s["marker_enu"][0],
                    y=s["marker_enu"][1], z=w.ground_z(*s["marker_enu"]),
                    appear_s=max(0.0, s["appear_s"] - a.t_start) if s["appear_s"] else 0.0, under_canopy=False,
                    vertical_transmittance=1.0) for s in sites]
    return w


tsim.build_world = build_world
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
tag = f"_t{a.t_off:g}" + (f"_e{a.entry}" if a.entry is not None else "_list") + a.tag
job = {"scenario": "uavsim_forest_1000", "seed": a.seed, "profile": "baseline", "schedule": [], "fleet": 24,
       "params": {"R_COMM": a.rcomm, "R_SAFE": 20.0, "T_MAX_BATTERY": 20.0},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": a.duration}},
       "log_dir": str(out / f"twin_logs{tag}"), "use_tuned": False}
keep, orig = {"done": False}, batch.make_sim


def make(job_):
    sim = keep["sim"] = orig(job_)
    step0 = sim.step

    def step(*args, **kw):
        if not keep["done"] and sim.t >= a.t_off:
            keep["done"] = True
            on = []
            for n, ag in sim.agents.items():
                sl = getattr(ag, "conv_slot", None)
                if sl and sl[0] == "station" and getattr(ag, "conv_entry", None) is not None:
                    on.append({"twin": n, "sysid": ag.sysid, "entry": ag.conv_entry, "slot": round(float(sl[1]), 2),
                               "kind": "link" if sl[2] == "relay" else "search",
                               "pos": [round(float(x), 1) for x in sim.vehicles[n].pos]})
            keep["on_station"] = sorted(on, key=lambda d: d["slot"])
            if a.entry is not None:
                srt = sorted(on, key=lambda d: d["slot"])
                v = srt[len(srt) // 2] if a.entry < 0 else next(d for d in on if d["entry"] == a.entry)
                keep["victim"] = {**v, "t": round(sim.t, 2)}
                sim.fail_uav(v["twin"])
        return step0(*args, **kw)
    sim.step = step
    return sim


batch.make_sim = make
r = batch.run_one(job)
m = r["metrics"]
sim = keep["sim"]
ev = sim.rec.events
reps = {}
for e in ev:
    if e.get("ev") == "gcs_report" and e["marker_id"] not in reps:
        reps[e["marker_id"]] = (e["t"], e["latency_s"])
vic = (keep.get("victim") or {}).get("twin")
KEEP = ("drone_lost_detected", "turn_handover", "bridge_ordered", "conveyor_skip", "switch_route", "land_out_planned",
        "landed_out", "disturbance", "role_change", "conveyor_turn_missed")
chain = [e for e in ev if e.get("ev") in KEEP or (vic and e.get("drone") == vic and e.get("t", 0) >= a.t_off
                                                     and e.get("ev") not in ("telemetry",))]
res = {"t_off": a.t_off, "entry": a.entry, "victim": keep.get("victim"), "on_station": keep.get("on_station"),
       "run_dir": r["run_dir"],
       **{k: m.get(k) for k in ("connectivity", "sites_found", "in_deadline", "detect_to_gcs_p95_s", "min_sep_m",
                                "separation_violations", "collisions", "geofence_exits", "out_of_charge",
                                "longest_sortie_s", "sortie_overtime", "all_home", "safety_interventions_acting",
                                "conveyor_recovery_s", "conveyor_losses")},
       "reports_by_2400": sum(t <= 2400.0 for t, _ in reps.values()),
       "inside_10s_by_2400": sum(t <= 2400.0 and lat <= 10.0 for t, lat in reps.values()),
       "reports": {k: [round(t, 2), lat] for k, (t, lat) in sorted(reps.items())},
       "line_takeoffs": sum(e["ev"] == "conveyor_entry" for e in ev),
       "outer_launches": sum(e["ev"] == "excursion_launch" for e in ev),
       "chain_events": chain[:60]}
(out / f"twin_panel{tag}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
print(json.dumps({k: v for k, v in res.items() if k != "chain_events"}, indent=1, default=str))
