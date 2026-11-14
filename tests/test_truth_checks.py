"""Truth-side checks in the twin (07 D35, 08 L12) and replay determinism (08 §2.3).

The judge counts what the twin's truth checks see, so a drone the checks cannot see is a hole in
every safety number we report."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from cdawn.twin.sim import Simulation

ROOT = Path(__file__).resolve().parents[1]


def _open_valley_point(sim: Simulation, below_pad_m: float):
    """A crown-free cell in the search area whose ground lies `below_pad_m` under the apron."""
    w = sim.world
    pad_z = min(p[2] for p in w.pads)
    xs, ys = w.grid.centres()
    x0, x1, y0, y1 = w.extent
    for i in np.argsort(w.ground.min(axis=1)):
        for j in np.argsort(w.ground[i]):
            x, y = float(xs[i]), float(ys[j])
            if not (x0 < x < x1 and y0 < y < y1):
                continue
            ii, jj = w.grid.ij(x, y)
            if w.optical_depth[ii, jj] == 0 and w.ground_z(x, y) < pad_z - below_pad_m:
                return x, y
    pytest.skip("no open valley cell below the apron in this seed")


def _put_airborne(sim: Simulation, name: str, x: float, y: float, z: float) -> None:
    v = sim.vehicles[name]
    v.pos = np.array([x, y, z], float)
    v.vel = np.zeros(3)
    v.on_ground = False


@pytest.fixture(scope="module")
def sim1k():
    return Simulation("forest_1km", seed=3, log_dir=False)


def test_low_flight_in_a_valley_is_checked(sim1k):
    """Two drones 5 m apart, 1 m over a valley floor below pad height: the old pad-height test hid them."""
    sim = sim1k
    x, y = _open_valley_point(sim, below_pad_m=3.0)
    a, b = list(sim.vehicles)[:2]
    g = sim.world.ground_z(x, y)
    _put_airborne(sim, a, x, y, g + 1.0)
    _put_airborne(sim, b, x + 5.0, y, sim.world.ground_z(x + 5.0, y) + 1.0)
    n0 = len(sim.rec.judge)
    sim._truth_checks()
    seen = [e for e in sim.rec.judge[n0:] if e["ev"] == "separation_violation"]
    assert seen and set(seen[0]["pair"]) == {a, b}


def test_flying_into_the_ground_is_a_collision():
    sim = Simulation("forest_1km", seed=3, log_dir=False)
    x, y = _open_valley_point(sim, below_pad_m=0.0)
    name = list(sim.vehicles)[0]
    _put_airborne(sim, name, x, y, sim.world.ground_z(x, y) - 0.3)
    sim._truth_checks()
    hits = [e for e in sim.rec.judge if e["ev"] == "collision" and e["kind"] == "uav-ground"]
    assert len(hits) == 1 and hits[0]["drone"] == name
    assert not sim.vehicles[name].alive and sim.vehicles[name].status == "crashed"


def test_settling_on_the_own_pad_is_not_a_collision():
    sim = Simulation("forest_1km", seed=3, log_dir=False)
    name = list(sim.vehicles)[0]
    px, py, pz = sim.vehicles[name].pad
    _put_airborne(sim, name, px, py, pz + 0.5)
    sim._truth_checks()
    assert not [e for e in sim.rec.judge if e["ev"] == "collision"]
    assert sim.vehicles[name].alive


def _state_hash(seed: int, steps: int) -> str:
    sim = Simulation("uavsim_forest_500", seed=seed, log_dir=False)
    for _ in range(steps):
        sim.step()
    h = hashlib.sha256()
    for n, v in sorted(sim.vehicles.items()):
        h.update(n.encode())
        h.update(np.round(np.concatenate([v.pos, v.vel, [v.battery.energy_j]]), 9).tobytes())
    body = sim.rec.events[1:]                          # [0] is provenance (wall-clock free, but not needed)
    h.update(json.dumps([body, sim.rec.judge], sort_keys=True, default=str).encode())
    return h.hexdigest()


def _hash_in_new_process(seed: int, steps: int, hashseed: str) -> str:
    code = f"from tests.test_truth_checks import _state_hash; print(_state_hash({seed}, {steps}))"
    env = {**os.environ, "PYTHONHASHSEED": hashseed}
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, check=True)
    return out.stdout.strip().splitlines()[-1]


def test_replay_is_deterministic():
    """Same scenario, seed and parameters in two fresh processes with different string-hash seeds ->
    identical state and logs (a judge replays a run in a new process; set order must not leak in)."""
    steps = 900                                         # 180 sim s at the 0.2 s step: launch, transit, first sweep
    assert _hash_in_new_process(7, steps, "1") == _hash_in_new_process(7, steps, "2")
