"""B02 seventh review: fly the worker's driver (`../b02_worker5_20261117/fly.py`) with one drone failed at a chosen
time (role any, as `fail1`), without editing `scenarios/eval_profiles.yaml`. `fail1` fails the first airborne drone at
600 s, and a seed moves only the markers, so the batch's ten `fail1` runs are one failure; this flies it at others.

    python eval_results/b02_review7_20261118/fly_failtimes.py --profile fail1_t750 --rcomm 50 --seed 1 --out <dir>

Profile names: fail1_t<seconds>, or fail1n<k>_t<seconds> to fail the k-th airborne drone (0-based) instead of the first.
"""
import runpy
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
_orig = yaml.safe_load
_prof = sys.argv[sys.argv.index("--profile") + 1]


def _load(s):
    d = _orig(s)
    if isinstance(d, dict) and "baseline" in d and _prof.startswith("fail1"):
        head, t = _prof.split("_t")
        k = int(head[6:]) if head.startswith("fail1n") else 0
        d[_prof] = [{"t": float(t), "cmd": "fail", "role": "any", "pick_index": k}]
    return d


yaml.safe_load = _load

from cdawn.eval import batch as _b  # noqa: E402

_orig_apply = _b._apply


def _apply(sim, step):
    k = step.get("pick_index", 0)
    if step["cmd"] == "fail" and k:
        pick = [n for n, v in sim.vehicles.items() if v.alive and not v.on_ground]
        if len(pick) > k:
            sim.fail_uav(pick[k])
        return
    return _orig_apply(sim, step)


_b._apply = _apply
here = Path(__file__).resolve().parent
sys.argv[0] = str(here.parent / "b02_worker5_20261117" / "fly.py")
runpy.run_path(sys.argv[0], run_name="__main__")
