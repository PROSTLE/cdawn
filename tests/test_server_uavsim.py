"""Brief B06 step 2 (08 U13, U14), twin gate: the console's `uavsim` source on B05's fake fleet (the real runner and
`inject.py` on fake ArduCopters, `tests/test_uavsim_conveyor_hook.py`). The runner writes its `events.jsonl` and
listens on a panel port; the console tails the log and forwards panel commands. The console shows every drone the
runner logs, a Switch off from the panel arrives at the runner's `/command` and is applied, and the controls the runner
does not take say they are twin-only. Skipped where pymavlink is not installed."""

from __future__ import annotations

import json
import socket
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("pymavlink")

from fastapi.testclient import TestClient  # noqa: E402

from cdawn.backends.uavsim.inject import Injector  # noqa: E402
from cdawn.server import app as server  # noqa: E402
from cdawn.server import uavsim_source as U  # noqa: E402
from cdawn.twin.roles import role_of  # noqa: E402
from tests.test_uavsim_conveyor_hook import _runner  # noqa: E402


def _log(run_dir):
    return [json.loads(x) for x in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]


@pytest.fixture(scope="module")
def flight(tmp_path_factory):
    d = tmp_path_factory.mktemp("u13")
    p = d / "params.yaml"
    p.write_text("R_SAFE: 20\nR_COMM: 100\nT_MAX_BATTERY: 10\n", encoding="utf-8")
    r, m, _ = _runner(str(p), d)
    r.connect()
    r.injector = Injector(r, [], t0=r.t_start)
    port = r.injector.serve(0)
    while r.t < r.t_start + 300.0:                 # the fill: several drones airborne
        r.step()
    uc = U.UavsimController(d / "run", port, start_thread=False)
    yield SimpleNamespace(r=r, m=m, port=port, uc=uc, run=d / "run")
    r.injector.close()


def test_console_shows_every_drone_the_runner_logs(flight):
    uc = flight.uc
    uc.poll()
    init = uc.init_payload()
    assert init["backend"] == "uavsim" and init["scenario"] == "uavsim_forest_500"
    assert [f["name"] for f in init["fleet"]] == [v.name for v in flight.m.vehicles]
    last = [e for e in _log(flight.run) if e.get("ev") == "state"][-1]
    st = uc.state_payload(0)
    assert st["backend"] == "uavsim"
    shown = {d["name"]: d for d in st["drones"]}
    assert set(shown) == set(last["drones"])
    for n, d in last["drones"].items():
        assert shown[n]["pos"] == d["pos"] and shown[n]["state"] == d["state"] and shown[n]["batt"] == d["batt"]
    assert st["t"] == pytest.approx(last["t"] - flight.r.t_start)
    airborne = [n for n, d in last["drones"].items() if d["phase"] == "AIR"]
    assert len(airborne) >= 2 and st["min_sep_source"] == "our telemetry"
    # the fields B05 logged for the console (07 D166) arrive as logged
    topo = [e for e in _log(flight.run) if e.get("ev") == "topology"][-1]
    assert st["links_logged"] and st["gcs_up"] is True
    slow = uc.slow_payload()
    assert slow["net_logged"] and slow["store_forward"] == topo["queued"]
    assert slow["feasibility"]["mode"] == "conveyor" and slow["feasibility"]["line"].startswith("fleet 8 at R_COMM 100 m")
    assert any(d["slot"] for d in st["drones"]) and any(d["yaw"] is not None for d in st["drones"])


