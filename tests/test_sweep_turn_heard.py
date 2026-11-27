"""B04 review F1, fixed by B05 (07 D164): the GCS sends a sweep turn only while every airborne drone it has not judged
lost has telemetry *sent* within `turn_heard_s` (= `sweep_turn_lead_s` - 2 planning cycles), so each holds the next roster before
the turn takes effect. Otherwise the mark waits and is tried again every planning cycle with a fresh `t_c`, and is
dropped once the turn no longer brings the region under a footprint sooner. Twin fleet on station at R_COMM 50; when a
turn helps is pinned by stubbing `_first_over`, so the test is about the rule, not about one region's geometry."""
from __future__ import annotations

import pytest

from cdawn.twin.sim import Simulation


@pytest.fixture(scope="module")
def flown():
    s = Simulation("uavsim_forest_500", seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                   fleet=20, params_override={"R_COMM": 50.0}, use_tuned=False)
    while s.t < 700.0:
        s.step()
    return s


@pytest.fixture
def gcs(flown, monkeypatch):
    g = flown.gcs
    s0, marks0, ev0 = g.turns.s, list(g.turn_marks), len(g.events)
    tel0 = {n: (f.tel or {}).get("t") for n, f in g.fleet.items()}
    helps = {"on": True}

    def first_over(s, x, y, t):                 # turned schedule: over in 30 s; straight on: in 200 s (or flipped)
        turned = bool(s.sweep_turns)
        return t + (30.0 if turned == helps["on"] else 200.0)
    monkeypatch.setattr(g, "_first_over", first_over)
    g.helps = helps
    s = g.turns.s                                # a mark time whose turns at +0, +2 and +4 s are all allowed (`turn_ok`)
    g.t0 = next(t for t in (700.0 + 0.5 * k for k in range(400))
                if all(s.turn_ok(round(t + d + g.turn_lead, 3)) for d in (0.0, 2.0, 4.0))
                and not any(g._cut_off_before(t + d, t + d + g.turn_lead) for d in (0.0, 2.0, 4.0)))
    yield g
    g.turns.s, g.turn_marks = s0, marks0
    del g.events[ev0:]
    for n, f in g.fleet.items():
        if f.tel is not None:
            f.tel["t"] = tel0[n]


def _airborne(g):
    return sorted(f.name for f in g.fleet.values() if f.tel is not None and not f.tel["on_ground"] and not f.lost)


def _turns(g, n0):
    return [e for e in g.events[n0:] if e["ev"] == "sweep_turn"]


def test_threshold_is_the_lead_less_two_planning_cycles(flown):
    g = flown.gcs
    assert g.turn_heard_s == pytest.approx(g.turn_lead - 2.0 * g.plan_period)
    assert g.turn_heard_s > 0.0


def test_every_drone_heard_the_turn_goes_out_at_the_mark(gcs):
    t = gcs.t0
    for f in gcs.fleet.values():
        if f.tel is not None:
            f.tel["t"] = t
    n0 = len(gcs.events)
    gcs.emergency(100.0, 50.0, t)
    e = _turns(gcs, n0)
    assert len(e) == 1 and e[0]["turn"] and e[0]["t_c"] == pytest.approx(t + gcs.turn_lead)
    assert "waiting_for" not in e[0] and gcs.turn_marks == []
    assert gcs.turns.s.sweep_turns == (t + gcs.turn_lead,)


