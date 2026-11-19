"""Brief B06 U13 (a)-(g), asked of B05 (07 D166): the `uavsim` runner logs what the console needs, and nothing else
changes. On the fake fleet of `test_uavsim_conveyor_hook.py`: the same flight flown twice, once with the console fields
and once without them (`_console_fields` returning nothing, the drone fields removed), writes the same events in the
same order with the same values, apart from those fields. Skipped where pymavlink is not installed."""
from __future__ import annotations

import json

import pytest

pytest.importorskip("pymavlink")

from cdawn.autonomy import relay  # noqa: E402

from tests.test_uavsim_conveyor_hook import _runner, b08_params  # noqa: E402,F401

DRONE_KEYS = ("slot", "yaw")
TOPO_KEYS = ("links", "network", "queued", "params", "gcs_up", "feasibility")


def _fly(params, tmp_path, console: bool):
    r, m, _ = _runner(params, tmp_path)
    if not console:
        r._console_fields = lambda: {}
    r.connect()
    while r.t < r.t_start + 400.0:
        r.step()
    r.finish("test")
    evs = [json.loads(line) for line in (tmp_path / "run" / "events.jsonl").read_text().splitlines()]
    # 07 D178's wall-time log appears only when the host is slow: it differs run to run, as `design_wall_s`
    return [e for e in evs if e.get("ev") != "runner_slow_step"], r


def _strip(evs):
    out = []
    for e in evs:
        e = dict(e)
        if e.get("ev") == "provenance":
            continue
        e.pop("design_wall_s", None)                     # wall seconds the schedule's design took: differs run to run
        if e.get("ev") == "state" and "drones" in e:
            e["drones"] = {n: {k: v for k, v in d.items() if k not in DRONE_KEYS} for n, d in e["drones"].items()}
        if e.get("ev") == "topology":
            e = {k: v for k, v in e.items() if k not in TOPO_KEYS}
        out.append(e)
    return out


@pytest.fixture(scope="module")
def flights(tmp_path_factory):
    d = tmp_path_factory.mktemp("console")
    p = d / "params.yaml"
    p.write_text("R_SAFE: 20\nR_COMM: 100\nT_MAX_BATTERY: 10\n", encoding="utf-8")
    a, ra = _fly(str(p), d / "with", True)
    b, rb = _fly(str(p), d / "without", False)
    return a, b, ra


def test_the_flight_is_otherwise_identical(flights):
    a, b, _ = flights
    assert len(a) == len(b)
    sa, sb = _strip(a), _strip(b)
    for x, y in zip(sa, sb):
        assert x == y


def test_the_console_fields_are_logged(flights):
    a, _, r = flights
    topo = [e for e in a if e.get("ev") == "topology"]
    state = [e for e in a if e.get("ev") == "state" and "drones" in e]
    assert topo and state
    last = topo[-1]
    assert set(TOPO_KEYS) <= set(last)
    assert last["links"] and all(len(x) == 4 and 0.0 <= x[2] <= 1.0 and isinstance(x[3], bool) for x in last["links"])
    assert any(x[3] for x in topo[len(topo) // 2]["links"])                 # some edge on the route tree mid-flight
    assert {"telemetry"} <= set(last["network"]) and isinstance(last["queued"], int)
    assert last["params"]["r_comm_m"] == pytest.approx(100.0) and "t_max_battery_s" in last["params"]
    s = r.gcs.turns.s
    assert last["feasibility"] == relay.feasibility_of(s.ch, s.tm, s.inp, len(r.agents))
    flying = [d for e in state for d in e["drones"].values() if d["phase"] == "AIR"]
    assert flying and all("slot" in d and "yaw" in d for d in flying)
    assert any(d["slot"].get("phase") == "station" for d in flying)


def test_feasibility_of_a_designed_line_is_the_analysers():
    """The split formatting gives the analyser's own numbers for the line it designs."""
    from cdawn.autonomy import formation as fm
    from cdawn.config import load_params, load_scenario, parse_manifest
    from cdawn.twin.sim import make_manifest
    from cdawn.twin.world import build_world
    sc = load_scenario("uavsim_forest_500")
    w = build_world(sc, 1)
    man = parse_manifest(make_manifest(sc, w, 20), "<t>")
    ep = load_params()
    inp = fm.inputs_from_scenario(sc, man, 50.0, ep.r_safe_m, ep.t_max_battery_s, 20)
    ch = fm.design(inp)
    assert relay.conveyor_feasibility(sc, man, 50.0, ep.r_safe_m, ep.t_max_battery_s, 20) == \
        relay.feasibility_of(ch, fm.step_timing(ch, inp), inp, 20)
