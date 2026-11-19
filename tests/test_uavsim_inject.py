"""Brief B05 step 1 (plan step W2.3): failure and disturbance injection on the `uavsim` runner (`inject.py`), against
the fake fleet of `test_uavsim_conveyor_hook.py` (8 drones, `R_COMM` 100, `T_MAX_BATTERY` 10 min, conveyor mode).
Each panel command is applied on the runner's tick and logged as the twin's `disturbance` event. Switch off goes
through B04's path (07 D145): radio silent at once, judged lost by the GCS that issued it, its landing route handed
over the panel's channel, landed by ArduPilot on open ground at the route's spot, never launched again, no RTL.
Skipped where pymavlink is not installed."""

from __future__ import annotations

import json
import math

import pytest

pytest.importorskip("pymavlink")

from cdawn.backends.uavsim.inject import Injector, load_schedule, send  # noqa: E402

from tests.test_uavsim_conveyor_hook import _runner, b08_params  # noqa: E402,F401
from tests.test_uavsim_runner import ML  # noqa: E402


def _disturbances(r, kind=None):
    return [e for e in r.rec.events if e.get("ev") == "disturbance" and (kind is None or e["kind"] == kind)]


def _first_link_on_station(r, after_s: float):
    """Fly until some drone is on station in a link slot; return its name."""
    while r.t < r.t_start + after_s + 300.0:
        r.step()
        if r.t < r.t_start + after_s:
            continue
        for n in r.agents:
            sl = r.slot_of(n)
            if sl.get("phase") == "station" and sl.get("slot_kind") == "link":
                return n
    raise AssertionError("no drone on station in a link slot")


@pytest.fixture(scope="module")
def switched(tmp_path_factory):
    """One fake-fleet flight: a drone on station in a link slot switched off from the panel, flown until it is down."""
    d = tmp_path_factory.mktemp("sw")
    p = d / "params.yaml"
    p.write_text("R_SAFE: 20\nR_COMM: 100\nT_MAX_BATTERY: 10\n", encoding="utf-8")
    r, m, copters = _runner(str(p), d)
    r.connect()
    r.injector = Injector(r, [], t0=r.t_start)
    victim = _first_link_on_station(r, 250.0)
    r.injector.submit({"cmd": "fail_uav", "name": victim})
    t_cmd = None
    packets_after = 0
    sent = r.net.send
    def counting_send(pkt):                       # every packet the radio is handed after the command
        nonlocal packets_after
        if t_cmd is not None and pkt.src == victim:
            packets_after += 1
        return sent(pkt)
    r.net.send = counting_send
    while r.t < r.t_start + 900.0:
        r.step()
        if t_cmd is None and _disturbances(r, "uav_failure"):
            t_cmd = _disturbances(r, "uav_failure")[0]["t"]
        ends = [e for e in r.rec.events if e.get("ev") == "sortie_end" and e["drone"] == victim]
        if ends and t_cmd is not None and ends[-1]["t"] > t_cmd and r.t > ends[-1]["t"] + 120.0:
            break
    r.finish("test")
    return r, m, copters, victim, t_cmd, packets_after


def test_switch_off_is_logged_as_the_twins_disturbance(switched):
    r, _, _, victim, t_cmd, _ = switched
    d = _disturbances(r, "uav_failure")
    assert len(d) == 1 and d[0]["drone"] == victim and d[0]["mode"] == "switch_off"
    assert d[0]["phase"] == "station" and d[0]["slot_kind"] == "link" and "slot" in d[0]
    assert d[0]["mission_t"] == pytest.approx(d[0]["t"] - r.t_start, abs=1e-3)
    assert victim in r.switched_off and victim in r.radio_off


def test_switch_off_goes_radio_silent_and_the_gcs_judges_it_lost(switched):
    r, _, _, victim, t_cmd, packets_after = switched
    assert packets_after == 0                                    # nothing leaves the airframe
    lost = [e for e in r.rec.events if e.get("ev") == "drone_lost_detected" and e["drone"] == victim]
    assert lost and lost[0]["why"] == "switched_off" and lost[0]["t"] == pytest.approx(t_cmd)
    topo = [e for e in r.rec.events if e.get("ev") == "topology" and e["t"] > t_cmd]
    assert topo and all(victim not in e["connected"] and victim in e["radio_off"] for e in topo)


