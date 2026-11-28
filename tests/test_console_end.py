"""07 D251: the twin console flies past `mission.duration_s` until every drone still alive is down, as the `uavsim`
runner does (`all_home_after_line_end`), capped one T_MAX_BATTERY past the duration; it logs when the mission time is
over and when the run is, and the panel shows a landing phase instead of a clock run out."""

from __future__ import annotations

from cdawn.server import app as server
from tests.test_server_panel import _controller


def test_flies_past_the_duration_until_every_drone_is_down(tmp_path):
    c = _controller(tmp_path)
    s = c.sim
    vs = list(s.vehicles.values())
    s.t = s.duration - 10.0
    assert c._flying(s)                                          # before the duration: always
    s.t = s.duration
    for v in vs:
        v.on_ground = True
    assert not c._flying(s) and c.state_payload(0)["ended"]     # all down at the duration: over
    vs[0].on_ground = False
    assert c._flying(s) and c.state_payload(0)["up"] == 1        # one still up: keep flying
    vs[0].alive = False
    assert not c._flying(s)                                      # a dead drone is not waited for
    vs[0].alive = True
    s.t = s.duration + s.live.t_max_battery_s
    assert not c._flying(s)                                      # capped one sortie past the duration


def test_the_log_says_when_the_mission_time_and_the_run_are_over(tmp_path):
    c = _controller(tmp_path)
    s = c.sim
    vs = list(s.vehicles.values())
    for v in vs:
        v.on_ground = True
    vs[0].on_ground = False
    s.t = s.duration
    c._end_notes(s)
    vs[0].on_ground = True
    c._end_notes(s)
    c._end_notes(s)                                              # each line once
    texts = [x["text"] for x in c.log]
    assert texts.count("Mission time over: 1 drone still up, flying home to land") == 1
    assert texts.count("Run over: every drone is down") == 1


def test_panel_has_a_landing_phase_and_no_negative_clock():
    js = (server.WEB / "app.js").read_text(encoding="utf-8")
    html = (server.WEB / "index.html").read_text(encoding="utf-8")
    assert 'data-p="land"' in html and "'land'" in js and "landing · ${up} up" in js
