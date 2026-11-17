"""Brief B08 step 1-2: the runner's conveyor hook against the fake fleet of `test_uavsim_runner.py`.

Eight fake ArduCopters on the organisers' first eight pads, `R_COMM` 100, `T_MAX_BATTERY` 10 min (the
flight B08 asks for). Checks that the runner attaches the twin's schedule with its clock origin at the
end of `connect()`, that drones take off in roster order on their scheduled times, that after
`--launch-until` no drone on its pad gets a further turn, and that the run ends with every drone home
on its own pad and no sortie over `T_MAX_BATTERY`. Skipped where pymavlink is not installed."""

from __future__ import annotations

import math

import pytest

pytest.importorskip("pymavlink")

from cdawn.backends.uavsim import runner as R  # noqa: E402
from cdawn.backends.uavsim.link import MavLink  # noqa: E402
from cdawn.config.manifest import parse_manifest  # noqa: E402

from tests.test_uavsim_runner import ML, FakeCopter, NoCamera, World  # noqa: E402

PADS8 = [(-356.0, -15.0), (-356.0, -9.0), (-356.0, -3.0), (-356.0, 3.0), (-356.0, 9.0), (-356.0, 15.0),
         (-362.0, -15.0), (-362.0, -9.0)]


def manifest8():
    vehicles = [{"name": f"d{i}", "sysid": i + 1, "spawn": {"enu": [x, y, 0.195, 0, 0, 0]},
                 "endpoints": {"mavlink": "fake"},
                 "capabilities": {"sensors": [{"kind": "camera.rgb", "ros": {"topic": f"/d{i}/cam"}}]}}
                for i, (x, y) in enumerate(PADS8)]
    return parse_manifest({"world": {"name": "rescue", "origin": {"latitude_deg": 0.0, "longitude_deg": 0.0}},
                           "roi": {"mission_extent_enu": [-250, 250, -250, 250]},
                           "gcs": {"pose_enu": [-365, 0, 0, 0, 0, 0], "pads": 24},
                           "targets": {"roi_count": 10, "marker": {"dictionary": "4x4_50", "size_m": 3.0,
                                                                    "ids": list(range(10))}},
                           "vehicles": vehicles}, "<test>")


@pytest.fixture
def b08_params(tmp_path):
    p = tmp_path / "params.yaml"
    p.write_text("R_SAFE: 20\nR_COMM: 100\nT_MAX_BATTERY: 10\n", encoding="utf-8")
    return str(p)


def _runner(params, tmp_path, mode="conveyor"):
    w = World()
    m = manifest8()
    copters = {v.name: FakeCopter(w, v.sysid, v.spawn_enu) for v in m.vehicles}
    links = {v.name: MavLink(v, source_system=250, conn=copters[v.name]) for v in m.vehicles}
    r = R.Runner(scenario="uavsim_forest_500", out=tmp_path / "run", manifest=m, params_path=params,
                 links=links, feed=NoCamera(), decoder=object(), overrides={"policy": {"mode": mode}})
    return r, m, copters


def test_frontier_stays_the_default(b08_params, tmp_path):
    r, _, _ = _runner(b08_params, tmp_path, mode="frontier")
    r.connect()
    assert r.mode == "frontier" and r.conveyor is None


def test_schedule_is_the_twins_with_origin_at_connect(b08_params, tmp_path):
    from cdawn.autonomy.conveyor import schedule_from_scenario
    r, m, _ = _runner(b08_params, tmp_path)
    r.connect()
    s = r.conveyor
    assert s is not None and all(a.conv is s for a in r.agents.values())
    twin = schedule_from_scenario(r.sc, m, 100.0, 20.0, 600.0)
    assert (s.ch.n_slots, s.ch.n_link) == (twin.ch.n_slots, twin.ch.n_link) == (5, 4)
    # B08 flew 86.0 s and 69.86 s; since the take-off counts ArduCopter's arm-to-air time (B02 fifth session,
    # 07 D109) the same case is 85.66 s and 69.17 s, with the take-off 25.6 s instead of 19.0 s; since the fill
    # holds the sweep and has no phase 1 (07 D116) a fill step is the apron's take-off hold, not a rotation step;
    # with the 36.5 s landing budget (07 D129) the period of this fleet-limited line is 87.08 s
    assert s.ch.period_s == pytest.approx(87.08, abs=0.05) and s.tm.step_s == pytest.approx(69.17, abs=0.05)
    assert s.tm.fill_period_s == pytest.approx(s.ch.apron_hold_s) and s.tm.fill_period_s < s.tm.step_s
    assert s.tm.takeoff_s == pytest.approx(25.64, abs=0.05)
    for j in range(1, 20):                       # same schedule, moved by t_start
        assert s.takeoff_at(j) - r.t_start == pytest.approx(twin.takeoff_at(j))
        assert s.descent_start(j) - r.t_start == pytest.approx(twin.descent_start(j))
    assert s.takeoff_at(1) == pytest.approx(r.t_start)
    ev = [e for e in r.rec.events if e.get("ev") == "conveyor_schedule"]
    assert len(ev) == 1 and ev[0]["turns"][0]["takeoff"] == pytest.approx(0.0)


def test_conveyor_flies_on_the_clock_and_ends_home_after_launch_cutoff(b08_params, tmp_path):
    r, m, copters = _runner(b08_params, tmp_path)
    r.connect()
    t0, s = r.t_start, r.conveyor
    launch_until = s.takeoff_at(3) + 10.0       # steps 1-3 launch (take-offs at 0, 69.9, 139.8 s)
    while r.t < t0 + 1200.0:
        r.step(allow_launch=r.t < launch_until)
        if r.t >= launch_until and r.all_home():
            break
    r.finish("test")
    assert r.all_home(), {n: p.phase for n, p in r.pilots.items()}
    ev = r.rec.events
    arms = [e for e in ev if e.get("ev") == "pilot_arming"]
    assert [e["drone"] for e in arms] == ["d0", "d1", "d2"]          # roster order, nothing after the cut-off
    for k, e in enumerate(arms, start=1):
        assert e["t"] == pytest.approx(s.takeoff_at(k), abs=1.5 * r.dt)   # on the clock, within a tick
    assert all(e["t"] < launch_until for e in arms)
    ends = [e for e in ev if e.get("ev") == "sortie_end"]
    assert len(ends) == 3 and all(e["how"] == "landed" for e in ends)
    assert all(e["duration_s"] <= 600.0 for e in ends)                 # T_MAX_BATTERY 10 min
    for name in ("d0", "d1", "d2"):
        c = copters[name]
        assert c.max_alt > 15.0 and c.landed_at
        assert math.dist(c.landed_at[-1], m.vehicle(name).spawn_enu[:2]) < 0.5
        assert ML.MAV_CMD_NAV_RETURN_TO_LAUNCH not in c.commands
    assert any(e.get("ev") == "conveyor_turn_withheld" for e in ev)
    assert all(not copters[f"d{i}"].landed_at for i in range(3, 8))     # never launched