def test_switch_off_lands_on_open_ground_through_the_panels_channel(switched):
    r, m, copters, victim, t_cmd, _ = switched
    ev = r.rec.events
    route = [e for e in ev if e.get("ev") == "switch_off_route" and e["drone"] == victim]
    handed = [e for e in ev if e.get("ev") == "switch_route_handed" and e["drone"] == victim]
    taken = [e for e in ev if e.get("ev") == "switch_route_taken" and e["drone"] == victim]
    assert len(route) == len(handed) == len(taken) == 1
    spot = route[0]["spot"]
    assert handed[0]["spot"] == spot and handed[0]["t"] >= route[0]["t"]
    end = [e for e in ev if e.get("ev") == "sortie_end" and e["drone"] == victim and e["t"] > t_cmd]
    assert len(end) == 1 and end[0]["how"] == "landed_out"
    assert end[0]["spot_err_m"] <= 1.0
    c = copters[victim]
    assert math.dist(c.landed_at[-1], spot) <= 1.0                 # ArduPilot landed it at the spot
    assert math.dist(c.landed_at[-1], m.vehicle(victim).spawn_enu[:2]) > 25.0     # not on its pad
    assert ML.MAV_CMD_NAV_RETURN_TO_LAUNCH not in c.commands


def test_switched_off_drone_never_launches_again(switched):
    r, _, _, victim, t_cmd, _ = switched
    arms = [e for e in r.rec.events if e.get("ev") == "pilot_arming" and e["drone"] == victim and e["t"] > t_cmd]
    assert arms == []
    assert r.pilots[victim].phase == "GROUND"
    swaps = [e for e in r.rec.events if e.get("ev") == "battery_swapped" and e["drone"] == victim and e["t"] > t_cmd]
    assert swaps == []                                           # no battery swap on open ground


# ---------------------------------------------------------------- the other panel commands, on a short flight

@pytest.fixture
def short(b08_params, tmp_path):
    r, m, copters = _runner(b08_params, tmp_path)
    r.connect()
    r.injector = Injector(r, [], t0=r.t_start)
    return r, m, copters


def test_radio_off_silences_one_drone_and_radio_on_restores_it(short):
    r, m, _ = short
    name = m.vehicles[0].name
    heard: dict[str, set] = {}
    for n, ag in r.agents.items():                 # what each other agent hears, and what the silenced one hears
        orig = ag.step
        def rec(t, dt, own, beacons, connected, n=n, orig=orig):
            heard.setdefault(n, set()).update(b.name for b in beacons)
            return orig(t, dt, own, beacons, connected)
        ag.step = rec
    while r.t < r.t_start + 5.0:
        r.step()
    assert any(name in v for k, v in heard.items() if k != name)      # heard while its radio is on
    r.injector.submit({"cmd": "radio", "name": name, "on": False})
    r.step()
    heard.clear()
    sent = []
    orig_send = r.net.send
    r.net.send = lambda pkt: (sent.append(pkt.src), orig_send(pkt))[1]
    for _ in range(20):
        r.step()
    assert name in r.radio_off and not r.net.connected(name)
    assert all(name not in v for k, v in heard.items() if k != name)  # nobody hears its beacons
    assert heard.get(name, set()) == set()                             # it hears nobody
    assert name not in sent                                            # it sends nothing
    assert [e["kind"] for e in _disturbances(r)] == ["radio_out"]
    r.injector.submit({"cmd": "radio", "name": name, "on": True})
    r.step()
    assert name not in r.radio_off
    assert [e["kind"] for e in _disturbances(r)] == ["radio_out", "radio_on"]


