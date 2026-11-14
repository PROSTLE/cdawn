"""Verification batch (docs/06 §D): forest_1km and uavsim_forest_500, baseline profile, given seeds.

    python tools/verify_missions.py <1km seeds> <500m seeds> <out.jsonl> [extra R_COMM for the 1 km world]
    python tools/verify_missions.py 1,2,3 1,2 eval_results/<stamp>/runs.jsonl 100

The 500 m world runs at R_COMM 50 and 100; the 1 km world at params.yaml and, if given, the extra value.
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdawn.eval.batch import run_one  # noqa: E402

KEYS = ("sites_found", "sites_spawned", "in_deadline", "priority_score", "collisions", "out_of_charge",
        "geofence_exits", "separation_violations", "connectivity")


def main():
    seeds_1k = [int(s) for s in sys.argv[1].split(",") if s]
    seeds_500 = [int(s) for s in sys.argv[2].split(",") if s]
    out = sys.argv[3]
    jobs = [{"scenario": "forest_1km", "seed": s, "profile": "baseline", "schedule": [], "log_dir": False} for s in seeds_1k]
    for rc in (50.0, 100.0):
        jobs += [{"scenario": "uavsim_forest_500", "seed": s, "profile": "baseline", "schedule": [],
                  "params": {"R_COMM": rc}, "log_dir": False} for s in seeds_500]
    if len(sys.argv) > 4:                       # optional: 1 km at another R_COMM
        rc = float(sys.argv[4])
        jobs += [{"scenario": "forest_1km", "seed": s, "profile": "baseline", "schedule": [], "params": {"R_COMM": rc},
                  "log_dir": False} for s in seeds_1k]
    workers = int(os.environ.get("CDAWN_WORKERS", "10"))
    with ProcessPoolExecutor(max_workers=min(len(jobs), workers)) as ex, open(out, "w", encoding="utf-8") as f:
        futs = [ex.submit(run_one, j) for j in jobs]
        for fu in as_completed(futs):
            r = fu.result()
            m = r["metrics"]
            row = {"scenario": r["job"]["scenario"], "seed": r["job"]["seed"], "params": r["job"].get("params"),
                   "min_sep_m": m.get("min_sep_m"), "wall_s": r["wall_s"], **{k: m.get(k) for k in KEYS},
                   "code": r["provenance"].get("code_version"), "world": (r["provenance"].get("world_fingerprint") or "")[:12]}
            f.write(json.dumps(row) + "\n")
            f.flush()
            print(row, flush=True)


if __name__ == "__main__":
    main()
