"""The organisers' mission log (03 S71, `uavsim/docs/LOGGING.md` @ meity `1c84ba1`; 07 D241), written by the `uavsim`
runner on every run and by the twin on request.

Checked on the fake fleet of `test_uavsim_conveyor_hook.py` with a fake camera that shows each drone one marker, and on
a short twin flight: mission start first and end last, `sim_time` never decreasing, every report with its marker id,
an image file on disk and the relays in order, every comms record with from / to / type / summary, strict JSON, and a
comms volume of a few records per drone per second. The twin flies the same with the log on and off (logging only)."""

from __future__ import annotations

import math
import zlib
from pathlib import Path

import numpy as np
import pytest

from cdawn.eval import mission_log as M

def read_log(run_dir: Path) -> list[dict]:
    return M.read(run_dir)


def check_schema(run_dir: Path, names: set[str], gcs: str = "GCS") -> dict:
    """The S71 schema on one run's log (`mission_log.validate`, also `tools/mission_log_check.py`), with no problem."""
    summary, problems = M.validate(run_dir, names, gcs)
    assert problems == [], problems
    recs = read_log(run_dir)
    comms = [r for r in recs if r["kind"] == "comms"]
    return {"recs": recs, "reports": [r for r in recs if r["kind"] == "report"], "comms": comms,
            "per_drone_s": summary["comms_per_drone_s"], "types": set(summary["comms_types"])}


def test_validate_catches_a_broken_log(tmp_path):
    log = M.MissionLog(tmp_path, backend="test", gcs_id="GCS", clock="test")
    log.mission(5.0, "start", "x", fleet=["d0"])
    log.comms(6.0, "d0", "GCS", "telemetry", "")                       # no summary
    log._write({"kind": "report", "sim_time": 7.0, "marker_id": 3, "image": "images/none.png", "vehicle": "d9",
                "vehicles": [], "route": ["d9", "GCS"], "position": {"enu": [0, 0]}})
    log.close()                                                        # and no end record
    _, problems = M.validate(tmp_path)
    text = " | ".join(problems)
    for want in ("last record", "summary", "not a PNG", "not a manifest name", "position"):
        assert want in text, (want, problems)


# ------------------------------------------------------------------ pieces

def test_png_writer_round_trip(tmp_path):
    a = (np.arange(6 * 5 * 3) % 251).astype(np.uint8).reshape(6, 5, 3)
    M.write_png(tmp_path / "a.png", a)
    b = (tmp_path / "a.png").read_bytes()
    assert b[:8] == b"\x89PNG\r\n\x1a\n"
    i = b.index(b"IDAT")
    n = int.from_bytes(b[i - 4:i], "big")
    raw = zlib.decompress(b[i + 4:i + 4 + n])
    rows = [raw[r * (1 + 15) + 1:(r + 1) * (1 + 15)] for r in range(6)]
    assert np.array_equal(np.frombuffer(b"".join(rows), np.uint8).reshape(6, 5, 3), a)


def test_outline_and_strict_json(tmp_path):
    g = np.zeros((40, 40), np.uint8)
    o = M.outlined(g, [(10, 10), (30, 10), (30, 30), (10, 30)])
    assert o.shape == (40, 40, 3) and o[10, 20].tolist() == [255, 40, 40] and o[20, 20].tolist() == [0, 0, 0]
    log = M.MissionLog(tmp_path, backend="test", gcs_id="GCS", clock="test")
    log.mission(0.0, "start", "x")
    log.command(1.0, "d0", "COMMAND_LONG", {"params": [math.nan, 1.0, math.inf]})
    log.end(2.0, "error: boom")
    log.close()
    recs = read_log(tmp_path)
    assert recs[1]["fields"]["params"] == [None, 1.0, None]
    assert recs[-1]["event"] == "abort" and recs[-1]["note"] == "error: boom"