def test_switch_off_from_the_panel_arrives_at_the_runner(flight):
    r, uc = flight.r, flight.uc
    uc.poll()
    victim = next(n for n, p in r.pilots.items() if p.airborne and n not in r.switched_off)
    server.CTRL = uc
    try:
        with TestClient(server.app).websocket_connect("/ws") as ws:
            assert json.loads(ws.receive_text())["backend"] == "uavsim"
            ws.send_text(json.dumps({"cmd": "fail_uav", "name": victim}))
            ack = next(m for m in (json.loads(ws.receive_text()) for _ in range(20)) if m["type"] == "ack")
            assert ack.get("ok") and ack.get("queued")
    finally:
        server.CTRL = None
    t_cmd = r.t
    while r.t < t_cmd + 3.0:                       # the injector applies it at the runner's next tick
        r.step()
    uc.poll()
    dist = [e for e in _log(flight.run) if e.get("ev") == "disturbance"]
    assert len(dist) == 1 and dist[0]["drone"] == victim and dist[0]["mode"].startswith("switch_off")
    assert victim in r.switched_off
    st = uc.state_payload(0)
    assert {d["name"]: d["status"] for d in st["drones"]}[victim] == "switched_off"
    assert any("switched off" in x["text"] and victim in x["text"] for x in st["log"])   # 07 D219 wording


def test_controls_the_runner_does_not_take_are_twin_only(flight):
    for cmd in ("battery_fault", "add_uav", "wind", "reset", "judge_view"):
        res = flight.uc.command({"cmd": cmd, "name": "x"})
        assert "twin-only" in res["error"]


def test_a_runner_is_found_only_when_its_panel_port_answers(flight, tmp_path, monkeypatch):
    assert U.panel_answers(flight.port)
    with socket.socket() as s:                     # a port nobody listens on
        s.bind(("127.0.0.1", 0))
        free = s.getsockname()[1]
    assert not U.panel_answers(free)
    monkeypatch.setenv(U.RUN_ENV, str(flight.run))
    monkeypatch.setenv(U.PANEL_ENV, str(free))
    assert server.pick_backend() == ("twin", f"no uavsim runner answers on 127.0.0.1:{free}")
    monkeypatch.setenv(U.PANEL_ENV, str(flight.port))
    assert server.pick_backend()[0] == "uavsim"


@pytest.mark.parametrize("status", ["ok", "switched_off"])
@pytest.mark.parametrize("state,kind", [("PAD_READY", None), ("CHARGING", None), ("RETURNING", None),
                                        ("LANDING", None), ("MULE", None), ("EXCURSION", None), ("CONFIRM", None), ("WORKING", None),
                                        ("WORKING", "relay"), ("WORKING", "sweep"), ("WORKING", "hold")])
def test_roles_from_the_log_equal_the_twins(status, state, kind):
    ag = SimpleNamespace(state=state, task=None if kind is None else SimpleNamespace(kind=kind))
    assert U.role_from_log(status, state, kind) == role_of(ag, SimpleNamespace(status=status))


# ---------------------------------------------------------------- brief B06 step 4 (W7.3): compliance lights
GCS_XY = (-365.0, 0.0)                                # uavsim_forest_500's GCS (S2); the fence spans x -493..255


def _crafted_run(tmp_path, *, bad: bool, report: bool = False):
    """A runner log written by hand (no flight): three drones; `bad` breaks each of the five rules once."""
    run = tmp_path / ("bad" if bad else "good")
    run.mkdir()
    ev = [{"ev": "provenance", "backend": "uavsim", "scenario": "uavsim_forest_500", "seed": 1, "fleet": 3,
           "params": {"R_SAFE": 20.0, "R_COMM": 100.0, "T_MAX_BATTERY_s": 600.0}, "feasibility": None}]
    pads = {"a": [-356.0, -15.0, 0.0], "b": [-356.0, -9.0, 0.0], "c": [-356.0, -3.0, 0.0]}
    ev += [{"t": 1.0, "ev": "drone_ready", "drone": n, "pos": p, "pad": p} for n, p in pads.items()]
    sep = 10.0 if bad else 30.0                       # a-b distance while airborne
    far = 400.0 if bad else 100.0                     # c's x while airborne: outside the fence (x <= 255) when bad
    hop = 150.0 if bad else 60.0                      # GCS-a link length on the route
    t_end = 700.0 if bad else 300.0                   # a airborne from 10 s: 690 s > T_MAX 600 s when bad
    t = 10.0
    while t <= t_end:
        a = [GCS_XY[0] + hop, GCS_XY[1], 0.0]         # same height as the GCS antenna base: the hop is horizontal
        drones = {"a": {"pos": a, "phase": "AIR", "state": "WORKING", "batt": 0.8},
                  "b": {"pos": [a[0] + sep, a[1], 0.0], "phase": "AIR", "state": "WORKING", "batt": 0.8},
                  "c": {"pos": [far, 0.0, 20.0], "phase": "AIR", "state": "WORKING", "batt": 0.8}}
        ev.append({"t": 1.0 + t, "ev": "state", "drones": drones})
        ev.append({"t": 1.0 + t, "ev": "topology", "airborne": ["a", "b", "c"], "connected": ["a", "b", "c"],
                   "links": [["a", "GCS", 0.99, True], ["b", "a", 0.99, True]], "r_comm": 100.0, "ber": 0.0})
        t += 10.0
    if report:
        ev.append({"t": 1.0 + t_end, "ev": "gcs_report", "key": "k1", "marker_id": 1, "type_class": None, "xy": [0.0, 0.0],
                   "t_detect": 1.0 + t_end, "latency_s": 0.1, "drone": "a"})
    ev.append({"t": 1.0 + t_end, "ev": "gcs_image_complete", "key": "k1", "latency_s": 12.0 if bad else 2.5,
               "within_deadline": not bad})
    (run / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in ev), encoding="utf-8")
    return run


