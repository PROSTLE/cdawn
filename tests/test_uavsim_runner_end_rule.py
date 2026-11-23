"""Brief B09 flight 2: the `uavsim` runner keeps the end rule of brief B02 step 2 (07 D114).

The runner moves the twin's schedule to its clock origin with `Schedule.shifted`, so the line's end
(`last_entry`, the last landing window) comes with it, and the run can end on the schedule's own end
instead of `--launch-until`. Uses the fake fleet of `test_uavsim_conveyor_hook.py`, with the site window
cut short so the line ends within a short test. Skipped where pymavlink is not installed."""

from __future__ import annotations

import math

import pytest

pytest.importorskip("pymavlink")

from cdawn.autonomy.conveyor import schedule_from_scenario  # noqa: E402
from cdawn.backends.uavsim import runner as R  # noqa: E402
from cdawn.backends.uavsim.link import MavLink  # noqa: E402

from tests.test_uavsim_conveyor_hook import b08_params, manifest8  # noqa: E402,F401
from tests.test_uavsim_runner import ML, FakeCopter, NoCamera, World  # noqa: E402

WINDOW_END_S = 150.0


def _runner(params, tmp_path):
    w = World()
    m = manifest8()
    copters = {v.name: FakeCopter(w, v.sysid, v.spawn_enu) for v in m.vehicles}
    links = {v.name: MavLink(v, source_system=250, conn=copters[v.name]) for v in m.vehicles}
    r = R.Runner(scenario="uavsim_forest_500", out=tmp_path / "run", manifest=m, params_path=params,
                 links=links, feed=NoCamera(), decoder=object(),
                 overrides={"policy": {"mode": "conveyor"}, "sites": {"timing": {"window_s": [0.0, WINDOW_END_S]}}})
    return r, m, copters


def test_runner_keeps_the_line_end(b08_params, tmp_path):
    r, m, _ = _runner(b08_params, tmp_path)
    r.connect()
    s = r.conveyor
    twin = schedule_from_scenario(r.sc, m, 100.0, 20.0, 600.0)
    assert twin.last_entry is not None and s.last_entry == twin.last_entry
    assert s.last_landing_s() == pytest.approx(twin.last_landing_s() + r.t_start)
    for j in range(1, twin.last_entry + 1):
        assert s.takeoff_at(j) - r.t_start == pytest.approx(twin.takeoff_at(j))
        assert s.descent_start(j) - r.t_start == pytest.approx(twin.descent_start(j))


def test_run_ends_home_after_the_line_end(b08_params, tmp_path):
    r, m, copters = _runner(b08_params, tmp_path)
    r.connect()
    s, t0 = r.conveyor, r.t_start
    last_down = s.last_landing_s()
    while r.t < t0 + 3000.0:                       # as runner.main without --launch-until
        r.step(allow_launch=True)
        if r.t > last_down and r.all_home():
            break
    r.finish("test")
    assert r.all_home() and r.t > last_down
    ev = r.rec.events
    # brief B12 (07 D212): the GCS may send drones over the area the line never covers; their launches are not the
    # line's and may come after its end, so the end rule is checked on the line's own sorties
    exc = {(e["drone"], round(e["t"], 3)) for e in ev if e.get("ev") == "excursion_launch"}
    arms_all = [e for e in ev if e.get("ev") == "pilot_arming"]
    arms = [e for e in arms_all if (e["drone"], round(e["t"], 3)) not in exc]
    assert len(arms_all) - len(arms) == len(exc)
    assert 0 < len(arms) <= s.last_entry
    assert all(e["t"] <= s.takeoff_at(s.last_entry) + 1.5 * r.dt for e in arms)   # nobody after the end
    exc_drones = {d for d, _ in exc}
    ends_all = [e for e in ev if e.get("ev") == "sortie_end"]
    ends = [e for e in ends_all if e["drone"] not in exc_drones]
    assert len(ends) == len(arms) and all(e["how"] == "landed" for e in ends)
    # an excursion lands on its pad or on an open-ground spot of its own, inside its battery limit
    out = [e for e in ends_all if e["drone"] in exc_drones]
    assert len(out) == len(exc) and all(e["how"] in ("landed", "landed_out") for e in out)
    spots = [tuple(e["spot"]) for e in out if e["how"] == "landed_out"]
    assert all(math.dist(a, b) >= s.inp.min_sep_m for i, a in enumerate(spots) for b in spots[i + 1:])
    assert all(e["duration_s"] <= 600.0 for e in out)
    assert all(e["duration_s"] <= 600.0 for e in ends)                            # T_MAX_BATTERY 10 min
    for c in copters.values():
        assert ML.MAV_CMD_NAV_RETURN_TO_LAUNCH not in c.commands
    on_spot = {e["drone"]: tuple(e["spot"]) for e in out if e["how"] == "landed_out"}
    for name, c in copters.items():
        if c.landed_at:
            home = on_spot.get(name, m.vehicle(name).spawn_enu[:2])
            assert math.dist(c.landed_at[-1], home) < 0.5