def test_sim_time_takes_the_camera_offset_and_never_runs_back(tmp_path):
    log = M.MissionLog(tmp_path, backend="uavsim", gcs_id="GCS", clock="ardupilot_time_boot_ms")
    log.comms(10.0, "d0", "GCS", "telemetry", "a")
    for off in (0.12, 0.10, 0.14):
        log.clock_sample(off)
    assert log.sim_time(20.0) == pytest.approx(20.12) and log.clock == "camera_header_stamp"
    log.comms(20.0, "d0", "GCS", "telemetry", "b")
    for _ in range(300):
        log.clock_sample(-0.5)                      # a later estimate below the last written time is held at it
    log.comms(20.1, "d0", "GCS", "telemetry", "c")
    log.close()
    t = [r["sim_time"] for r in read_log(tmp_path)]
    assert t[0] == 10.0 and t[1] == pytest.approx(20.12) and t[2] >= t[1]


# ------------------------------------------------------------------ fake fleet (uavsim runner)

from cdawn.backends.uavsim.camera import Frame  # noqa: E402
from cdawn.backends.uavsim.detect import MarkerDetection  # noqa: E402


class SeeOneMarker:
    """A fake camera and decoder: every airborne drone sends a small colour frame each tick, and once it is more than
    `far_m` from its pad the decoder finds one marker (id = sysid - 1) in the middle of every frame. The test's
    stand-in for the organisers' camera topic; the runner never learns where the marker is."""

    W, H = 64, 48
    far_m = 150.0                     # beyond one radio hop of the GCS at R_COMM 100: reports need the line

    def __init__(self, world, copters, manifest):
        self.w, self.copters = world, copters
        self.ids = {v.name: v.sysid - 1 for v in manifest.vehicles}
        self.pads = {v.name: tuple(v.spawn_enu[:2]) for v in manifest.vehicles}
        self.seen: dict[str, int] = {n: 0 for n in copters}
        self.seq: dict[str, int] = {n: 0 for n in copters}
        self.errors: list = []
        self._last = None

    # feed
    def start(self):
        pass

    def stop(self):
        pass

    def stats(self):
        return {}

    def take(self, name):
        c = self.copters[name]
        if not c.armed or c.pos[2] < 10.0:
            return []
        rgb = np.zeros((self.H, self.W, 3), np.uint8)
        rgb[..., 1] = 90
        gray = rgb.mean(axis=2).astype(np.uint8)
        f = Frame(name, round(self.w.t - 0.1, 6), gray, self.W, self.H, self.seq[name], rgb)
        self.seq[name] += 1
        far = math.dist(c.pos[:2], self.pads[name]) > self.far_m
        self.seen[name] += int(far)
        self._last = name if far else None
        return [f]

    # decoder
    def decode(self, gray):
        n = self._last
        if n is None:
            return []
        cx, cy, s = self.W / 2, self.H / 2, 8.0
        pts = np.array([[cx - s, cy - s], [cx + s, cy - s], [cx + s, cy + s], [cx - s, cy + s]])
        return [MarkerDetection(self.ids[n], (cx, cy), pts, 2 * s)]


@pytest.fixture(scope="module")
def fake_run(tmp_path_factory):
    pytest.importorskip("pymavlink")
    from cdawn.backends.uavsim import runner as R
    from cdawn.backends.uavsim.link import MavLink
    from tests.test_uavsim_conveyor_hook import manifest8
    from tests.test_uavsim_runner import FakeCopter, World

    d = tmp_path_factory.mktemp("mlog_fake")
    p = d / "params.yaml"
    p.write_text("R_SAFE: 20\nR_COMM: 100\nT_MAX_BATTERY: 10\n", encoding="utf-8")
    w, m = World(), manifest8()
    copters = {v.name: FakeCopter(w, v.sysid, v.spawn_enu) for v in m.vehicles}
    links = {v.name: MavLink(v, source_system=250, conn=copters[v.name]) for v in m.vehicles}
    cam = SeeOneMarker(w, copters, m)
    r = R.Runner(scenario="uavsim_forest_500", out=d / "run", manifest=m, params_path=str(p), links=links,
                 feed=cam, decoder=cam, overrides={"policy": {"mode": "conveyor"}})
    r.connect()
    t0 = r.t
    while r.t < t0 + 420.0:
        r.step()
    r.finish("duration")
    return r, m, d / "run"