@pytest.mark.parametrize("bad", [False, True])
def test_each_compliance_light_turns_red_in_a_log_built_to_break_it(tmp_path, bad):
    uc = U.UavsimController(_crafted_run(tmp_path, bad=bad, report=True), 1, start_thread=False)   # reads the whole log
    uc.init_payload()                                  # the static world (with the fence) after the states: buffered
    lights = {x["key"]: x for x in uc.slow_payload()["compliance"]}
    assert set(lights) == {"hop", "sep", "sortie", "fence", "report"}
    for k, x in lights.items():
        assert x["ok"] is (not bad), (k, x)
        assert k == "hop" or "our telemetry" in x["detail"]
    sep = lights["sep"]["num"]["min_sep_m"]
    assert sep == pytest.approx(10.0 if bad else 30.0)
    assert lights["fence"]["num"]["exits"] == (1 if bad else 0)
    if bad:
        assert lights["hop"]["num"]["hop_m"] > 100.0
        assert lights["sortie"]["num"]["longest_s"] > 600.0 and lights["report"]["num"]["last_s"] == 12.0


def test_one_drones_change_of_state_does_not_empty_the_fleet(tmp_path):
    """The log uses `ev: state` for the fleet snapshot and for one drone's change of state (agent.py, no `drones`): the
    second kind emptied the 3D labels and the swarm list until the next snapshot, and could read as a finished run."""
    uc = U.UavsimController(_crafted_run(tmp_path, bad=False), 1, start_thread=False)
    before = uc.state_payload(0)
    assert before["drones"]
    uc.t_last = uc.sc.num("mission.duration_s") + 20.0
    air, n_air, t_down = dict(uc.air_since), uc.n_air, uc.t_down
    uc._take({"t": (uc.t0 or 0.0) + uc.t_last, "ev": "state", "drone": before["drones"][0]["name"], "from": "PAD_READY",
              "to": "TAKEOFF", "why": "clock_turn"}, 0.0, None)
    after = uc.state_payload(0)
    assert [d["name"] for d in after["drones"]] == [d["name"] for d in before["drones"]]
    assert (dict(uc.air_since), uc.n_air, uc.t_down) == (air, n_air, t_down)


