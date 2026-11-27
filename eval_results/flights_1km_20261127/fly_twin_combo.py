"""Twin dry run of a 1 km `uavsim` flight's inject file, on flight A's layout (twin only; no `uavsim` number comes out).

Layout as `../uavsim_panel_1km_20261126/fly_twin_panel.py`: the flight's manifest (pads, GCS) and the ten markers of
`--seed 1734979148` at `appear_s - t_start`, fleet 24, conveyor, `uavsim_forest_1000`. The inject file is the JSONL the
`uavsim` runner takes (`cdawn/backends/uavsim/inject.py`, mission seconds), applied through the twin's own panel methods
before the step it falls in:

  {"t": 600, "cmd": "gcs_outage", "on": true}            Simulation.gcs_outage
  {"t": 900, "cmd": "set_param", "name": "ber", "value": 0.001}   Simulation.set_param (r_comm, r_safe, ber, loss,
                                                                   t_max_battery_min)
  {"t": 1300, "cmd": "emergency", "x": 0, "y": 200}      Simulation.emergency, spawn_site=False (uavsim places no site, S17)
  {"t": 900, "cmd": "fail_uav", "entry": 16}             the drone on station flying line entry 16 then (or "name")
  {"t": 460, "cmd": "radio", "name": "uav_13", "on": false}

The twin drone `uav_k` is `ardupilot_iris_gimbal_k` in `uavsim` (sysid k + 1). A `fail_uav` by entry is resolved at its
time and the resolved name is written out, so the `uavsim` inject file can name the same drone.

`--probe-emergency T` instead flies undisturbed to mission T and prints, for a grid of points, when the line's footprint
is first over each point with and without a turn at T (the GCS's own test, `GCSBrain._first_over`, 07 D154), so the
emergency point can be fixed before the flight.

    python fly_twin_combo.py --root ../.. --rcomm 50 --inject inject_f1.jsonl --out twin --tag f1
"""
import argparse, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("--root", required=True)
ap.add_argument("--manifest", default=str(HERE.parent / "uavsim_panel_1km_20261126/flight1/panel_20261125T235011Z_manifest.json"))
ap.add_argument("--sites", default=str(HERE.parent / "uavsim_b14_20261124/sites_1734979148.json"))
ap.add_argument("--rcomm", type=float, default=50.0)
ap.add_argument("--rsafe", type=float, default=20.0)
ap.add_argument("--tmax", type=float, default=20.0, help="T_MAX_BATTERY at the start, minutes")
ap.add_argument("--t-start", type=float, default=38.742, help="the flight's runner t_start (sim s); flight A's")
ap.add_argument("--inject", help="JSONL inject file (the uavsim runner's format)")
ap.add_argument("--probe-emergency", type=float, help="fly undisturbed to this mission s and print a turn table")
ap.add_argument("--duration", type=float, default=2400.0)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--out", required=True)
ap.add_argument("--tag", required=True)
a = ap.parse_args()
sys.path.insert(0, str(Path(a.root).resolve()))
from cdawn.eval import batch  # noqa: E402
from cdawn.twin import sim as tsim  # noqa: E402
from cdawn.twin.world import Site  # noqa: E402

man = json.loads(Path(a.manifest).read_text())
sites = json.loads(Path(a.sites).read_text())["sites"]
cmds = []
if a.inject:
    for line in Path(a.inject).read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            cmds.append(json.loads(line))
cmds.sort(key=lambda c: float(c["t"]))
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
job = {"scenario": "uavsim_forest_1000", "seed": a.seed, "profile": "baseline", "schedule": [], "fleet": 24,
       "params": {"R_COMM": a.rcomm, "R_SAFE": a.rsafe, "T_MAX_BATTERY": a.tmax},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": a.duration}},
       "log_dir": str(out / f"twin_logs_{a.tag}"), "use_tuned": False}
keep = {"applied": [], "probe": None}
orig = batch.make_sim


def on_station(sim):
    on = []
    for n, ag in sim.agents.items():
        sl = getattr(ag, "conv_slot", None)
        if sl and sl[0] == "station" and getattr(ag, "conv_entry", None) is not None:
            on.append({"twin": n, "uavsim": "ardupilot_iris_gimbal_" + n.split("_")[-1], "entry": ag.conv_entry,
                       "slot": round(float(sl[1]), 2), "kind": "link" if sl[2] == "relay" else "search"})
    return sorted(on, key=lambda d: d["slot"])


