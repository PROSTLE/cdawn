"""07 D253: when a run is over (every drone down, 07 D251) the console shows an end-of-run report card once, built from
the numbers the panel already has. The server says the run is over (`ended`), when the last drone landed (`t_down`) and
sends every disturbance of the run; in uavsim mode from the runner's `mission_end`, or every drone on the ground after
the mission time when the log is cut short."""

from __future__ import annotations

import json

from cdawn.server import app as server
from cdawn.server import uavsim_source as U
from tests.test_server_panel import _controller


def test_twin_sends_ended_last_landing_and_every_disturbance(tmp_path):
    c = _controller(tmp_path)
    s = c.sim
    vs = list(s.vehicles.values())
    st = c.state_payload(0)
    assert st["ended"] is False and st["t_down"] is None and "run_disturbances" not in st
    vs[0].on_ground = False
    c._track_down(s)                                            # one up: no landing time yet
    assert c.t_down is None
    vs[0].on_ground = True
    s.t = 123.4
    c._track_down(s)
    assert c.t_down == 123.4                                    # the first step with none up after one was
    s.t = 130.0
    c._track_down(s)
    assert c.t_down == 123.4                                    # kept, not moved on
    c.disturbances = [{"t": float(k), "kind": "param", "name": "ber", "value": 0.0} for k in range(12)]
    s.t = s.duration
    st = c.state_payload(0)
    assert st["ended"] and st["up"] == 0 and st["t_down"] == 123.4
    assert len(st["disturbances"]) == 8 and len(st["run_disturbances"]) == 12


def _log(tmp_path, end: bool, t_last: float):
    """A runner log written by hand: drone `a` takes off, flies, lands; optionally the runner's `mission_end`."""
    run = tmp_path / "run"
    run.mkdir(parents=True)
    ev = [{"ev": "provenance", "backend": "uavsim", "scenario": "uavsim_forest_500", "seed": 1, "fleet": 1,
           "params": {"R_SAFE": 20.0, "R_COMM": 100.0, "T_MAX_BATTERY_s": 1200.0}, "feasibility": None},
          {"t": 0.0, "ev": "drone_ready", "drone": "a", "pos": [-356.0, -15.0, 0.0], "pad": [-356.0, -15.0, 0.0]},
          {"t": 5.0, "ev": "disturbance", "kind": "gcs_outage"},
          {"t": 10.0, "ev": "state", "drones": {"a": {"pos": [-356.0, -15.0, 30.0], "phase": "AIR", "state": "WORKING"}}},
          {"t": t_last - 1, "ev": "state", "drones": {"a": {"pos": [-356.0, -15.0, 30.0], "phase": "AIR", "state": "LANDING"}}},
          {"t": t_last, "ev": "state", "drones": {"a": {"pos": [-356.0, -15.0, 0.0], "phase": "GROUND", "state": "CHARGING"}}}]
    if end:
        ev.append({"t": t_last + 1, "ev": "mission_end", "why": "all_home_after_line_end"})
    (run / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in ev), encoding="utf-8")
    return run


def test_uavsim_mode_ends_on_the_runners_mission_end(tmp_path):
    uc = U.UavsimController(_log(tmp_path, end=True, t_last=500.0), 1, start_thread=False)
    st = uc.state_payload(0)
    assert st["ended"] and st["up"] == 0 and st["t_down"] == 500.0 and st["end_why"] == "all_home_after_line_end"
    assert [d["kind"] for d in st["run_disturbances"]] == ["gcs_outage"]
    assert [x["text"] for x in uc.log].count("Run over: every drone is down") == 1


def test_uavsim_mode_without_mission_end_ends_only_when_all_down_past_the_mission_time(tmp_path):
    early = U.UavsimController(_log(tmp_path / "early", end=False, t_last=500.0), 1, start_thread=False)
    assert not early.state_payload(0)["ended"]                 # all down at 500 s: a battery swap, not the end
    late = U.UavsimController(_log(tmp_path / "late", end=False, t_last=2500.0), 1, start_thread=False)
    assert late.sc.num("mission.duration_s") < 2500.0
    assert late.state_payload(0)["ended"]


def test_panel_has_the_report_card_and_shows_it_once_per_run():
    js = (server.WEB / "app.js").read_text(encoding="utf-8")
    html = (server.WEB / "index.html").read_text(encoding="utf-8")
    css = (server.WEB / "style.css").read_text(encoding="utf-8")
    for el in ('id="report"', 'id="btn-report"', 'id="report-dl"', 'id="report-close"', 'id="report-new"',
               'id="report-log" href="/download/mission_log.zip"', 'id="mlog-dl" href="/download/mission_log.zip"'):
        assert el in html, el
    assert ".report-card" in css
    # once per run: keyed by the run's version, checked on every state
    assert "report.shown !== S.init.version" in js and "checkReport(st)" in js
    # the card reads the scorecard's own numbers and headings, never recomputes them
    assert "S.slow?.metrics" in js and "#kpis .sc h3" in js and "reportText(" in js
    # 07 D254, D255, the user's calls: a modal over the whole window, no red on the card, no "open ground" in it
    assert ".report { position: fixed;" in css
    card_css = css[css.index("end-of-run report (07 D253"):]
    assert "var(--bad)" not in card_css and "#ff8a84" not in card_css
    card_js = js[js.index("end-of-run report (07 D253)"):js.index("function openRunReport")]
    assert "open ground" not in card_js and "'bad'" not in card_js


def test_twin_console_writes_and_serves_the_organisers_mission_log(tmp_path):
    import io
    import zipfile
    from fastapi.testclient import TestClient
    c = _controller(tmp_path)
    s = c.sim
    assert s.mlog is not None                                   # the organisers' format (03 S71), written live
    for v in s.vehicles.values():
        v.on_ground = True
    s.t = s.duration
    c.end_note = 1
    c._end_notes(s)                                             # run over: the mission log ends now, not at finish()
    recs = [json.loads(x) for x in (s.run_dir / "mission_log" / "mission.jsonl").read_text().splitlines()]
    assert recs[0]["kind"] == "mission" and recs[0]["event"] == "start"
    assert recs[-1]["kind"] == "mission" and recs[-1]["event"] == "end" and recs[-1]["note"] == "all_home_after_line_end"
    old = server.CTRL
    server.CTRL = c
    try:
        r = TestClient(server.app).get("/download/mission_log.zip")
    finally:
        server.CTRL = old
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip"
    names = zipfile.ZipFile(io.BytesIO(r.content)).namelist()
    assert "mission_log/mission.jsonl" in names and "mission_log/README.md" in names


def test_mission_log_button_follows_the_run():
    """07 D256: greyed out on a draft (no log yet), the log so far during a run, the full log once it is over."""
    js = (server.WEB / "app.js").read_text(encoding="utf-8")
    css = (server.WEB / "style.css").read_text(encoding="utf-8")
    fn = js[js.index("function syncLogButtons(st)"):]
    fn = fn[:fn.index("\n}\n") + 3]
    assert "st.draft ? 'none' : st.ended ? 'done' : 'live'" in fn
    assert "removeAttribute('href')" in fn and "'mlog-dl', 'report-log'" in fn and "so far" in fn
    assert "syncLogButtons(st);" in js and "a.btn.off" in css
