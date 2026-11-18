"""Brief B04 step 5 (07 D153): the line turns toward an emergency region. The turn is the sweep's own reversal (rest at
`sweep_accel`, back from rest), a pure function of time and the shared turn times; it rides every roster, and every
drone that hears it flies the same schedule as the GCS."""
from __future__ import annotations

import math

import numpy as np
import pytest

from cdawn.autonomy import formation as fm
from cdawn.twin.sim import Simulation


@pytest.fixture(scope="module")
def sim():
    s = Simulation("uavsim_forest_500", seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                   fleet=20, params_override={"R_COMM": 50.0}, use_tuned=False)
    return s


def test_a_turn_is_continuous_and_no_harder_than_the_sweeps_own_reversal(sim):
    s = sim.gcs.turns.s
    a = fm.sweep_accel(s.ch, s.inp)
    for t_c in (760.0, 900.0):
        n = s.with_turn(t_c)
        assert n is not s and n.sweep_turns == (t_c,)
        T = np.arange(t_c - 5.0, t_c + 120.0, 0.05)
        W = np.array([n.w_rate(t) for t in T])
        assert np.abs(np.diff(W[:, 0])).max() < 0.05 * fm.sweep_speed(s.ch, s.inp) + 1e-6   # no jump in w
        assert np.abs(np.diff(W[:, 1]) / 0.05).max() <= a * (1 + 1e-6)                      # rate changes at a
        assert (W[:, 0] >= s.ch.w_lo - 1e-6).all() and (W[:, 0] <= s.ch.w_hi + 1e-6).all()
        assert all(n.w_at(t) == s.w_at(t) for t in np.arange(t_c - 30.0, t_c, 0.5))          # nothing before t_c
        r0 = s.w_rate(t_c)[1]
        assert math.copysign(1, n.w_rate(t_c + 30.0)[1]) == -math.copysign(1, r0)            # it turned


def test_no_turn_while_filling_and_a_turn_is_idempotent(sim):
    s = sim.gcs.turns.s
    assert s.with_turn(s.sweep_t0 - 1.0) is s
    n = s.with_turn(900.0)
    assert n.with_turn(900.0) is n


def test_the_roster_carries_the_turn_and_a_drone_flies_it(sim):
    s = sim.gcs.turns.s
    sim.gcs.turns.s = s.with_turn(900.0)
    msg = sim.gcs.turns.message(850.0)
    assert (s.tag, 900.0) in msg.turns
    ag = next(iter(sim.agents.values()))
    ag._on_roster(msg, 850.0)
    assert ag.conv.sweep_turns == (900.0,)
    assert all(ag.conv.w_at(t) == sim.gcs.turns.s.w_at(t) for t in np.arange(890.0, 1000.0, 1.0))
    sim.gcs.turns.s = s
