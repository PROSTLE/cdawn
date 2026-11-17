"""Brief B02 fifth session, step 5: launch turns handed over by the GCS with an effect time (07 D99, D118).

The rule under test: the GCS changes the owner of a step only if its take-off is at least T_eff away and only
away from a drone that has shown it holds a roster; a drone launches on a step only if its newest roster names
it and was sent less than T_eff before the take-off. Whatever is lost, two drones never launch on one step.
"""
from __future__ import annotations

import itertools
import random

import pytest

from cdawn.autonomy import conveyor as cv
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.eval.conveyor_harness import World, clock_fleet, run_handover_case
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world


@pytest.fixture(scope="module")
def world100():
    sc = load_scenario("uavsim_forest_500")
    ep = load_params()
    w = build_world(sc, 1)
    man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<test>")
    return World.build(sc, man, 100.0, ep.r_safe_m, ep.t_max_battery_s)


def _sched(W, n_drones):
    sysids = sorted(W.pads)[:n_drones]
    s = cv.Schedule.build(W.ch, W.inp, W.timing, W.timing.takeoff_s, sysids, W.descent_mps, W.landing_budget_s,
                          W.swap_s)
    s.t_eff = W.t_eff_s
    return s, sysids


def test_roster_view_overrides_and_turns():
    base = cv.Roster((1, 2, 3))
    v = cv.RosterView(base, {4: 9, 5: 3})
    assert [v.owner(j) for j in range(1, 8)] == [1, 2, 3, 9, 3, 3, 1]
    assert list(itertools.islice(v.turns(3, 0), 4)) == [3, 5, 6, 9]
    assert list(itertools.islice(v.turns(9, 0), 3)) == [4]          # a spare: only the step it was given
    assert list(itertools.islice(v.turns(2, 0), 2)) == [2, 8]       # step 5 is no longer its turn


def test_launch_rule_and_non_participant(world100):
    s, _ = _sched(world100, 19)
    j = 20
    tk = s.takeoff_at(j)
    assert s.may_launch(j, None)                                     # never heard a roster: the manifest holds
    assert s.may_launch(j, tk - s.t_eff + 1.0)
    assert not s.may_launch(j, tk - s.t_eff - 1.0)


def test_keeper_moves_turns_only_beyond_t_eff_and_hands_back(world100):
    s, sysids = _sched(world100, 19)
    k = cv.TurnKeeper(s, s.t_eff)
    movable = {s.tag: set(sysids)}
    t = 500.0
    lost = s.roster.owner(s.effect_step(t) + 3)
    fit = set(sysids) - {lost}
    made = k.update(t, sysids, fit, movable)
    assert made, "the lost drone's turns go to someone"
    for (_t, tag, j, a, b) in made:
        assert s.takeoff_at(j) >= t + s.t_eff - 1e-6
        assert a == lost and b != lost
    # back again: its turns return to it, again only beyond T_eff
    t2 = t + 50.0
    back = k.update(t2, sysids, set(sysids), movable)
    assert back and all(b == lost and s.takeoff_at(j) >= t2 + s.t_eff - 1e-6 for (_t, _g, j, a, b) in back)
    # a drone that never showed a roster keeps its turns whatever the GCS thinks of it
    k2 = cv.TurnKeeper(s, s.t_eff)
    assert k2.update(t, sysids, fit, {s.tag: set(sysids) - {lost}}) == []


@pytest.mark.parametrize("seed", range(8))
def test_never_two_launches_on_one_step(world100, seed):
    """The D99 rule as built, abstracted from flight: the GCS's view of who is fit flaps at random, rosters
    are lost at random (to every drone independently), the GCS goes silent and restarts at random. At
    every step's take-off, count the drones whose newest roster names them and lets them launch."""
    rng = random.Random(seed)
    s, sysids = _sched(world100, 19)
    k = cv.TurnKeeper(s, s.t_eff)
    held: dict[int, tuple[float, dict]] = {}                         # drone -> (h, overrides) it holds
    participants = set()
    loss = rng.choice((0.0, 0.3, 0.6, 0.9))
    fit = set(sysids)
    silent_until = -1.0
    launched = {}
    next_j = 1
    t = 0.0
    while t < 3000.0:
        t += 1.0
        if rng.random() < 0.02:
            fit = {x for x in sysids if rng.random() > 0.2}
        if rng.random() < 0.002:
            silent_until = t + rng.uniform(10.0, 600.0)
        if rng.random() < 0.001:
            k.restart(t)
        if t >= silent_until:
            k.update(t, sysids, fit, {s.tag: set(participants)})
            msg = k.message(t)
            if msg is not None:
                for x in sysids:
                    if rng.random() >= loss:
                        held[x] = (msg.h, dict(msg.tags[0][1]))
                        participants.add(x)
        while s.takeoff_at(next_j) <= t:
            j = next_j
            who = []
            for x in sysids:
                h, ov = held.get(x, (None, {}))
                if cv.RosterView(s.roster, ov).owner(j) == x and s.may_launch(j, h):
                    who.append(x)
            launched[j] = who
            next_j += 1
    assert all(len(v) <= 1 for v in launched.values()), {j: v for j, v in launched.items() if len(v) > 1}
    assert sum(1 for v in launched.values() if v) > 0


def test_harness_lost_drone_is_replaced(world100):
    """Harness, R_COMM 100, a chain drone lost at rest, no beacon loss: the spare flies its later turns."""
    from dataclasses import replace
    lim = 3 * world100.ch.n_slots * world100.ch.period_s
    with_gcs = run_handover_case(world100, clock_fleet, "h_lost", 0.0, 1, lim)
    without = run_handover_case(replace(world100, t_eff_s=None), clock_fleet, "h_lost", 0.0, 1, lim)
    assert with_gcs.passed and not with_gcs.double_launches and with_gcs.breach_ticks == 0
    assert with_gcs.handovers > 0
    assert with_gcs.turns_unflown < without.turns_unflown


def test_a_geometry_change_announced_by_the_gcs_with_beacons_lost(world100):
    """R_SAFE 20 -> 25 announced in the GCS's rosters at 30 % loss, one pad drone deaf to the GCS. A first build
    remembered the step a pilot had launched on by its number only, so on the new line a pilot flew the step
    with its old number that had been handed to a spare: two drones at the apron at once (harness, 13.4 m)."""
    from cdawn.eval.conveyor_harness import run_geometry_case
    lim = 3 * world100.ch.n_slots * world100.ch.period_s
    r = run_geometry_case(world100, clock_fleet, "rsafe_20_to_25_gcs", 0.3, 1, lim, world100.t_eff_s)
    assert r.passed and r.breach_ticks == 0 and not r.double_launches
