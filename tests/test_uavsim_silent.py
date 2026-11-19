"""Brief B05 step 3 (plan step W2.4, 07 D157): the evaluators' silent failure on the `uavsim` runner. They stop one
drone's SITL process; nothing tells our code. A drone whose own autopilot sends nothing for `autopilot_silent_s` of
simulation time while the others' clocks run has failed as an aircraft: the runner stops its software and its radio,
and the other drones and the GCS learn of it only from that silence (07 D146). Against the fake fleet of
`test_uavsim_conveyor_hook.py`: one fake autopilot on station in a link slot stops sending, as a killed `arducopter`
does. Skipped where pymavlink is not installed."""

from __future__ import annotations

import pytest

pytest.importorskip("pymavlink")

from tests.test_uavsim_conveyor_hook import _runner  # noqa: E402
from tests.test_uavsim_inject import _first_link_on_station  # noqa: E402


@pytest.fixture(scope="module")
def silenced(tmp_path_factory):
    d = tmp_path_factory.mktemp("silent")
    p = d / "params.yaml"
    p.write_text("R_SAFE: 20\nR_COMM: 100\nT_MAX_BATTERY: 10\n", encoding="utf-8")
    r, m, copters = _runner(str(p), d)
    r.connect()
    victim = _first_link_on_station(r, 250.0)
    assert victim != m.vehicles[0].name            # the runner's clock blocks on the first link (not under test)
    sent = {"before": 0, "after": 0}
    t_kill = r.t
    killed = {"on": False}
    orig_send = r.net.send

    def counting_send(pkt):
        if pkt.src == victim:
            sent["after" if killed["on"] else "before"] += 1
        return orig_send(pkt)
    r.net.send = counting_send
    for _ in range(20):                              # it talks while its autopilot runs
        r.step()
    c = copters[victim]
    c.physics = lambda: None                         # the autopilot process is gone: no message from it again
    c.q.clear()
    killed["on"], t_kill = True, r.t
    while r.t < t_kill + 200.0:
        r.step()
    r.finish("test")
    return r, m, victim, t_kill, sent


def _ev(r, name, drone=None):
    return [e for e in r.rec.events if e.get("ev") == name and (drone is None or e.get("drone") == drone)]


def test_silent_autopilot_is_noticed_within_its_threshold(silenced):
    r, _, victim, t_kill, _ = silenced
    s = _ev(r, "autopilot_silent")
    assert [e["drone"] for e in s] == [victim]       # only the stopped drone; the others' clocks never lag that far
    thr = r.cfg.autopilot_silent_s
    assert thr < s[0]["silence_s"] <= thr + 2 * r.dt
    assert s[0]["t"] - t_kill <= thr + 2 * r.dt
    assert s[0]["pilot_phase"] == "AIR" and s[0].get("slot_kind") == "link"


def test_a_failed_aircraft_falls_radio_silent(silenced):
    r, _, victim, _, sent = silenced
    t_s = _ev(r, "autopilot_silent")[0]["t"]
    assert sent["before"] > 0
    topo = [e for e in _ev(r, "topology") if e["t"] > t_s]
    assert topo and all(victim not in e["connected"] and victim in e["radio_off"] for e in topo)
    assert victim in r.autopilot_dead and victim in r.radio_off


def test_the_gcs_judges_it_lost_from_silence_alone(silenced):
    r, _, victim, _, _ = silenced
    t_s = _ev(r, "autopilot_silent")[0]["t"]
    lost = _ev(r, "drone_lost_detected", victim)
    assert lost and lost[0]["t"] >= t_s and lost[0]["why"] != "switched_off"
    assert _ev(r, "disturbance") == [] and _ev(r, "switch_route_handed") == []   # no panel command was involved


def test_the_others_fly_on_and_the_wreck_is_not_waited_for(silenced):
    r, m, victim, t_kill, _ = silenced
    assert r.t >= t_kill + 200.0
    later = [e for e in _ev(r, "state") if "drones" in e and e["t"] > t_kill + 100.0]
    assert later and all(victim in e["drones"] for e in later)
    assert all(e["clock_spread_s"] < r.cfg.autopilot_silent_s for e in later)   # the wreck's clock left out
    end = _ev(r, "mission_end")[0]
    assert end["autopilot_dead"] == [victim]
    r.pilots[victim].phase = "AIR"                   # a wreck stays where Gazebo leaves it: never "home"
    others = {n: p.phase for n, p in r.pilots.items() if n != victim}
    assert r.all_home() == all(ph == "GROUND" for ph in others.values())


def test_the_first_drone_can_fail_too(tmp_path):
    """The runner's clock blocks on one link; the evaluators may stop that drone's autopilot."""
    p = tmp_path / "params.yaml"
    p.write_text("R_SAFE: 20\nR_COMM: 100\nT_MAX_BATTERY: 10\n", encoding="utf-8")
    r, m, copters = _runner(str(p), tmp_path)
    r.connect()
    first = m.vehicles[0].name
    while r.t < r.t_start + 60.0:
        r.step()
    c = copters[first]
    c.physics = lambda: None
    c.q.clear()
    t_kill = r.t
    while r.t < t_kill + 30.0:
        r.step()
    assert [e["drone"] for e in _ev(r, "autopilot_silent")] == [first]
    assert first in r.radio_off
