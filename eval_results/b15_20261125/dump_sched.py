"""Pickle the start schedule (analyser result) of the 1 km mirror for offline planning: dump_sched.py <R_COMM> <out.pkl>"""
import pickle, sys
sys.path.insert(0, ".")
from cdawn.twin.sim import Simulation
from cdawn.autonomy import residual as rs
rc, out = float(sys.argv[1]), sys.argv[2]
sim = Simulation("uavsim_forest_1000", seed=1, fleet=24, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                 params_override={"R_COMM": rc})
for _ in range(3):
    sim.step()
p = sim.gcs.residual
pickle.dump({"s": p._sched, "area": p._area, "k": rs.climb_s_per_m(sim.gcs)}, open(out, "wb"))
