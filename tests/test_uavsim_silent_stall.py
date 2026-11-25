"""07 D232: a runner stall is not a dead autopilot. In B14's `uavsim` flight B the GCS step took 32-48 s wall; after it,
11 live links lagged the runner's clock by 3.2-3.4 sim s while they delivered their socket backlog, the old D157 check
judged all 11 dead in one tick, and 7 drones hovered uncommanded to the end (1.04 m, sorties to 3304 s). Against the fake
fleet of `test_uavsim_conveyor_hook.py`: (1) links whose messages arrive 4 s late but keep arriving are never judged
silent; (2) a link that really falls silent is judged dead (D157 unchanged) and, if it comes back, is restored. Skipped
where pymavlink is not installed."""

from __future__ import annotations

from collections import deque

import pytest

pytest.importorskip("pymavlink")

from tests.test_uavsim_conveyor_hook import _runner  # noqa: E402


def _params(tmp_path):
    p = tmp_path / "params.yaml"
    p.write_text("R_SAFE: 20\nR_COMM: 100\nT_MAX_BATTERY: 10\n", encoding="utf-8")
    return str(p)


def _ev(r, name):
    return [e for e in r.rec.events if e.get("ev") == name]


def _lag(c, lag_s):
    """The copter's messages reach the runner later and later, up to `lag_s` sim s late, all of them, in order, never
    stopping: a backlog being drained (0.5 s of lag per sim s)."""
    held: deque = deque()
    orig = c.recv_match
    t_begin = c.w.t

    def recv_match(blocking=False, timeout=None):
        while c.q:
            held.append((c.w.t, c.q.popleft()))
        if held and held[0][0] <= c.w.t - min(lag_s, 0.5 * (c.w.t - t_begin)):
            return held.popleft()[1]
        return None

    def release():
        c.q.extendleft(m for _, m in reversed(held))
        held.clear()
        c.recv_match = orig
    c.recv_match = recv_match
    return release


def test_lagging_links_that_still_deliver_are_not_dead(tmp_path):
    r, m, copters = _runner(_params(tmp_path), tmp_path)
    r.connect()
    while r.t < r.t_start + 120.0:
        r.step()
    victims = [v.name for v in m.vehicles[2:6]]          # never the first link: the runner's clock blocks on it
    releases = [_lag(copters[n], 4.0) for n in victims]
    t0 = r.t
    lagged = False
    while r.t < t0 + 30.0:
        r.step()
        lagged = lagged or any(r.links[n].t is not None and r.t - r.links[n].t > r.cfg.autopilot_silent_s
                               for n in victims)
    assert lagged                                        # the old check would have fired on them
    for rel in releases:
        rel()
    while r.t < t0 + 60.0:
        r.step()
    assert _ev(r, "autopilot_silent") == []
    assert not (set(victims) & (r.autopilot_dead | r.radio_off))
    assert all(r.t - r.links[n].t <= r.cfg.autopilot_silent_s for n in victims)


def test_a_silent_link_is_dead_and_restored_when_it_comes_back(tmp_path):
    r, m, copters = _runner(_params(tmp_path), tmp_path)
    r.connect()
    while r.t < r.t_start + 120.0:
        r.step()
    n = m.vehicles[3].name
    c = copters[n]
    held: deque = deque()
    orig = c.recv_match

    def swallow(blocking=False, timeout=None):           # nothing reaches the runner from this autopilot
        while c.q:
            held.append(c.q.popleft())
        return None
    c.recv_match = swallow
    t0 = r.t
    while r.t < t0 + 10.0:
        r.step()
    s = _ev(r, "autopilot_silent")
    assert [e["drone"] for e in s] == [n] and n in r.autopilot_dead and n in r.radio_off   # D157 as before
    c.recv_match = orig                                  # it talks again (fresh messages only)
    while r.t < t0 + 20.0:
        r.step()
    back = _ev(r, "autopilot_back")
    assert [e["drone"] for e in back] == [n] and back[0]["t"] > s[0]["t"]
    assert n not in r.autopilot_dead and n not in r.radio_off


def test_a_radio_the_panel_cut_stays_cut_after_a_restore(tmp_path):
    r, m, copters = _runner(_params(tmp_path), tmp_path)
    r.connect()
    while r.t < r.t_start + 60.0:
        r.step()
    n = m.vehicles[3].name
    r.radio_off.add(n)                                   # the panel's radio out, before any silence
    c = copters[n]
    orig = c.recv_match

    def swallow(blocking=False, timeout=None):
        c.q.clear()
        return None
    c.recv_match = swallow
    t0 = r.t
    while r.t < t0 + 10.0:
        r.step()
    assert n in r.autopilot_dead
    c.recv_match = orig
    while r.t < t0 + 20.0:
        r.step()
    assert n not in r.autopilot_dead and n in r.radio_off
