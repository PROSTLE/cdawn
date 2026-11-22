"""B11 merge (07 D210), twin: a start flown with a given fleet and no console check, as the `uavsim` runner starts it
(every drone of the manifest builds `schedule_from_scenario`; the console's fleet-on-its-pads refusal does not run there).
    python fly_direct.py <repo> <R_COMM> <R_SAFE> <T_MAX min> <fleet> <seed> <out dir>
Writes <out>/direct_<R_COMM>_<R_SAFE>_<T_MAX>_f<fleet>_s<seed>.json with fly_param.py's metrics."""
import json, math, sys, time
from pathlib import Path

REPO = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(REPO))
rc, rs, tm, fleet, seed = float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
OUT = Path(sys.argv[7]).resolve(); OUT.mkdir(parents=True, exist_ok=True)
tag = f"direct_{rc:g}_{rs:g}_{tm:g}_f{fleet}_s{seed}"
rec = {"tag": tag, "start": {"R_COMM": rc, "R_SAFE": rs, "T_MAX_BATTERY": tm}, "fleet": fleet, "seed": seed}
t0 = time.time()
from cdawn.twin.sim import Simulation
from cdawn.eval.metrics import from_logs
try:
    sim = Simulation("uavsim_forest_500", seed=seed, fleet=fleet, overrides={"policy": {"mode": "conveyor"}},
                     params_override={"R_COMM": rc, "R_SAFE": rs, "T_MAX_BATTERY": tm}, log_dir=str(OUT / "logs" / tag))
except Exception as e:
    rec["refused"] = f"{type(e).__name__}: {e}"
else:
    while sim.t < sim.duration - 1e-9:
        sim.step()
    sim.finish()
    sc = sim.sc
    rec["metrics"] = from_logs(sim.rec.events, sim.rec.judge, sc.section("scoring"), list(sc.get("sites.types")),
                               sc.num("comms.report_deadline_s"))
    rec["min_sep_m"] = None if math.isinf(sim.min_sep) else round(sim.min_sep, 2)
    rec["sep_violations"] = sum(1 for j in sim.rec.judge if j.get("ev") == "separation_violation")
    rec["launches"] = sum(1 for e in sim.rec.events if e.get("ev") == "conveyor_entry")
rec["wall_s"] = round(time.time() - t0, 1)
(OUT / f"{tag}.json").write_text(json.dumps(rec, indent=1, default=str))
m = rec.get("metrics") or {}
print(tag, rec.get("refused") or f"sites {m.get('sites_found')} conn {m.get('connectivity')} min_sep {rec['min_sep_m']} "
      f"viol {rec['sep_violations']} coll {m.get('collisions')} fence {m.get('geofence_exits')} flat {m.get('out_of_charge')} "
      f"over {m.get('sortie_overtime')} longest {m.get('longest_sortie_s')}")
