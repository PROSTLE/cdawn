"""07 D219: the right-hand tabs. The log names the line's reactions and the operator's actions in words, the
Network tab's hand-overs come from them, the sitrep counts the line's held slots, the run log downloads, and the
Log tab is first. The same functions serve the twin and the uavsim console."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from cdawn.server import app as server
from cdawn.server import sitrep
from cdawn.server.app import describe, hand_overs, slots_held


@pytest.mark.parametrize("event, words, cat", [
    ({"ev": "turn_handover", "tag": "spare", "step": 23, "from": "uav_3", "to": "uav_19"},
     "uav_19 takes over uav_3's turn on the line (step 23)", "tasking"),
    ({"ev": "bridge_ordered", "drone": "uav_19", "lost": "uav_3", "slot": 103.4},
     "GCS sends uav_19 to bridge the gap left by uav_3 (link slot at 103 m)", "tasking"),
    ({"ev": "bridge_launch", "drone": "uav_19", "entry": 17}, "uav_19 takes off to bridge the gap", "tasking"),
    ({"ev": "conveyor_skip", "step": 24, "owner": "uav_7"},
     "uav_7 is gone: the line holds one slot nearer the GCS for step 24", "tasking"),
    ({"ev": "sweep_turn", "xy": [36.0, 8.3], "turn": True, "over_s": 90.0, "over_turned_s": 41.5},
     "Line turns toward the emergency at (36, 8): a camera over it in 41.5 s", "tasking"),
    ({"ev": "sweep_turn", "xy": [36.0, 8.3], "turn": False, "over_s": 0.0, "over_turned_s": None},
     "Line keeps its sweep for the emergency at (36, 8): a camera is already over it", "tasking"),
    ({"ev": "conveyor_change_announced", "r_comm_m": 40.0, "r_safe_m": 20.0},
     "Line re-planned for R_COMM 40 m, R_SAFE 20 m", "tasking"),
    ({"ev": "conveyor_tmax_gcs", "t_max_s": 900.0}, "Line re-planned for T_MAX_BATTERY 15 min", "energy"),
    ({"ev": "disturbance", "kind": "uav_failure", "drone": "uav_3", "mode": "switch_off", "slot": 3.0,
      "slot_kind": "link"}, "Operator switched off uav_3 (link slot at 3 m)", "disturbance"),
    ({"ev": "disturbance", "kind": "radio_out", "drone": "uav_4"}, "Operator turned uav_4's radio off", "disturbance"),
    ({"ev": "disturbance", "kind": "emergency", "x": 36.0, "y": 8.3},
     "Operator marked a new emergency at (36, 8)", "disturbance"),
    ({"ev": "disturbance", "kind": "param", "name": "loss", "value": 0.2}, "Operator set packet loss to 20 %",
     "disturbance"),
    ({"ev": "disturbance", "kind": "param", "name": "r_comm", "value": 40.0}, "Operator set R_COMM to 40 m",
     "disturbance"),
])
def test_log_words(event, words, cat):
    assert describe({"t": 1.0, **event}) == (words, cat)


def test_no_raw_dicts_in_operator_lines():
    text, _ = describe({"t": 1.0, "ev": "disturbance", "kind": "wind", "vx": 6.0, "vy": 3.0})
    assert "{" not in text and text == "Operator: wind (vx 6.0, vy 3.0)"


def test_hand_overs_skip_state_changes():
    log = [{"cat": "tasking", "text": "uav_6: LANDING → CHARGING (touchdown)"},
           {"cat": "tasking", "text": "uav_19 takes over uav_3's turn on the line (step 23)"},
           {"cat": "safety", "text": "GCS declared uav_3 lost"}]
    assert [x["text"] for x in hand_overs(log)] == ["uav_19 takes over uav_3's turn on the line (step 23)"]


def test_slots_held_counts_on_station_only():
    drones = [{"status": "ok", "state": "CONVEYOR", "slot": {"phase": "station", "slot": 3.0, "slot_kind": "link"}},
              {"status": "ok", "state": "CONVEYOR", "slot": {"phase": "station", "slot": 80.0, "slot_kind": "search"}},
              {"status": "ok", "state": "CONVEYOR", "slot": {"phase": "outbound"}},
              {"status": "ok", "state": "PAD_READY", "slot": None},
              {"status": "failed", "state": "CONVEYOR", "slot": {"phase": "station", "slot": 9.0, "slot_kind": "link"}}]
    assert slots_held(drones) == {"airborne": 3, "link": 1, "search": 1}


def test_sitrep_counts_line_slots_on_the_conveyor():
    feas = {"mode": "conveyor", "line": "fleet 20 at R_COMM 50 m", "link_slots": 7, "search_slots": 8}
    live = {"r_comm_m": 50.0, "r_comm_ceiling_m": 100.0, "ber": 0.0}
    rep = sitrep.render(100.0, {"relays_flying": 0, "relays_needed": 0}, {}, live, feas, [], [], 10,
                        {"airborne": 11, "link": 3, "search": 6})
    assert "Airborne 11; link slots held 3/7; search slots held 6/8." in rep["text"]
    assert "tethered" not in rep["text"]


def test_run_log_downloads(tmp_path):
    from fastapi.testclient import TestClient
    run = tmp_path / "cdawn_run"
    run.mkdir()
    (run / "events.jsonl").write_text(json.dumps({"t": 0.0, "ev": "provenance"}) + "\n", encoding="utf-8")
    (run / "judge.jsonl").write_text("{}\n", encoding="utf-8")
    old = server.CTRL
    try:
        server.CTRL = SimpleNamespace(backend="uavsim", run_dir=run)
        r = TestClient(server.app).get("/download/events.jsonl")
        assert r.status_code == 200 and r.json() == {"t": 0.0, "ev": "provenance"}
        assert 'filename="cdawn_run_events.jsonl"' in r.headers["content-disposition"]
        server.CTRL = SimpleNamespace(backend="twin", sim=SimpleNamespace(run_dir=None))
        assert TestClient(server.app).get("/download/events.jsonl").status_code == 404
    finally:
        server.CTRL = old


def test_log_tab_first_with_downloads():
    html = (server.WEB / "index.html").read_text(encoding="utf-8")
    tabs = html[html.index('id="tabs"'):html.index('data-pane="network"')]
    assert tabs.index('data-tab="log" class="on"') < tabs.index('data-tab="reports"') < tabs.index('data-tab="network"')
    # 07 D255: the Log tab offers the organisers' mission log only; /download/events.jsonl stays served for our tools
    assert 'id="mlog-dl" href="/download/mission_log.zip"' in html and "Download mission log (.zip)" in html
    assert 'href="/download/events.jsonl"' not in html
    assert "Download sitrep (.txt)" in html
