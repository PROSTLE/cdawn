"""B06 item 4's targeted set: B04's gate driver (`../b04_worker2_20261118/fly_gate.py`, same arguments, fleet
`fleet_needed` + 1) with one more profile, `loss_trace`: the panel commands of the console run B06 traced
(`../b06_20261120/image_pending_trace.txt`; packet loss rising to 1.0 from 414 s, 0.87 from 569 s, off at 712 s, and a
bit-error rate of 1e-5 from 483 s to 772 s), at the times logged there. `loss_20` (scenarios/eval_profiles.yaml) flies
as it is. The profile is added in memory only; the scenario files are not changed.

    SPARES=1 python eval_results/b05_image_ack_20261121/fly_loss.py --profile loss_trace --rcomm 50 --seed 1 --out <dir>
"""
import sys
from pathlib import Path

import yaml

TRACE = [{"t": 102.6, "cmd": "set_param", "name": "loss", "value": 0.08},
         {"t": 180.6, "cmd": "set_param", "name": "loss", "value": 0.22},
         {"t": 236.8, "cmd": "set_param", "name": "loss", "value": 0.34},
         {"t": 277.6, "cmd": "set_param", "name": "loss", "value": 0.69},
         {"t": 414.0, "cmd": "set_param", "name": "loss", "value": 1.0},
         {"t": 483.4, "cmd": "set_param", "name": "ber", "value": 1.0e-5},
         {"t": 569.2, "cmd": "set_param", "name": "loss", "value": 0.87},
         {"t": 712.2, "cmd": "set_param", "name": "loss", "value": 0.0},
         {"t": 772.0, "cmd": "set_param", "name": "ber", "value": 0.0}]
_load = yaml.safe_load


def _with_trace(s, *a, **k):
    d = _load(s, *a, **k)
    if isinstance(d, dict) and "loss_20" in d:          # the eval profiles file
        d = {**d, "loss_trace": TRACE}
    return d


yaml.safe_load = _with_trace
gate = Path(__file__).resolve().parents[1] / "b04_worker2_20261118" / "fly_gate.py"
sys.argv[0] = str(gate)
exec(compile(gate.read_text(encoding="utf-8"), str(gate), "exec"), {"__name__": "__main__", "__file__": str(gate)})
