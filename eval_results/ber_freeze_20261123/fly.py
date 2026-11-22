"""The console case that froze (twin, 2026-11-23): uavsim_forest_500, seed 200863319, fleet 20, conveyor, R_COMM 50,
bit-error rate 1 from 421.0 s to 624.8 s (the panel's slider, as in the console's run log). Before the fix the GCS's
bridge planner never returned at about 646 s. Prints any step over 1 s wall and, at the end, the hard-constraint counts,
sites and connectivity from metrics.from_logs. Run from the repo root:
    python eval_results/ber_freeze_20261123/fly.py runs/ber_freeze
"""
import json, os, sys, time

sys.path.insert(0, os.getcwd())
from cdawn.config import load_scenario
from cdawn.eval.metrics import from_logs
from cdawn.twin.sim import Simulation

sim = Simulation("uavsim_forest_500", seed=200863319, fleet=20, overrides={"policy": {"mode": "conveyor"}},
                 log_dir=sys.argv[1])
on = off = False
worst = (0.0, 0.0)
while sim.t < sim.duration:
    if not on and sim.t >= 421.0:
        sim.set_param("ber", 1.0); on = True
    if not off and sim.t >= 624.8:
        sim.set_param("ber", 0.0); off = True
    a = time.perf_counter(); sim.step(); w = time.perf_counter() - a
    if w > worst[0]:
        worst = (w, sim.t)
    if w > 1.0:
        print(f"step over 1 s wall at t={sim.t:.1f}: {w:.2f} s", flush=True)
sim.finish()
ev, jg = sim.rec.events, sim.rec.judge
sc = sim.sc
m = from_logs(ev, jg, sc.section("scoring"), list(sc.get("sites.types")), sc.num("comms.report_deadline_s"))
print(f"mission time {sim.t:.1f} s, slowest step {worst[0]:.2f} s wall at t={worst[1]:.1f}")
for k in ("collisions", "geofence_exits", "out_of_charge", "separation_violations", "sortie_overtime",
          "longest_sortie_s", "sites_spawned", "sites_found", "connectivity"):
    print(k, m.get(k))
print("drones with a route to the GCS (topology records):")
for e in ev:
    if e.get("ev") == "topology" and any(abs(e["t"] - x) < 0.5 for x in (420, 500, 600, 640, 700, 800, 900, 1000, 1200, 2000)):
        print(f"  t={e['t']:.0f} airborne {len(e['airborne'])} connected {len(e['connected'])}"
              f" queued {e.get('store_forward_pkts')}")