def test_an_unheard_drone_holds_the_turn_until_it_is_heard(gcs):
    t = gcs.t0
    air = _airborne(gcs)
    assert len(air) >= 10
    for f in gcs.fleet.values():
        if f.tel is not None:
            f.tel["t"] = t
    quiet = air[len(air) // 2]
    gcs.fleet[quiet].tel["t"] = t - gcs.turn_heard_s - 0.5
    s0 = gcs.turns.s
    n0 = len(gcs.events)
    gcs.emergency(100.0, 50.0, t)
    e = _turns(gcs, n0)
    assert len(e) == 1 and not e[0]["turn"] and e[0]["waiting_for"] == [quiet]
    assert gcs.turns.s is s0 and len(gcs.turn_marks) == 1               # nothing sent: nobody can fly it late
    gcs._turn_marks(t + 2.0)                                            # still silent: waits, no second line
    assert gcs.turns.s is s0 and len(_turns(gcs, n0)) == 1
    gcs.fleet[quiet].tel["t"] = t + 3.9                                    # heard again
    gcs._turn_marks(t + 4.0)
    e = _turns(gcs, n0)[-1]
    assert e["turn"] and e["t_c"] == pytest.approx(t + 4.0 + gcs.turn_lead)
    assert e["t_mark"] == pytest.approx(t) and e["waited_s"] == pytest.approx(4.0)
    assert gcs.turn_marks == [] and gcs.turns.s.sweep_turns == (t + 4.0 + gcs.turn_lead,)


def test_a_drone_judged_lost_does_not_hold_the_turn(gcs):
    t = gcs.t0
    for f in gcs.fleet.values():
        if f.tel is not None:
            f.tel["t"] = t
    lost = _airborne(gcs)[0]
    gcs.fleet[lost].tel["t"] = t - 60.0
    gcs._conv_lost[lost] = t - 30.0
    try:
        n0 = len(gcs.events)
        gcs.emergency(100.0, 50.0, t)
        assert _turns(gcs, n0)[0]["turn"]
    finally:
        gcs._conv_lost.pop(lost, None)


def test_a_waiting_turn_that_no_longer_helps_is_dropped(gcs):
    t = gcs.t0
    for f in gcs.fleet.values():
        if f.tel is not None:
            f.tel["t"] = t
    quiet = _airborne(gcs)[0]
    gcs.fleet[quiet].tel["t"] = t - 30.0
    s0 = gcs.turns.s
    gcs.emergency(100.0, 50.0, t)
    assert len(gcs.turn_marks) == 1
    gcs.helps["on"] = False                                             # the line now reaches it sooner straight on
    n0 = len(gcs.events)
    gcs._turn_marks(t + 2.0)
    e = _turns(gcs, n0)
    assert len(e) == 1 and not e[0]["turn"] and "waiting_for" not in e[0]
    assert gcs.turn_marks == [] and gcs.turns.s is s0


def test_a_lost_link_drone_cuts_off_the_line_outboard_and_the_turn_waits(gcs):
    """The hole a lost link slot leaves: every drone outboard of it has no route until the hole closes."""
    from cdawn.autonomy import conveyor as cv
    t = gcs.t0
    for f in gcs.fleet.values():
        if f.tel is not None:
            f.tel["t"] = t
    s = gcs.turns.s
    on = []
    for f in gcs.fleet.values():
        e = f.tel and f.tel.get("conv_entry")
        if e and not f.tel["on_ground"]:
            sp = s.where(t, int(e), tuple(f.spawn[:2]))
            if sp.phase == cv.STATION:
                on.append((sp.q, f.name))
    on.sort()
    q_lost, lost = on[0]                                 # the slot nearest the mast: the whole line is outboard
    gcs._conv_lost[lost] = t
    try:
        cut = gcs._cut_off_before(t, t + gcs.turn_lead)
        assert lost not in cut and {n for q, n in on if q > q_lost + 1.5} <= set(cut)
        n0 = len(gcs.events)
        gcs.emergency(100.0, 50.0, t)
        e = _turns(gcs, n0)[0]
        # 07 D247: a cut-off drone already off the line before t_c (flying home) flies the same either way and no
        # longer holds the turn; every other cut-off drone still does
        t_c = t + gcs.turn_lead
        home = {n for n in cut if gcs._off_line_by(gcs.fleet[n], t_c)}
        assert home < set(cut)
        assert not e["turn"] and set(e["waiting_for"]) == set(cut) - home and len(gcs.turn_marks) == 1
    finally:
        gcs._conv_lost.pop(lost, None)
