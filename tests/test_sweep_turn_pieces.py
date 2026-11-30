"""07 D247: a drone flying an outer-search piece (07 D223) does not hold a sweep turn (07 D164); every other airborne
drone still does. A piece's route never reads the sweep, so a turn changes nothing it flies; on 1 km the pieces fly
out of radio range and D164's whole-fleet test never let the turn go out (twin, flight A's layout at R_COMM 50, a new
region at (-300, -300) at 1300 s: `eval_results/flights_1km_20261127/` finding 2). The turn waits instead while a
piece's route is not clear of the turned line. Twin fleet on station at R_COMM 50 (500 m mirror, as
`test_sweep_turn_heard.py`); the piece is a stub order for one airborne drone, and when a turn helps is pinned by
stubbing `_first_over`, so the test is about the rule."""
from __future__ import annotations

from types import SimpleNamespace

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
    tel0 = {n: (dict(f.tel) if f.tel else None) for n, f in g.fleet.items()}
    monkeypatch.setattr(g, "_first_over", lambda s, x, y, t: t + (30.0 if s.sweep_turns else 200.0))
    s = g.turns.s
    g.t0 = next(t for t in (700.0 + 0.5 * k for k in range(400))
                if all(s.turn_ok(round(t + d + g.turn_lead, 3)) for d in (0.0, 2.0))
                and not any(g._cut_off_before(t + d, t + d + g.turn_lead) for d in (0.0, 2.0)))
    for f in g.fleet.values():
        if f.tel is not None:
            f.tel["t"] = g.t0
    yield g
    g.turns.s, g.turn_marks = s0, marks0
    del g.events[ev0:]
    for n, f in g.fleet.items():
        f.tel = tel0[n]


def _airborne(g):
    return sorted(f.name for f in g.fleet.values() if f.tel is not None and not f.tel["on_ground"] and not f.lost)


def _piece(g, monkeypatch, name, t, clear=True):
    """`name` flies a piece ordered by the GCS (launched before t, down long after), out of everyone's range."""
    f = g.fleet[name]
    route = SimpleNamespace(sysid=f.sysid, t0=t - 100.0, t_land=t + 600.0)
    monkeypatch.setattr(g, "residual", SimpleNamespace(routes={0: route}, down_out={}, flying=lambda *a: (route,),
                                                    mark=lambda *a: None))   # the emergency dispatch's mark (no route here)
    monkeypatch.setattr(g, "_routes_clear_with", lambda new, t_: clear)
    f.tel["t"] = t - 60.0                                         # last heard a minute ago
    f.tel["pos"] = (5000.0, 5000.0, 40.0)                         # far outside the line's band
    f.tel.pop("conv_entry", None)
    return f


def _turns(g, n0):
    return [e for e in g.events[n0:] if e["ev"] == "sweep_turn"]


def test_without_the_order_the_unheard_drone_holds_the_turn(gcs, monkeypatch):
    t = gcs.t0
    name = _airborne(gcs)[0]
    _piece(gcs, monkeypatch, name, t)
    monkeypatch.setattr(gcs, "residual", None)                    # D164 as before: nobody is on a piece
    n0 = len(gcs.events)
    gcs.emergency(100.0, 50.0, t)
    e = _turns(gcs, n0)
    assert len(e) == 1 and not e[0]["turn"] and name in e[0]["waiting_for"]


def test_a_drone_on_a_piece_does_not_hold_the_turn(gcs, monkeypatch):
    t = gcs.t0
    name = _airborne(gcs)[0]
    _piece(gcs, monkeypatch, name, t)
    assert name in gcs._unheard_airborne(t)                       # D164 alone would wait for it
    n0 = len(gcs.events)
    gcs.emergency(100.0, 50.0, t)
    e = _turns(gcs, n0)
    assert len(e) == 1 and e[0]["turn"] and "waiting_for" not in e[0]
    assert gcs.turns.s.sweep_turns == (t + gcs.turn_lead,) and gcs.turn_marks == []


