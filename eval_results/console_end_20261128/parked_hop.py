"""07 D251 follow-up: at the end of a twin flight (flown past mission.duration_s until every drone is down), which drones
are parked away from their pad, and could each fly home on what is left in its battery? Need = the drone's own
return estimate from where it stands (`Agent.energy_home_j`: climb, leg, hold, landing reserve) times the safety factor
its return trigger uses (`k_safety`); have = the energy left in its battery.

python parked_hop.py <seed> [<R_COMM>]   (PYTHONPATH = the repository, from its .venv)"""
import json, math, sys
from cdawn.server.app import console_run
from cdawn.twin.sim import Simulation

seed = int(sys.argv[1]); rc = float(sys.argv[2]) if len(sys.argv) > 2 else 50.0
cfg = {"scenario": "uavsim_forest_1000", "seed": seed, "fleet": None, "params": {"R_COMM": rc}}
run = console_run(cfg)
sim = Simulation(cfg["scenario"], seed=run["seed"], fleet=run["fleet"], overrides=run["overrides"], log_dir=False,
                 params_override={"R_COMM": rc})
up = lambda: [n for n, v in sim.vehicles.items() if v.alive and not v.on_ground]
landed_at = {}
while sim.t < sim.duration - 1e-9 or (up() and sim.t < sim.duration + sim.live.t_max_battery_s):
    was = set(up())
    sim.step()
    for n in was - set(up()):
        landed_at[n] = round(sim.t, 1)
hover = sim.power.hover
rows = []
for n, v in sim.vehicles.items():
    d = math.dist(v.pos[:2], v.pad[:2])
    if d <= sim.world.pad_radius_m:
        continue
    a = sim.agents[n]
    need = a.cfg.k_safety * a.energy_home_j(v.pos)
    rows.append({"drone": n, "state": a.state, "landed_s": landed_at.get(n), "to_pad_m": round(d, 1),
                 "battery_frac": round(v.battery.fraction, 3), "have_s_hover": round(v.battery.energy_j / hover, 1),
                 "need_s_hover": round(need / hover, 1), "hop_fits": bool(v.battery.energy_j >= need)})
print(json.dumps({"seed": seed, "R_COMM": rc, "fleet": run["fleet"], "end_s": round(sim.t, 1),
                  "on_pad": sum(1 for v in sim.vehicles.values() if math.dist(v.pos[:2], v.pad[:2]) <= sim.world.pad_radius_m),
                  "parked_away": rows}, indent=1))
