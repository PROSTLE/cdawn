import json, sys
from pathlib import Path
root = Path(sys.argv[1]); sys.path.insert(0, str(root))
from cdawn.eval import batch
seed, out = int(sys.argv[2]), sys.argv[3]
job = {"scenario": "uavsim_forest_500", "seed": seed, "profile": "baseline", "fleet": None, "params": {"R_COMM": 100.0},
       "log_dir": out}
r = batch.run_one(job)
m = r["metrics"]
print(json.dumps({"seed": seed, "run_dir": r["run_dir"], **{k: m.get(k) for k in ("separation_violations", "min_sep_m", "sites_found", "connectivity", "collisions", "out_of_charge", "geofence_exits", "sortie_overtime")}}))