def apply(sim, c):
    k = c["cmd"]
    rec = {"t_asked": c["t"], "t": round(sim.t, 2), "cmd": k}
    if k == "gcs_outage":
        sim.gcs_outage(bool(c.get("on", True))); rec["on"] = bool(c.get("on", True))
    elif k == "set_param":
        rec.update(name=c["name"], value=sim.set_param(c["name"], float(c["value"])))
    elif k == "emergency":
        sim.emergency(float(c["x"]), float(c["y"]), spawn_site=False); rec.update(x=c["x"], y=c["y"])
    elif k == "radio":
        sim.set_radio(c["name"], bool(c["on"])); rec.update(name=c["name"], on=bool(c["on"]))
    elif k == "fail_uav":
        if "entry" in c:
            v = next((d for d in on_station(sim) if d["entry"] == int(c["entry"])), None)
            if v is None:
                rec.update(entry=c["entry"], error="no drone on station with that entry", on_station=on_station(sim))
                keep["applied"].append(rec)
                return
            rec.update(entry=c["entry"], victim=v)
            name = v["twin"]
        else:
            name = c["name"].replace("ardupilot_iris_gimbal_", "uav_")
            rec["name"] = name
        sim.fail_uav(name)
    else:
        raise SystemExit(f"unknown cmd {k}")
    keep["applied"].append(rec)


def probe(sim):
    g = sim.gcs
    s = g.turns.s
    t = sim.t
    turned = s.with_turn(t + g.turn_lead)
    rows = []
    for x in range(-450, 451, 150):
        for y in range(-450, 451, 150):
            p = g._first_over(s, x, y, t)
            q = None if turned is s else g._first_over(turned, x, y, t)
            rows.append({"x": x, "y": y, "over_s": None if p is None else round(p - t, 1),
                         "over_turned_s": None if q is None else round(q - t, 1)})
    keep["probe"] = {"t": round(t, 2), "turn_lead_s": g.turn_lead, "turn_possible": turned is not s, "rows": rows,
                     "on_station": on_station(sim)}


def make(job_):
    sim = keep["sim"] = orig(job_)
    step0 = sim.step
    todo = list(cmds)

    def step(*args, **kw):
        while todo and sim.t >= float(todo[0]["t"]):
            apply(sim, todo.pop(0))
        if a.probe_emergency is not None and keep["probe"] is None and sim.t >= a.probe_emergency:
            probe(sim)
            raise StopIteration
        return step0(*args, **kw)
    sim.step = step
    return sim


batch.make_sim = make
try:
    r = batch.run_one(job)
except StopIteration:
    r = None
if a.probe_emergency is not None:
    (out / f"probe_{a.tag}.json").write_text(json.dumps(keep["probe"], indent=1), encoding="utf-8")
    p = keep["probe"]
    print(f"t {p['t']}  turn possible {p['turn_possible']}  lead {p['turn_lead_s']} s")
    for row in p["rows"]:
        if row["over_turned_s"] is not None and (row["over_s"] is None or row["over_turned_s"] < row["over_s"] - 1):
            print(row)
    raise SystemExit(0)
if r is None:
    r = batch.run_one(job)
m = r["metrics"]
sim = keep["sim"]
ev = sim.rec.events
reps = {}
for e in ev:
    if e.get("ev") == "gcs_report" and e["marker_id"] not in reps:
        reps[e["marker_id"]] = (e["t"], e["latency_s"])
REACT = ("disturbance", "gcs_outage", "gcs_restored", "emergency_task", "sweep_turn", "drone_lost_detected",
         "turn_handover", "bridge_ordered", "bridge_launch", "bridge_none", "conveyor_skip", "switch_off_route",
         "conveyor_land_out_planned", "conveyor_tmax_gcs", "conveyor_tmax_kept", "conveyor_change_kept",
         "conveyor_change_announced", "residual_resized", "mission_not_possible")
reactions = [{k: v for k, v in e.items() if k in ("t", "ev", "drone", "kind", "turn", "t_c", "over_s",
                                                   "over_turned_s", "xy", "why", "name", "value", "entry", "to")}
             for e in ev if e.get("ev") in REACT]
res = {"tag": a.tag, "params": job["params"], "t_start": a.t_start, "inject": cmds, "applied": keep["applied"],
       "run_dir": r["run_dir"],
       **{k: m.get(k) for k in ("connectivity", "sites_found", "in_deadline", "detect_to_gcs_p95_s", "min_sep_m",
                                "separation_violations", "collisions", "geofence_exits", "out_of_charge",
                                "longest_sortie_s", "sortie_overtime", "all_home", "conveyor_recovery_s",
                                "conveyor_losses")},
       "hard_constraint_events": sum(int(m.get(k) or 0) for k in ("separation_violations", "collisions",
                                                                    "geofence_exits", "out_of_charge",
                                                                    "sortie_overtime")),
       "reports_by_2400": sum(t <= 2400.0 for t, _ in reps.values()),
       "inside_10s_by_2400": sum(t <= 2400.0 and lat <= 10.0 for t, lat in reps.values()),
       "reports": {str(k): [round(t, 2), lat] for k, (t, lat) in sorted(reps.items())},
       "line_takeoffs": sum(e["ev"] == "conveyor_entry" for e in ev),
       "outer_launches": sum(e["ev"] == "excursion_launch" for e in ev),
       "reactions": reactions}
(out / f"twin_{a.tag}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
print(json.dumps({k: v for k, v in res.items() if k not in ("reactions", "reports", "inject")}, indent=1, default=str))
