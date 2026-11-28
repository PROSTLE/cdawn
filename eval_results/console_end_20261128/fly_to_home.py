"""07 D251 measurement: one twin flight flown past mission.duration_s until every drone is down (as the uavsim runner,
`all_home_after_line_end`), on the console's own start (`console_run`). Prints what the GCS has at the duration and at
the end, the drones still up at the duration, the last landing, hard-constraint events after the duration, and how late
each report and image reached the GCS, by the role of the drone that found it (EXC = outer-search piece).

python fly_to_home.py <seed> [<R_COMM>]   (PYTHONPATH = the repository, from its .venv)"""
import json, sys, time
from cdawn.server.app import console_run
from cdawn.twin.sim import Simulation
from cdawn.twin.roles import role_of
from cdawn.eval.metrics import from_logs

seed = int(sys.argv[1]); rc = float(sys.argv[2]) if len(sys.argv) > 2 else 50.0
cfg = {"scenario": "uavsim_forest_1000", "seed": seed, "fleet": None, "params": {"R_COMM": rc}}
run = console_run(cfg)
sim = Simulation(cfg["scenario"], seed=run["seed"], fleet=run["fleet"], overrides=run["overrides"], log_dir=False,
                 params_override={"R_COMM": rc})
cap = sim.duration + 1800.0
role_at = {}                                    # detection key -> role of the finding drone then
gap_at = {}                                     # detection key -> metres beyond radio contact then (see `scan`)
import math
ei = 0
def scan():
    global ei
    ev = sim.rec.events
    while ei < len(ev):
        e = ev[ei]; ei += 1
        if e.get("ev") == "detection" and e.get("drone") in sim.agents:
            role_at[(e["drone"], e.get("marker_id"))] = role_of(sim.agents[e["drone"]], sim.vehicles[e["drone"]])
            # how far it would have to fly to be heard: distance to the nearest node with a route to the GCS (the GCS
            # itself included), less the live R_COMM; 0 when it has a route itself
            n, pos = e["drone"], sim.net.pos
            if sim.net.connected(n):
                gap = 0.0
            else:
                gap = min(math.dist(pos[n], pos[m]) for m in pos if m != n and sim.net.connected(m)) - sim.live.r_comm_m
            gap_at[(n, e.get("marker_id"))] = round(max(gap, 0.0), 1)
def up():
    return [n for n, v in sim.vehicles.items() if v.alive and not v.on_ground]
def summary(tag):
    sc = sim.sc
    m = from_logs(sim.rec.events, sim.rec.judge, sc.section("scoring"), list(sc.get("sites.types")),
                  sc.num("comms.report_deadline_s"))
    return {"tag": tag, "t": round(sim.t, 1), "gcs_found": len(sim.gcs.found), "sites_found": m.get("sites_found"),
            "in_deadline": m.get("in_deadline"), "images": sum(1 for r in sim.gcs.reports.values() if r.t_complete is not None),
            "up": len(up()), "queued_report_image": sim.net.queued_count(("report", "image")),
            "unacked_on_drones": sum(len(a.unacked) for a in sim.agents.values()),
            "separation_violations": m.get("separation_violations"), "collisions": m.get("collisions"),
            "longest_sortie_s": m.get("longest_sortie_s"), "sortie_overtime": m.get("sortie_overtime"),
            "geofence_exits": m.get("geofence_exits"), "out_of_charge": m.get("out_of_charge")}
t0 = time.time()
while sim.t < sim.duration - 1e-9:
    sim.step(); scan()
at_dur = summary("at mission.duration_s")
up_at_dur = {n: (sim.agents[n].state, role_of(sim.agents[n], sim.vehicles[n]), len(sim.agents[n].unacked)) for n in up()}
judge_n = len(sim.rec.judge)
last_landing = None
while up() and sim.t < cap - 1e-9:
    sim.step(); scan()
last_landing = round(sim.t, 1) if not up() else None
at_end = summary("all down" if last_landing else "cap reached")
after = [j for j in sim.rec.judge[judge_n:] if j.get("ev") in ("separation_violation", "collision", "geofence_exit",
                                                            "out_of_charge", "sortie_overtime")]
reps = [e for e in sim.rec.events if e.get("ev") == "gcs_report"]
imgs = {e["key"]: e for e in sim.rec.events if e.get("ev") == "gcs_image_complete"}
rows = []
for e in reps:
    role = role_at.get((e["drone"], e.get("marker_id")), "?")
    im = imgs.get(e["key"])
    rows.append({"marker": e.get("marker_id"), "drone": e["drone"], "role": role,
                 "beyond_contact_m": gap_at.get((e["drone"], e.get("marker_id"))), "t_detect": round(e["t_detect"], 1),
                 "report_s": e["latency_s"], "image_s": im["latency_s"] if im else None,
                 "after_duration": e["t"] > sim.duration})
out = {"seed": seed, "R_COMM": rc, "fleet": run["fleet"], "duration_s": sim.duration, "wall_s": round(time.time() - t0),
       "at_duration": at_dur, "up_at_duration": up_at_dur, "last_landing_s": last_landing, "at_end": at_end,
       "hard_constraint_events_after_duration": after, "reports": rows}
print(json.dumps(out, indent=1))
