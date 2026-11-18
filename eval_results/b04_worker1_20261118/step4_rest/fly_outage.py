"""Brief B04 step 4: B02's flight driver (`../../b02_worker5_20261117/fly.py`, same arguments) with a 90 s GCS outage
starting at a chosen time, without editing `scenarios/eval_profiles.yaml`: profile `gcs_outage_t<start seconds>`
(the length of `gcs_outage`'s own window). Add `--vary` to the environment as VARY=1 to vary the seed's flight too.

    python eval_results/b04_worker1_20261118/step4_rest/fly_outage.py --profile gcs_outage_t400 --rcomm 50 --seed 1 --out <dir>
"""
import os
import runpy
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
_orig = yaml.safe_load
_prof = sys.argv[sys.argv.index("--profile") + 1]


def _load(s):
    d = _orig(s)
    if isinstance(d, dict) and "baseline" in d and _prof.startswith("gcs_outage_t"):
        t = float(_prof.split("_t")[1])
        d[_prof] = [{"t": t, "cmd": "gcs_outage", "on": True}, {"t": t + 90.0, "cmd": "gcs_outage", "on": False}]
    return d


yaml.safe_load = _load
if os.environ.get("VARY"):
    from cdawn.eval import batch as _b  # noqa: E402
    _run = _b.run_one
    _b.run_one = lambda job: _run({**job, "vary": True})
sys.argv[0] = str(Path(__file__).resolve().parents[2] / "b02_worker5_20261117" / "fly.py")
runpy.run_path(sys.argv[0], run_name="__main__")
