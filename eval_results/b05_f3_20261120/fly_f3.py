"""B05 review F3's twin gate case: a live T_MAX_BATTERY drop to 15 min at mission time 900 s or 1250 s (profiles
`f3drop900`, `f3drop1250`), with every site appearing after the drop (set in the case, not in the scenario default:
`sites.timing.at_start` [0, 0], `window_s` [drop, the scenario's own end], the last at the window's end as the
organisers place it, S12). B04's gate driver (`../b04_worker2_20261118/fly_gate.py`: the seed varies the flight, fleet
`fleet_needed` + SPARES, default 1) on B02's flight driver; the run goes on until the last landing of whatever schedule
the drones hold then (a successor's included) plus 30 s, so nobody is cut off in the air.

    python eval_results/b05_f3_20261120/fly_f3.py --profile f3drop900 --rcomm 50 --seed 1 --out <dir>
"""
import os
import sys
from pathlib import Path

import yaml

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
from cdawn.eval import batch as _b  # noqa: E402

DROPS = {"f3drop900": 900.0, "f3drop1250": 1250.0}
_orig_load = yaml.safe_load


def _load(s):
    d = _orig_load(s)
    if isinstance(d, dict) and "baseline" in d:
        d.update({k: [{"t": t, "cmd": "set_param", "name": "t_max_battery_min", "value": 15}] for k, t in DROPS.items()})
    return d


yaml.safe_load = _load


def _last_landing(sim):
    """The latest landing of any schedule a drone holds, its successors included."""
    out = 0.0
    seen = set()
    for ag in sim.agents.values():
        s = getattr(ag, "conv", None)
        while s is not None and id(s) not in seen:
            seen.add(id(s))
            try:
                ll = s.last_landing_s()
            except ValueError:                   # code before 07 D182: a successor cut to no entry has no landing
                ll = None
            if ll is not None:
                out = max(out, ll)
            s = s.successor
    return out


_orig_make = _b.make_sim


def _make(job):
    sim = _orig_make(job)

    step = sim.step

    def step_and_extend():                       # `batch.run_one` loops while sim.t < sim.duration
        step()
        sim.duration = max(sim.duration, _last_landing(sim) + 30.0)
    sim.step = step_and_extend
    return sim


_b.make_sim = _make
_orig_run = _b.run_one


def _run(job):
    t_drop = DROPS[job["profile"]]
    from cdawn.config import load_scenario
    w1 = float(load_scenario(job["scenario"]).get("sites.timing.window_s")[1])
    ov = dict(job.get("overrides") or {})
    ov["sites"] = {"timing": {"at_start": [0, 0], "window_s": [t_drop, w1]}}
    return _orig_run({**job, "overrides": ov})


_b.run_one = _run
gate = root / "eval_results" / "b04_worker2_20261118" / "fly_gate.py"
sys.argv[0] = str(gate)
os.environ.setdefault("SPARES", "1")
exec(compile(gate.read_text(encoding="utf-8"), str(gate), "exec"), {"__name__": "__main__", "__file__": str(gate)})
