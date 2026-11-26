"""07 D215: the live R_SAFE slider stops below the spacing the running line was built with, in both simulators, and the
T_MAX_BATTERY slider starts at 10 min. Twin evidence: a live rise to 30 or 40 m left pairs at 25.0 m (below the new
R_SAFE); 22-25 m held 25.0 m at R_COMM 50 and 100 over 3 seeds; a live T_MAX drop to 5 min put 11 sorties over it."""

from __future__ import annotations

import pytest

from cdawn.server import app as server
from tests.test_server_panel import _controller


def test_top_is_the_largest_whole_metre_strictly_below_the_spacing():
    assert server.r_safe_live_top(25.0, 40.0) == 24.0
    assert server.r_safe_live_top(25.5, 40.0) == 25.0
    assert server.r_safe_live_top(29.0, 40.0) == 28.0
    assert server.r_safe_live_top(60.0, 40.0) == 40.0          # never above the New run bound


def test_refusal_names_the_limit_and_leaves_other_parameters_alone():
    assert server.r_safe_refusal({"name": "r_safe", "value": 24.0}, 24.0) is None
    err = server.r_safe_refusal({"name": "r_safe", "value": 30.0}, 24.0)
    assert err and "24 m" in err and "New run" in err
    assert server.r_safe_refusal({"name": "r_comm", "value": 100.0}, 24.0) is None


def test_twin_panel_refuses_a_live_r_safe_above_the_line_and_takes_one_at_it(tmp_path):
    c = _controller(tmp_path)
    top = c.init_payload()["console"]["r_safe_live_max_m"]
    assert top == server.r_safe_live_top(c.sim.air.sep, c.sim.sc.get("console.r_safe_slider_m")[1])
    assert top < c.sim.air.sep
    before = c.sim.live.r_safe_m
    res = c.command({"cmd": "set_param", "name": "r_safe", "value": top + 1})
    assert "error" in res and c.sim.live.r_safe_m == before        # nothing changed, nothing logged
    assert c.command({"cmd": "set_param", "name": "r_safe", "value": top}) == {"value": top}
    assert c.command({"cmd": "set_param", "name": "r_safe", "value": 5.0}) == {"value": 5.0}


def test_uavsim_panel_refuses_before_forwarding(tmp_path):
    """The check runs on the console before the runner's port is asked, so it needs no running runner."""
    from cdawn.server import uavsim_source as U
    uc = U.UavsimController.__new__(U.UavsimController)
    uc._static = (0, {"console": {"r_safe_live_max_m": 24.0}})
    uc._ensure_static = lambda: None
    res = uc.command({"cmd": "set_param", "name": "r_safe", "value": 30.0})
    assert "error" in res and "24 m" in res["error"]


def test_slider_reads_the_live_top_and_shows_why(tmp_path):
    js = (server.WEB / "app.js").read_text(encoding="utf-8")
    html = (server.WEB / "index.html").read_text(encoding="utf-8")
    assert "r_safe_live_max_m" in js and 'id="rsafe-note"' in html
    assert "range('s-rsafe', c.r_safe_slider_m)" not in js          # the live slider no longer takes the New run range


def test_t_max_slider_floor_is_10_min(tmp_path):
    c = _controller(tmp_path)
    lo, hi = c.init_payload()["console"]["t_max_slider_min"]
    assert (lo, hi) == (10.0, 20.0)


def test_second_live_rise_is_refused_and_the_cap_does_not_grow(tmp_path):
    """W9.2 F3 (07 D239): the cap came from `air.sep`, which the GCS sets to the live R_SAFE + buffer on its next plan
    tick, so after a live rise to 24 m it read 28 m while the line in force still held pairs only at 25 m. A second
    rise to 26 m was accepted. The cap now comes from the line in force (`line_spacing`)."""
    c = _controller(tmp_path)
    assert c.sim.gcs.turns is not None                               # the console's 500 m run flies the conveyor
    top0 = c.init_payload()["console"]["r_safe_live_max_m"]
    built = server.line_spacing(c.sim)
    assert built == c.sim.air.sep and top0 == server.r_safe_live_top(built, c.sim.sc.get("console.r_safe_slider_m")[1])
    assert c.command({"cmd": "set_param", "name": "r_safe", "value": top0}) == {"value": top0}
    t_end = c.sim.t + 30.0
    while c.sim.t < t_end:                                          # plan ticks: the GCS takes the live value
        c.sim.step()
    assert c.sim.air.sep == top0 + c.sim.gcs.buffer > built          # the old source of the cap moved ...
    assert server.line_spacing(c.sim) == built                       # ... the line in force did not
    assert c.init_payload()["console"]["r_safe_live_max_m"] == top0
    res = c.command({"cmd": "set_param", "name": "r_safe", "value": top0 + 2})
    assert "error" in res and f"{top0:.0f} m" in res["error"] and c.sim.live.r_safe_m == top0
