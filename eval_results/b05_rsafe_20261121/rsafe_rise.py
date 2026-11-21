"""B05 for B06: R_SAFE raised live while the line is in the air (twin). One flight of `uavsim_forest_500`, conveyor,
fleet `fleet_needed` + 1 (B04's gate fleet; 20 at `R_COMM` 50 as in B06's console run), `R_SAFE` set to `--rsafe` at
`--t` s (`--vary`: the seed varies the flight, 07 D139, as in B04's gate set) with the twin's own `set_param` (the console's slider), nothing else changed. Batch logs carry no periodic
positions, so this flight logs them: every tick it takes every pair of airborne drones (the twin's own `_airborne`, the
set its separation check uses) and keeps each pair closer than the live `R_SAFE`, with both drones' conveyor phase as
last flown (`Agent.conv_slot`), state, entry and whether it was airborne at the change (the line in the air). Writes
`<out>/below.jsonl` (one row per tick and pair below), `<out>/poses.jsonl` (airborne drones every 1 s) and
`<out>/summary.json`.

    python eval_results/b05_rsafe_20261121/rsafe_rise.py <code root> --rcomm 50 --rsafe 28 --seed 1310420345 --out <dir>
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("root")
ap.add_argument("--rcomm", type=float, default=50.0)
ap.add_argument("--rsafe", type=float, required=True)
ap.add_argument("--t", type=float, default=190.0)
ap.add_argument("--seed", type=int, default=1310420345)
ap.add_argument("--fleet", type=int, default=None)
ap.add_argument("--vary", action="store_true", help="the seed varies the flight (07 D139), as B04's gate driver")
ap.add_argument("--out", required=True)
a = ap.parse_args()
ROOT = Path(a.root).resolve()
sys.path.insert(0, str(ROOT))
import numpy as np  # noqa: E402

from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.eval import batch  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402


def fleet_for(r_comm: float) -> int:                     # B04's gate fleet (fly_gate.py: fleet_needed + SPARES=1)
    sc = load_scenario("uavsim_forest_500")
    ep = load_params()
    w = build_world(sc, 1)
    man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<rsafe>")
    ch = fm.design(fm.inputs_from_scenario(sc, man, r_comm, ep.r_safe_m, ep.t_max_battery_s))
    return min(ch.fleet_needed + 1, len(w.pads))


out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
fleet = a.fleet or fleet_for(a.rcomm)
job = {"scenario": "uavsim_forest_500", "seed": a.seed, "profile": f"rsafe{a.rsafe:g}", "schedule": [], "fleet": fleet,
       "params": {"R_COMM": a.rcomm}, "overrides": {"policy": {"mode": "conveyor"}}, "log_dir": str(out / "logs"),
       "use_tuned": False, "vary": a.vary}
w0 = time.time()
sim = batch.make_sim(job)
dt = sim.dt
changed = False
in_air_at_change: set[str] = set()
below = open(out / "below.jsonl", "w")
poses = open(out / "poses.jsonl", "w")
next_pose = 0.0


def who(n: str) -> dict:
    ag = sim.agents[n]
    cs = ag.conv_slot
    return {"drone": n, "phase": None if cs is None else cs[0], "task": None if cs is None else cs[2],
            "state": ag.state, "entry": ag.conv_entry, "bridge": ag.conv_bridge is not None,
            "z": round(float(sim.vehicles[n].pos[2]), 1), "line": n in in_air_at_change}


while sim.t < sim.duration - 1e-9:
    if not changed and sim.t >= a.t:
        sim.set_param("r_safe", a.rsafe)
        changed = True
        in_air_at_change = {n for n, v in sim.vehicles.items() if sim._airborne(v)}
    sim.step()
    names = [n for n, v in sim.vehicles.items() if sim._airborne(v)]
    if sim.t >= next_pose:
        poses.write(json.dumps({"t": round(sim.t, 2), "p": {n: [round(float(x), 2) for x in sim.vehicles[n].pos]
                                                               for n in names}}) + "\n")
        next_pose += 1.0
    if not changed or len(names) < 2:
        continue
    r = sim.live.r_safe_m
    P = np.array([sim.vehicles[n].pos for n in names])
    D = np.linalg.norm(P[:, None, :] - P[None, :, :], axis=2)
    iu = np.triu_indices(len(names), 1)
    for i, j in zip(*iu):
        if D[i, j] < r:
            below.write(json.dumps({"t": round(sim.t, 2), "d": round(float(D[i, j]), 2), "r_safe": r,
                                    "a": who(names[i]), "b": who(names[j])}) + "\n")
below.close()
poses.close()
fin = sim.finish()
viol = [e for e in sim.rec.judge if e.get("ev") == "separation_violation"]
summ = {"seed": a.seed, "vary": a.vary, "rcomm": a.rcomm, "rsafe": a.rsafe, "t_change": a.t, "fleet": fleet, "dt": dt,
        "line_in_air": sorted(in_air_at_change), "twin_separation_violations": len(viol),
        "min_sep_m": None if math.isinf(sim.min_sep) else round(sim.min_sep, 2), "min_sep_pair": sim.min_sep_pair,
        "changes": [e for e in sim.rec.events if e.get("ev") in ("conveyor_change_announced",)][:4],
        "run_dir": fin["run_dir"], "wall_s": round(time.time() - w0, 1)}
(out / "summary.json").write_text(json.dumps(summ, indent=1, default=str))
print(json.dumps({k: v for k, v in summ.items() if k != "changes"}, default=str))
