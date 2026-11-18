"""Brief B04 step 0: B02's flight driver (`../b02_worker5_20261117/fly.py`, same arguments) with the seed varying the
flight (`job["vary"]`, `python -m cdawn.eval.batch --vary`): loss time and lost drone inside the profile's window,
take-off delays and dead time from `vehicle.vary`. Profiles are those of `scenarios/eval_profiles.yaml`.

    python eval_results/b04_worker1_20261118/fly_vary.py --profile fail1 --rcomm 50 --seed 3 --out <dir>
"""
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.eval import batch as _b  # noqa: E402

_orig = _b.run_one


def _run_one(job):
    return _orig({**job, "vary": True})


_b.run_one = _run_one
sys.argv[0] = str(Path(__file__).resolve().parent.parent / "b02_worker5_20261117" / "fly.py")
runpy.run_path(sys.argv[0], run_name="__main__")
