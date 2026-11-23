"""Change one live parameter mid-flight in the twin (console defaults) and report what the swarm did after."""
import sys, math, json, itertools
import numpy as np
from cdawn.twin.sim import Simulation
from cdawn.server.app import console_run

T_CHANGE, T_END = 500.0, float(sys.argv[3]) if len(sys.argv) > 3 else 600.0
name, value = sys.argv[1], float(sys.argv[2])
RC = float(sys.argv[4]) if len(sys.argv) > 4 else 50.0
SEED = int(sys.argv[5]) if len(sys.argv) > 5 else 1
cr = console_run({"scenario": "uavsim_forest_500", "seed": SEED, "params": {"R_COMM": RC}})
sim = Simulation("uavsim_forest_500", seed=cr["seed"], fleet=cr["fleet"], overrides=cr["overrides"], params_override={"R_COMM": RC}, log_dir=False)
while sim.t < T_CHANGE: sim.step()
n_rep0 = sum(1 for e in sim.rec.events if e.get("ev") == "gcs_report")
got = sim.set_param(name, value) if name != "none" else None
min_after, rs = math.inf, sim.live.r_safe_m
while sim.t < T_END:
    sim.step()
    pos = [v.pos for v in sim.vehicles.values() if sim._airborne(v)]
    for a, b in itertools.combinations(pos, 2):
        min_after = min(min_after, float(np.linalg.norm(np.asarray(a) - np.asarray(b))))
ev = sim.rec.events
tr = sim.rec.judge
srt = [e for e in ev + list(tr) if e.get("ev") == "sortie" and e["t"] > T_CHANGE]
over = [e for e in ev + list(tr) if e.get("ev") == "sortie_overtime"]
print(json.dumps({"param": name, "r_comm_start": RC, "seed": SEED, "fleet": cr["fleet"], "asked": value, "set": got,
    "reports_before": n_rep0, "reports_after": sum(1 for e in ev if e.get("ev") == "gcs_report") - n_rep0,
    "min_airborne_sep_after_m": round(min_after, 1), "r_safe_now": sim.live.r_safe_m,
    "longest_sortie_ending_after_min": round(max([e["duration_s"] for e in srt] or [0]) / 60, 2),
    "overtime": len(over),
    "announced": [e.get("ev") for e in ev if e.get("ev") in ("conveyor_change_announced", "conveyor_change_kept")],
    "edges_now": len(sim.net.edges) // 2, "alive": sum(v.alive for v in sim.vehicles.values())}))
