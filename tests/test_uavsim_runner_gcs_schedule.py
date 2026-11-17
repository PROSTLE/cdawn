"""Brief B09 flight 3 (B02 review, finding 5): the `uavsim` runner gives the GCS the drones' shifted schedule.

The runner moves the twin's schedule to its clock origin `t_start` (`Schedule.shifted`). The GCS builds its
own at mission time 0 when it starts; unless the runner hands it the shifted one, it judges a silent drone
lost from the wrong place on the line, and its rosters carry a tag no drone keeps rosters for, so no
hand-over of a launch turn ever reaches a drone. Uses the fake fleet of `test_uavsim_conveyor_hook.py`.
Skipped where pymavlink is not installed."""

from __future__ import annotations

import pytest

pytest.importorskip("pymavlink")

from tests.test_uavsim_conveyor_hook import _runner, b08_params  # noqa: E402,F401


def test_gcs_flies_the_drones_schedule(b08_params, tmp_path):
    r, _, _ = _runner(b08_params, tmp_path)
    r.connect()
    s = r.conveyor
    assert r.t_start > 0.0                          # the clock origin really moves
    g = r.gcs.turns.s
    assert g.tag == s.tag and g.clock.t0 == pytest.approx(s.clock.t0)
    assert g.line_end_t == pytest.approx(s.line_end_t) and g.last_entry == s.last_entry
    for j in range(1, 10):
        assert g.takeoff_at(j) == pytest.approx(s.takeoff_at(j))
        assert g.descent_start(j) == pytest.approx(s.descent_start(j))
    ev = [e for e in r.gcs.events if e.get("ev") == "conveyor_schedule"]
    assert len(ev) == 1                             # the one built at start is replaced, not kept beside it
    assert ev[0]["first_step_s"] == pytest.approx(s.clock.t0, abs=1e-3)
    assert ev[0]["line_end_s"] == pytest.approx(s.line_end_t, abs=1e-3)


def test_drones_hold_the_gcs_roster(b08_params, tmp_path):
    r, _, _ = _runner(b08_params, tmp_path)
    r.connect()
    s, t0 = r.conveyor, r.t_start
    while r.t < t0 + 400.0:
        r.step(allow_launch=True)
    held = {n: ag.roster_h() for n, ag in r.agents.items()}
    assert all(h is not None for h in held.values()), held     # every drone heard a roster for its schedule
    assert all(ag.rosters.keys() == {s.tag} for ag in r.agents.values())
    entries = [e["entry"] for e in r.rec.events if e.get("ev") == "conveyor_entry"]
    assert entries == list(range(1, len(entries) + 1)) and len(entries) >= 5   # no turn lost to an old roster