def test_fake_fleet_writes_the_organisers_schema(fake_run):
    r, m, run = fake_run
    names = {v.name for v in m.vehicles}
    c = check_schema(run, names)
    assert c["recs"][-1]["event"] == "end" and c["recs"][-1]["note"] == "duration"
    start = next(x for x in c["recs"] if x["kind"] == "mission")
    assert start["sim_time"] == pytest.approx(r.t_start, abs=1e-3)       # written before any camera frame
    # every site the GCS holds is one report, with the frame the reporting drone decoded it in
    assert len(c["reports"]) == len(r.gcs.found) >= 3
    assert {x["marker_id"] for x in c["reports"]} == {f["marker_id"] for f in r.gcs.found}
    assert any(x["vehicles"] for x in c["reports"]), "no report was relayed: the line should carry them"
    for x in c["reports"]:
        img = run / M.DIRNAME / x["image_marked"]
        assert img.is_file() and len(x["marker_px"]) == 4
    assert {"telemetry", "plan", "report", "image", "beacon"} <= c["types"]
    assert 0.5 <= c["per_drone_s"] <= 10.0, c["per_drone_s"]
    cmds = [x for x in c["recs"] if x["kind"] == "command"]
    names_sent = {x["fields"].get("command") for x in cmds if x["msg"] == "COMMAND_LONG"}
    assert {"MAV_CMD_NAV_TAKEOFF", "MAV_CMD_COMPONENT_ARM_DISARM"} <= names_sent
    assert any(x["msg"] == "SET_POSITION_TARGET_LOCAL_NED" for x in cmds)
    # the runner's own log and the mission log agree on the claims
    ev = [e for e in r.rec.events if e.get("ev") == "gcs_report"]
    assert sorted(e["marker_id"] for e in ev) == sorted(x["marker_id"] for x in c["reports"])


def test_fake_fleet_sim_time_is_the_camera_clock(fake_run):
    r, _, run = fake_run
    # the fake camera stamps frames 0.1 s before the newest autopilot time: the offset follows
    assert r.mlog.clock == "camera_header_stamp" and -0.3 <= r.mlog.offset <= 0.0


# ------------------------------------------------------------------ twin

def _twin(tmp_path, on: bool):
    from cdawn.twin.sim import Simulation
    sim = Simulation("uavsim_forest_500", seed=3, fleet=20, log_dir=tmp_path / ("on" if on else "off"),
                     overrides={"policy": {"mode": "conveyor"}}, mission_log=on)
    sim.run(until=485.0)
    sim.finish()
    return sim


def _behaviour(sim) -> list:
    return [e for e in sim.rec.events if e.get("ev") != "provenance"]


def test_twin_writes_the_schema_and_flies_the_same(tmp_path):
    on, off = _twin(tmp_path, True), _twin(tmp_path, False)
    assert _behaviour(on) == _behaviour(off), "the mission log changed what the twin did"
    assert on.rec.judge == off.rec.judge
    assert not (off.run_dir / M.DIRNAME).exists()
    names = {v.name for v in on.manifest.vehicles}
    c = check_schema(on.run_dir, names)
    assert c["recs"][-1]["event"] == "abort"            # stopped at 485 s, before mission.duration_s
    assert len(c["reports"]) == len(on.gcs.found) >= 3
    assert all(x["image_source"] == "twin_synthetic" for x in c["reports"])
    assert any(len(x["vehicles"]) >= 2 for x in c["reports"])
    assert 0.5 <= c["per_drone_s"] <= 10.0, c["per_drone_s"]


def test_an_end_without_a_start_still_opens_with_one(tmp_path):
    """A run that stops before its start was logged (an error while connecting) still reads start, then abort."""
    log = M.MissionLog(tmp_path, backend="test", gcs_id="GCS", clock="test")
    log.end(3.0, "error: ConnectionError: no heartbeat")
    log.end(4.0, "again")                                              # one end only
    log.close()
    recs = M.read(tmp_path)
    assert [(r["event"], r["sim_time"]) for r in recs] == [("start", 3.0), ("abort", 3.0)]
    assert recs[1]["note"].startswith("error:")
    _, problems = M.validate(tmp_path)
    assert problems == [], problems

