"""Turn the driver's per-run JSON files (`fly.py`) into `cdawn.eval.batch`'s runs.jsonl shape, so that
`tools/compare_batches.py` reads them: {"job": {scenario, seed, profile, fleet, params: {R_COMM}}, "profile", "metrics"},
with the driver's own fields beside them under "conveyor".

    python eval_results/w33_20261118/to_runs_jsonl.py <dir> > runs.jsonl
"""
import json
import sys
from pathlib import Path

for p in sorted(Path(sys.argv[1]).glob("*_s*_r*.json")):
    r = json.loads(p.read_text(encoding="utf-8"))
    m = r.pop("metrics")
    job = {"scenario": "uavsim_forest_500", "seed": r["seed"], "profile": r["profile"], "fleet": r["fleet"],
           "params": {"R_COMM": float(r["r_comm"])}, "log_dir": True}
    print(json.dumps({"job": job, "profile": r["profile"], "metrics": m, "conveyor": r}, default=str))
