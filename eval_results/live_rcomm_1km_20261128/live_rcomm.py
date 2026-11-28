import sys, time
from cdawn.server.app import console_run
from cdawn.twin.sim import Simulation
seed, new = int(sys.argv[1]), float(sys.argv[2])
from_ = float(sys.argv[3]) if len(sys.argv) > 3 else 50.0
cfg = {"scenario": "uavsim_forest_1000", "seed": seed, "fleet": None, "params": {"R_COMM": from_}}
run = console_run(cfg)
sim = Simulation(cfg["scenario"], seed=run["seed"], fleet=run["fleet"], overrides=run["overrides"], log_dir=False, params_override={"R_COMM": from_})
t = time.time()
while sim.t < 300: sim.step()
print(f"R_COMM {from_:g} -> {new:g}: flew to 300 s in {time.time()-t:.0f} s wall", flush=True)
sim.set_param("r_comm", new)
worst, n = 0.0, 0
while sim.t < 420:
    t = time.time(); sim.step(); w = time.time() - t; n += 1
    if w > worst: worst, at = w, sim.t
ev = [e for e in sim.rec.events if e.get("ev", "").startswith("conveyor_change")]
print(f"  slowest step after the change {worst:.1f} s wall (at {at:.1f} s, {n} steps); GCS: {[(e['ev'], e.get('why'), e.get('successor_t0')) for e in ev]}", flush=True)
