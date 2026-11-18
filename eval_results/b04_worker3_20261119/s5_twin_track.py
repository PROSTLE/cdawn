"""B04 S5: how far the twin's airframe falls behind its scheduled point on B10's case (uavsim_forest_500, 19 drones,
R_COMM 50, T_MAX_BATTERY 20 min, seed 1, conveyor), every 0.5 s to `--until`, per phase; the ten worst samples on
station with the slot q and the scheduled speed there. The twin's airframe: per-axis a_max, lag tau, dead time
(`vehicle` block, 07 D74/D78), the same values ArduCopter was fitted to.

    python eval_results/b04_worker3_20261119/s5_twin_track.py --until 1300
"""
import argparse
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from cdawn.autonomy import conveyor as cv  # noqa: E402
from cdawn.twin.sim import Simulation  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--until", type=float, default=1300.0)
ap.add_argument("--seed", type=int, default=1)
a = ap.parse_args()
sim = Simulation("uavsim_forest_500", seed=a.seed, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                 fleet=19, params_override={"R_COMM": 50.0, "T_MAX_BATTERY": 20.0}, use_tuned=False)
s = sim.conveyor
by, worst = {}, []
nxt = 0.0
while sim.t < a.until:
    sim.step()
    if sim.t + 1e-9 < nxt:
        continue
    nxt = sim.t + 0.5
    for n, ag in sim.agents.items():
        v = sim.vehicles[n]
        e = ag.conv_entry
        if e is None or v.on_ground or not v.alive:
            continue
        sp = s.where(sim.t, e, tuple(ag.home[:2]))
        x = np.array([sp.pos[0], sp.pos[1], ag.home[2] + sp.pos[2]])
        d = float(np.linalg.norm(np.asarray(v.pos) - x))
        ph = cv.PHASE_NAME[sp.phase]
        by.setdefault(ph, []).append(d)
        if sp.phase == cv.STATION:
            p1 = s.where(sim.t + 0.25, e, tuple(ag.home[:2])).pos
            p0 = s.where(sim.t - 0.25, e, tuple(ag.home[:2])).pos
            worst.append((d, round(sim.t, 1), n, e, round(sp.q, 2), round(math.dist(p0[:2], p1[:2]) / 0.5, 2)))
print(f"twin, B10's case, seed {a.seed}, to {a.until:g} s: offset from the scheduled point (m)")
print("phase    n      median  p95    max")
for ph, L in sorted(by.items()):
    L = np.array(L)
    print(f"{ph:8s} {len(L):6d}  {np.median(L):6.2f} {np.percentile(L, 95):6.2f} {L.max():6.2f}")
worst.sort(reverse=True)
print("\nten worst on station: offset, t, drone, entry, q, scheduled speed m/s")
for w in worst[:10]:
    print("  ", w)
