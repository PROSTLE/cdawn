"""B04 step 2's gate driver: B02's flight driver (`../b02_worker5_20261117/fly.py`, same arguments) with the seed varying
the flight (`../b04_worker1_20261118/fly_vary.py`, 07 D139) and the fleet at the analyser's `fleet_needed` plus SPARES
(env, default 1) drones (`../b02_review7_20261118/fly_fleet.py`): the fleet step 2 (a) adopts (07 D144).

    SPARES=1 python eval_results/b04_worker2_20261118/fly_gate.py --profile fail2 --rcomm 50 --seed 3 --out <dir>
"""
import os
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
from cdawn.eval import batch as _b  # noqa: E402

_orig = _b.run_one
_b.run_one = lambda job: _orig({**job, "vary": True})
drv = root / "eval_results" / "b02_worker5_20261117" / "fly.py"
src = drv.read_text(encoding="utf-8")
old = "    return min(ch.fleet_needed, len(w.pads))"
assert old in src, "fly.py changed"
src = src.replace(old, f"    return min(ch.fleet_needed + {int(os.environ.get('SPARES', '1'))}, len(w.pads))")
sys.argv[0] = str(drv)
exec(compile(src, str(drv), "exec"), {"__name__": "__main__", "__file__": str(drv)})
