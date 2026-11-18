"""B02 seventh session, small item (b), F11: fly one run with the check-set driver (`../b02_worker5_20261117/fly.py`, same
arguments) and, for every safety-layer command change, record the neighbour that triggered it: its sysid, state,
position and velocity as the beacon gave them, how far each drone is from its own scheduled point (07 D119), the straight-line closest approach the layer predicted (own desired
velocity, the neighbour's beacon velocity, `policy.cpa_horizon_s`), and where both drones' clock schedules put them
then and over the horizon (`Schedule.where`): the closest approach the plan itself flies. Writes `$TRACE` (jsonl).

    TRACE=out.jsonl python eval_results/b02_worker7_20261118/f11_trace.py --profile baseline --rcomm 85 --seed 1 --out <dir>
"""
import json
import math
import os
import runpy
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from cdawn.autonomy import safety as SF  # noqa: E402
from cdawn.twin import sim as S  # noqa: E402

ROWS = []
SIM = {}
_filter = SF.SafetyLayer.filter


def filter_(self, t, sysid, pos, v_des, beacons, floor_z, **kw):
    n0 = len(self.interventions)
    out = _filter(self, t, sysid, pos, v_des, beacons, floor_z, **kw)
    if len(self.interventions) > n0 and max(abs(x) for x in self.interventions[-1]["dv"]) > 0.01:
        p, v = np.asarray(pos, float), np.asarray(v_des, float)
        H = self.cfg.horizon_s
        worst = None
        for b in beacons:
            if b.on_ground:
                continue
            r, w = np.asarray(b.pos, float) - p, np.asarray(b.vel, float) - v
            ww = float(w @ w)
            ts = 0.0 if ww < 1e-9 else min(max(-float(r @ w) / ww, 0.0), H)
            cpa = float(np.linalg.norm(r + w * ts))
            if worst is None or cpa < worst[0]:
                worst = (cpa, ts, b)
        row = dict(self.interventions[-1], own_pos=[round(float(x), 2) for x in p], own_v_des=[round(float(x), 2) for x in v])
        if worst is not None:
            cpa, ts, b = worst
            row.update(nb=b.sysid, nb_state=b.state, nb_pos=[round(float(x), 2) for x in b.pos],
                       nb_vel=[round(float(x), 2) for x in b.vel], dist_now=round(float(np.linalg.norm(np.asarray(b.pos) - p)), 2),
                       predicted_cpa=round(cpa, 2), predicted_at_s=round(ts, 2))
            sim = SIM.get("sim")
            sch = getattr(sim, "conveyor", None)
            if sch is not None:
                try:   # the plan: both drones where their schedules put them, over the horizon
                    ent = {d.sysid: getattr(d, "conv_entry", None) for d in sim.agents.values()}
                    pads = {v.sysid: (float(v.spawn_enu[0]), float(v.spawn_enu[1])) for v in sim.manifest.vehicles}
                    e1, e2 = ent.get(sysid), ent.get(b.sysid)
                    if e1 is not None and e2 is not None:
                        # how far each is from its own scheduled point now (07 D119 leaves the pair to the schedule
                        # only while both are within a quarter of the buffer of theirs)
                        row["own_off_schedule_m"] = round(math.dist(sch.where(t, e1, pads[sysid]).pos, p), 2)
                        row["nb_off_schedule_m"] = round(math.dist(sch.where(t, e2, pads[b.sysid]).pos, np.asarray(b.pos, float)), 2)
                        d = min(math.dist(sch.where(t + k * 0.1, e1, pads[sysid]).pos, sch.where(t + k * 0.1, e2, pads[b.sysid]).pos)
                                for k in range(int(H / 0.1) + 1))
                        row["planned_min_over_horizon"] = round(d, 2)
                except Exception as exc:  # noqa: BLE001
                    row["planned_err"] = repr(exc)
        ROWS.append(row)
    return out


SF.SafetyLayer.filter = filter_
_init = S.Simulation.__init__


def init(self, *a, **k):
    _init(self, *a, **k)
    SIM["sim"] = self


S.Simulation.__init__ = init
_fin = S.Simulation.finish


def finish(self):
    Path(os.environ["TRACE"]).write_text("\n".join(json.dumps(r, default=str) for r in ROWS) + "\n")
    return _fin(self)


S.Simulation.finish = finish
sys.argv[0] = str(ROOT / "eval_results/b02_worker5_20261117/fly.py")
runpy.run_path(sys.argv[0], run_name="__main__")
