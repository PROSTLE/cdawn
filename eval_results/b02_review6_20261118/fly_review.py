"""B02 sixth review: fly the worker's driver through the fifth review's `fly_extra.py` (take-off delays, drops) with
two more drop times, from a clean worktree of the reviewed commit. Usage:
    WT=<worktree at 487ddea> python fly_review.py --profile drop_rot600 --rcomm 50 --seed 1 --out <dir>
"""
import os, runpy, sys
from pathlib import Path
import yaml

WT = Path(os.environ["WT"]).resolve()
sys.path.insert(0, str(WT))
EXTRA = {
    "drop_rot600": [{"t": 600, "cmd": "set_param", "name": "t_max_battery_min", "value": 15}],
    "drop_rot1500": [{"t": 1500, "cmd": "set_param", "name": "t_max_battery_min", "value": 15}],
}
_orig = yaml.safe_load
def _load(s):
    d = _orig(s)
    if isinstance(d, dict) and "baseline" in d:
        d.update(EXTRA)
    return d
yaml.safe_load = _load
sys.argv[0] = str(WT / "eval_results" / "b02_review5_20261118" / "fly_extra.py")
runpy.run_path(sys.argv[0], run_name="__main__")
