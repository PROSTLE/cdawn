"""B05's targeted set for the blackout rejoin (07 D195): B04's gate driver (`../b04_worker2_20261118/fly_gate.py`, same
arguments, fleet `fleet_needed` + 1, the seed varying the flight) with two more profiles, each a bit-error rate of 1
over the pad-launch (fill) period, when pad drones are due to take off every line step (23.6 s at `R_COMM` 50 in the
user's run, fill to about 330 s):
  `blk_trace`: the user's console sequence of 2026-11-21 (1e-5 at 86.2 s, 1 at 127.6 s, 1e-2 at 256.6 s, 0 at 298.8 s);
  `blk_late`:  1 from 200.0 s to 330.0 s, then 0 (the end of the fill).
The profiles are added in memory only; the scenario files are not changed. The gate flights never miss a turn, so
the rejoin code never runs in them; these do.

    SPARES=1 python eval_results/b05_blackout_20261121/fly_blackout.py --profile blk_trace --rcomm 50 --seed 1 --out <dir>
"""
import sys
from pathlib import Path

import yaml

PROFILES = {
    "blk_trace": [{"t": 86.2, "cmd": "set_param", "name": "ber", "value": 1.0e-5},
                  {"t": 127.6, "cmd": "set_param", "name": "ber", "value": 1.0},
                  {"t": 256.6, "cmd": "set_param", "name": "ber", "value": 1.0e-2},
                  {"t": 298.8, "cmd": "set_param", "name": "ber", "value": 0.0}],
    "blk_late": [{"t": 200.0, "cmd": "set_param", "name": "ber", "value": 1.0},
                 {"t": 330.0, "cmd": "set_param", "name": "ber", "value": 0.0}],
}
_load = yaml.safe_load


def _with_profiles(s, *a, **k):
    d = _load(s, *a, **k)
    if isinstance(d, dict) and "loss_20" in d:          # the eval profiles file
        d = {**d, **PROFILES}
    return d


yaml.safe_load = _with_profiles
gate = Path(__file__).resolve().parents[1] / "b04_worker2_20261118" / "fly_gate.py"
sys.argv[0] = str(gate)
exec(compile(gate.read_text(encoding="utf-8"), str(gate), "exec"), {"__name__": "__main__", "__file__": str(gate)})
