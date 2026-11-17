"""Gate item 3 after the take-off change: frontier mode replays bit for bit when the twin's take-off
delay (07 D106, `vehicle.takeoff`) is off, i.e. the autonomy's frontier mode is untouched; and the
hashes with it on, as the new reference. Same state hash as tests/test_truth_checks._state_hash.

    python eval_results/b02_worker5_20261117/frontier_hash.py
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.twin.sim import Simulation  # noqa: E402


def state_hash(seed: int, steps: int, overrides=None) -> str:
    sim = Simulation("uavsim_forest_500", seed=seed, log_dir=False, overrides=overrides)
    for _ in range(steps):
        sim.step()
    h = hashlib.sha256()
    for n, v in sorted(sim.vehicles.items()):
        h.update(n.encode())
        h.update(np.round(np.concatenate([v.pos, v.vel, [v.battery.energy_j]]), 9).tobytes())
    h.update(json.dumps([sim.rec.events[1:], sim.rec.judge], sort_keys=True, default=str).encode())
    return h.hexdigest()


ref = {}
for line in (Path(__file__).resolve().parents[1] / "b02_worker4_20261117" / "frontier_hash_after.txt").read_text().splitlines():
    s, n, h = line.split()
    ref[(int(s), int(n))] = h
for (seed, steps), h0 in ref.items():
    off = state_hash(seed, steps, {"vehicle": {"takeoff": None}})
    on = state_hash(seed, steps)
    print(f"seed {seed} steps {steps}: take-off delay off {off} {'== fourth session' if off == h0 else '!= fourth session ' + h0}; "
          f"on {on}")