def test_the_scorecard_counts_reports_from_our_own_log(tmp_path):
    """07 D268: the console read 0 of n reports inside the deadline in every `uavsim` run, because `metrics.py` needs the
    true sites and the log has none. Four reports: in time, in time, late, image never complete."""
    uc = U.UavsimController(_crafted_run(tmp_path, bad=False), 1, start_thread=False)
    img = {"k_a": 0.27, "k_b": 4.0, "k_c": 32.2, "k_d": None, "k_again": 0.5}
    for i, (k, lat) in enumerate(img.items()):
        if k != "k_again":                               # a later image of a site already reported is no new report
            uc._take({"t": 50.0 + i, "ev": "gcs_report", "key": k, "marker_id": i, "type_class": None, "xy": [0.0, 0.0],
                      "t_detect": 50.0 + i, "latency_s": 0.1, "drone": "a"}, 0.0, None)
        if lat is not None:
            uc._take({"t": 60.0 + i, "ev": "gcs_image_complete", "key": k, "latency_s": lat, "within_deadline": lat <= 10},
                     0.0, None)
    uc.init_payload()
    slow, st = uc.slow_payload(), uc.state_payload(0)
    m = slow["metrics"]
    assert (m["in_deadline"], len(st["found"])) == (2, 4)
    assert m["in_deadline"] == sum(1 for f in st["found"] if f["img_lat"] is not None and f["img_lat"] <= 10.0)
    assert m["detect_to_gcs_p50_s"] == 4.0 and "2 within the deadline" in slow["sitrep"]["text"]
    for k in ("priority_score", "sites_found", "false_reports", "completion_rate", "spawn_to_detect_mean_s"):
        assert m[k] is None, k                           # needs the true sites: shown as unknown, never as 0


def test_q3fs_scorecard_is_the_one_in_its_readme(tmp_path):
    """Flight q3f (`eval_results/uavsim_q3f_20261201/README.md`): 9 sites reported, 7 inside 10 s."""
    import gzip
    log = Path(__file__).resolve().parents[1] / "eval_results" / "uavsim_q3f_20261201" / "events.jsonl.gz"
    if not log.exists():
        pytest.skip("flight q3f's log is not in this checkout")
    (tmp_path / "events.jsonl").write_bytes(gzip.decompress(log.read_bytes()))
    uc = U.UavsimController(tmp_path, 1, start_thread=False)
    m = uc._own_counts(uc.metrics.summary())
    assert (m["in_deadline"], len(uc.found)) == (7, 9) and m["priority_score"] is None
    assert uc.state_payload(0)["drones"] and uc.ended()


# ---------------------------------------------------------------- 07 D269: numbers on the panel that contradicted each other
EVID = Path(__file__).resolve().parents[1] / "eval_results"


def _replayed(tmp_path, flight, until=None):
    """A flown `uavsim` log read by the console up to mission time `until` (None: all of it)."""
    import gzip
    log = EVID / flight / "events.jsonl.gz"
    if not log.exists():
        pytest.skip(f"{flight}'s log is not in this checkout")
    (tmp_path / "events.jsonl").write_text("", encoding="utf-8")
    uc = U.UavsimController(tmp_path, 1, start_thread=False)
    for ln in gzip.decompress(log.read_bytes()).decode("utf-8").splitlines():
        e = json.loads(ln) if ln.strip() else {}
        if until is not None and e.get("ev") == "state" and "drones" in e and uc.mission_t(e["t"]) > until:
            break
        uc._take(e, 0.0, None)
    return uc


@pytest.mark.parametrize("flight,want", [
    ("uavsim_q3f_20261201", [(900.1, 726.8), (1500.1, 0.0)]),              # the twin's dry run gave the same (07 D261)
    ("uavsim_panel_1km_20261126/flight2", [(900.4, 591.9)]),               # STATUS: 591.8 s from the flight's own tools
    ("uavsim_panel_1km_20261126/flight1", [(2729.1, "after_line_end")])])
def test_recovery_after_landing_is_the_lines_not_never(tmp_path, flight, want):
    """The runner's schedule record has no line end, so once the drones had landed every loss read "never recovered"."""
    uc = _replayed(tmp_path, flight)
    from cdawn.server.app import recovery_payload
    got = recovery_payload(uc.metrics)
    assert not any(x["never"] for x in got["losses"]) and got["line_end_s"] < uc.sc.num("mission.duration_s")
    for x, (t, r) in zip(got["losses"], want, strict=True):
        assert x["t"] == pytest.approx(t, abs=0.1)
        assert x["after_line_end"] if r == "after_line_end" else x["recovery_s"] == pytest.approx(r, abs=0.05)