@pytest.mark.parametrize("param,key,value,logged", [
    ("ber", "ber", 1e-4, 1e-4),
    ("r_comm", "r_comm_m", 75.0, 75.0),
    ("r_safe", "r_safe_m", 25.0, 25.0),
])
def test_set_param_changes_the_live_value_and_logs_it(short, param, key, value, logged):
    r, _, _ = short
    r.step()
    r.injector.submit({"cmd": "set_param", "name": param, "value": value})
    r.step()
    assert getattr(r.live, key) == pytest.approx(value)
    d = _disturbances(r, "param")
    assert len(d) == 1 and d[0]["name"] == param and d[0]["value"] == pytest.approx(logged)
    assert r.live.snapshot()[key] == pytest.approx(value)          # what the next tick rebuilds the radio with


def test_t_max_battery_drop_rescales_every_battery(short):
    r, m, _ = short
    while r.t < r.t_start + 60.0:
        r.step()
    before = {n: b.energy_j for n, b in r.batt.items()}
    r.injector.submit({"cmd": "set_param", "name": "t_max_battery_min", "value": 5.0})
    r.step()
    assert r.live.t_max_battery_s == pytest.approx(300.0)
    d = _disturbances(r, "param")
    assert d and d[0]["name"] == "T_MAX_BATTERY" and d[0]["value"] == pytest.approx(5.0)
    assert all(r.batt[n].energy_j <= before[n] + 1e-6 for n in before)
    assert any(r.batt[n].energy_j < before[n] - 1.0 for n in before)


def test_emergency_gives_the_gcs_a_region_and_touches_no_world(short):
    r, _, _ = short
    called = []
    orig = r.gcs.emergency
    r.gcs.emergency = lambda x, y, t: (called.append((x, y, t)), orig(x, y, t))
    r.step()
    r.injector.submit({"cmd": "emergency", "x": 100.0, "y": -50.0})
    r.step()
    assert called and called[0][:2] == (100.0, -50.0)
    d = _disturbances(r, "emergency")
    assert len(d) == 1 and (d[0]["x"], d[0]["y"]) == (100.0, -50.0)


def test_unknown_or_bad_command_is_refused_and_logged(short):
    r, _, _ = short
    r.injector.submit({"cmd": "teleport", "name": "d0"})
    r.injector.submit({"cmd": "fail_uav", "name": "nobody"})
    r.step()
    refused = [e for e in r.rec.events if e.get("ev") == "inject_refused"]
    assert [e["cmd"] for e in refused] == ["teleport", "fail_uav"]
    assert _disturbances(r) == []


def test_schedule_file_applies_commands_at_their_mission_time(short, tmp_path):
    r, m, _ = short
    f = tmp_path / "inject.jsonl"
    f.write_text("# B05 test\n"
                 + json.dumps({"t": 30.0, "cmd": "set_param", "name": "r_comm", "value": 80}) + "\n\n"
                 + json.dumps({"t": 10.0, "cmd": "radio", "name": m.vehicles[2].name, "on": False}) + "\n",
                 encoding="utf-8")
    r.injector = Injector(r, load_schedule(f), t0=r.t_start)
    while r.t < r.t_start + 40.0:
        r.step()
    d = _disturbances(r)
    assert [e["kind"] for e in d] == ["radio_out", "param"]          # in time order, not file order
    assert d[0]["mission_t"] == pytest.approx(10.0, abs=1.5 * r.dt)
    assert d[1]["mission_t"] == pytest.approx(30.0, abs=1.5 * r.dt)


def test_schedule_lines_need_t_and_cmd(tmp_path):
    f = tmp_path / "bad.jsonl"
    f.write_text(json.dumps({"cmd": "radio", "name": "d0"}) + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_schedule(f)


def test_panel_endpoint_queues_commands_for_the_next_tick(short):
    r, m, _ = short
    port = r.injector.serve(0)
    try:
        assert send(port, {"cmd": "radio", "name": m.vehicles[3].name, "on": False}) == {"queued": True,
                                                                                          "cmd": "radio"}
        assert _disturbances(r) == []                                 # nothing happens off the runner's tick
        r.step()
        assert [e["kind"] for e in _disturbances(r)] == ["radio_out"]
    finally:
        r.injector.close()
