"""B02 fifth review: fly the worker's driver (`../b02_worker5_20261117/fly.py`) on profiles that are not in
`scenarios/eval_profiles.yaml`, without editing it. Same arguments as fly.py; the extra profiles are below.

    python eval_results/b02_review5_20261118/fly_extra.py --profile drop_rot1200 --rcomm 100 --seed 1 --out <dir>
"""
import runpy
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

EXTRA = {
    # a live T_MAX_BATTERY drop to 15 min during rotation (the check set's endurance_drop falls just after the fill)
    "drop_rot1200": [{"t": 1200, "cmd": "set_param", "name": "t_max_battery_min", "value": 15}],
    "drop_rot900": [{"t": 900, "cmd": "set_param", "name": "t_max_battery_min", "value": 15}],
}
_orig = yaml.safe_load


def _load(s):
    d = _orig(s)
    if isinstance(d, dict) and "baseline" in d:
        d.update(EXTRA)
    return d


yaml.safe_load = _load

# Optional: uavsim's take-off delays instead of the scenario's 9 s in the twin's physics only (the schedule still
# plans 9 s). REVIEW_FIRST_ARM_S: the run's first launch (B03 review, takeoff_delay.txt: 17.50-20.25 s);
# REVIEW_ARM_S: every other launch (6.95-7.30 s there).
import os  # noqa: E402

from cdawn.twin import sim as _simmod  # noqa: E402

_FIRST = os.environ.get("REVIEW_FIRST_ARM_S")
_LATER = os.environ.get("REVIEW_ARM_S")
if _FIRST or _LATER:
    _orig_takeoff = _simmod.Simulation._takeoff

    def _takeoff(self, v, tau):
        tp = self.takeoff_handoff
        if tp is None:
            return _orig_takeoff(self, v, tau)
        first = getattr(self, "_review_first", None)
        if first is None and v.on_ground and self.agents[v.name].state == "TAKEOFF":
            self._review_first = first = v.name
        n = v.extra.get("_review_launches", 0)
        arm = float(_FIRST) if (_FIRST and v.name == first and n == 0) else float(_LATER or tp["arm_to_air_s"])
        self.takeoff_handoff = {**tp, "arm_to_air_s": arm}
        try:
            had = "takeoff_t" in v.extra
            out = _orig_takeoff(self, v, tau)
            if had and "takeoff_t" not in v.extra:
                v.extra["_review_launches"] = n + 1
            return out
        finally:
            self.takeoff_handoff = tp

    _simmod.Simulation._takeoff = _takeoff
here = Path(__file__).resolve().parent
sys.argv[0] = str(here.parent / "b02_worker5_20261117" / "fly.py")
runpy.run_path(sys.argv[0], run_name="__main__")