@pytest.mark.parametrize("gcs_first", [False, True])
def test_the_line_end_is_on_mission_time_whichever_record_comes_first(tmp_path, gcs_first):
    uc = U.UavsimController(_crafted_run(tmp_path, bad=False), 1, start_thread=False)
    recs = [{"t": 30.0, "ev": "conveyor_schedule", "t_start": 30.0, "n_slots": 3, "period_s": 10.0},
            {"t": 0.0, "ev": "conveyor_schedule", "n_slots": 3, "period_s": 10.04, "line_end_s": 230.0}]
    for e in (recs[::-1] if gcs_first else recs):
        uc._take(e, 0.0, None)
    assert uc.metrics.conv["line_end_s"] == pytest.approx(200.0)


def test_the_panel_agrees_with_itself_at_the_moment_after_a_loss(tmp_path):
    """q3f at mission 1545 s, 45 s after the link drone was switched off."""
    uc = _replayed(tmp_path, "uavsim_q3f_20261201", until=1545.0)
    uc._ensure_static()
    st, slow = uc.state_payload(0), uc.slow_payload()
    lights = {x["key"]: x for x in slow["compliance"]}
    assert st["min_sep"] == pytest.approx(lights["sep"]["num"]["min_sep_m"], abs=0.01)      # scorecard = light, run so far
    assert st["up"] == sum(1 for d in st["drones"] if d["phase"] == "AIR")
    assert f"Airborne {st['up']};" in slow["sitrep"]["text"]                                # sitrep = swarm list
    # a later sighting's image arrived after 17.06 s at 1525 s: no site's report (S71: one per site), so no red light
    assert slow["metrics"]["in_deadline"] == len(st["found"]) == 4
    late = [x["text"] for x in uc.log if "OUTSIDE" in x["text"]]
    assert len(late) == 2 and all(x.startswith("Later sighting of a reported site: ") for x in late)
    rep = lights["report"]
    assert rep["ok"] and rep["num"] == {"last_s": 0.589, "in_deadline": 4, "reports": 4}


def test_a_late_report_still_turns_the_light_red(tmp_path):
    uc = _replayed(tmp_path, "uavsim_q3f_20261201", until=1620.0)          # markers 6 and 9 arrived after 32 and 36 s
    uc._ensure_static()
    rep = {x["key"]: x for x in uc.slow_payload()["compliance"]}["report"]
    assert rep["ok"] is False and rep["num"]["last_s"] > 10.0


def test_the_static_world_designs_no_line_and_keeps_the_geofence(tmp_path, monkeypatch):
    """Designing the line again only to draw the world took minutes without the design cache (our console image)."""
    from cdawn.autonomy import formation, geofence
    uc = _replayed(tmp_path, "uavsim_q3f_20261201", until=100.0)

    def never(*a, **k):
        raise AssertionError("the console designed a line")
    for fn in ("_choice_key", "_fit_pivot_memo", "_fit_partial_search"):
        monkeypatch.setattr(formation, fn, never)
    init = uc.init_payload()
    assert init["policy_mode"] == "conveyor" and init["feasibility"]["mode"] == "conveyor"
    from cdawn.config import parse_manifest
    from cdawn.twin.sim import make_manifest
    from cdawn.twin.world import build_world
    man = parse_manifest(make_manifest(uc.sc, build_world(uc.sc, 0), 24), "<test>")
    assert init["fence_boxes"] == [list(b) for b in geofence.from_scenario(uc.sc, man).boxes]
    assert init["console"]["r_safe_live_max_m"] == 24.0                    # 20 + 5 m spacing: one metre below 25


def test_a_replay_says_so_and_takes_no_commands(tmp_path):
    run = _crafted_run(tmp_path, bad=False)
    assert U.UavsimController(run, 1, start_thread=False).state_payload(0)["replay"] is None     # a live run
    (run / "replay.json").write_text('{"speed": 30.0}', encoding="utf-8")
    uc = U.UavsimController(run, 1, start_thread=False)
    assert uc.state_payload(0)["replay"] == {"speed": 30.0}
    assert "replay" in uc.command({"cmd": "fail_uav", "name": "a"})["error"]