def test_a_line_drone_still_holds_the_turn_beside_a_piece(gcs, monkeypatch):
    t = gcs.t0
    air = _airborne(gcs)
    _piece(gcs, monkeypatch, air[0], t)
    quiet = air[len(air) // 2]
    gcs.fleet[quiet].tel["t"] = t - gcs.turn_heard_s - 0.5
    s0 = gcs.turns.s
    n0 = len(gcs.events)
    gcs.emergency(100.0, 50.0, t)
    e = _turns(gcs, n0)
    assert len(e) == 1 and not e[0]["turn"] and e[0]["waiting_for"] == [quiet]
    assert gcs.turns.s is s0 and len(gcs.turn_marks) == 1


def test_a_piece_landed_after_its_order_holds_the_turn_again(gcs, monkeypatch):
    """Past its planned landing the GCS no longer counts it as on a piece: a drone still airborne then is held for."""
    t = gcs.t0
    name = _airborne(gcs)[0]
    f = _piece(gcs, monkeypatch, name, t)
    gcs.residual.routes[0].t_land = t - 1.0
    n0 = len(gcs.events)
    gcs.emergency(100.0, 50.0, t)
    e = _turns(gcs, n0)
    assert not e[0]["turn"] and f.name in e[0]["waiting_for"]


def test_the_turn_waits_while_a_piece_route_meets_the_turned_line(gcs, monkeypatch):
    t = gcs.t0
    _piece(gcs, monkeypatch, _airborne(gcs)[0], t, clear=False)
    s0 = gcs.turns.s
    n0 = len(gcs.events)
    gcs.emergency(100.0, 50.0, t)
    e = _turns(gcs, n0)
    assert len(e) == 1 and not e[0]["turn"] and e[0]["waiting_for"] == ["outer_search_route"]
    assert gcs.turns.s is s0 and len(gcs.turn_marks) == 1
    monkeypatch.setattr(gcs, "_routes_clear_with", lambda new, t_: True)   # clear again: it goes out next cycle
    gcs._turn_marks(t + 2.0)
    assert _turns(gcs, n0)[-1]["turn"] and gcs.turns.s.sweep_turns == (t + 2.0 + gcs.turn_lead,)


def _line_drones(g):
    s = g.turns.s
    return [f for f in g.fleet.values() if f.tel is not None and not f.tel["on_ground"] and not f.lost
            and f.tel.get("conv_entry") and f.tel.get("conv_tag", s.tag) == s.tag]


def test_a_drone_off_the_line_before_the_turn_flies_the_same_either_way(gcs):
    """`_off_line_by`: a drone up on the return layer before t_c has the same points under the turned schedule until
    it is on its pad again; a drone still on the line after t_c does not (the turn moves its slot)."""
    t = gcs.t0
    t_c = t + gcs.turn_lead
    s = gcs.turns.s
    turned = s.with_turn(t_c)
    assert turned is not s
    off = [f for f in _line_drones(gcs) if gcs._off_line_by(f, t_c)]
    on = [f for f in _line_drones(gcs) if not gcs._off_line_by(f, t_c)]
    assert off and on
    for f in off:
        e, pad = int(f.tel["conv_entry"]), tuple(f.spawn[:2])
        for k in range(0, 1201):
            tau = t + 0.5 * k
            assert s.where(tau, e, pad).pos == turned.where(tau, e, pad).pos, (f.name, tau)
    moved = [f for f in on if any(s.where(t + k, int(f.tel["conv_entry"]), tuple(f.spawn[:2])).pos
                                  != turned.where(t + k, int(f.tel["conv_entry"]), tuple(f.spawn[:2])).pos
                                  for k in range(0, 300))]
    assert moved


def test_an_unheard_drone_flying_home_does_not_hold_the_turn(gcs):
    t = gcs.t0
    t_c = t + gcs.turn_lead
    f = next(f for f in _line_drones(gcs) if gcs._off_line_by(f, t_c))
    f.tel["t"] = t - 60.0
    assert f.name in gcs._unheard_airborne(t)                     # D164 alone would wait for it
    n0 = len(gcs.events)
    gcs.emergency(100.0, 50.0, t)
    e = _turns(gcs, n0)
    assert len(e) == 1 and e[0]["turn"] and "waiting_for" not in e[0]
