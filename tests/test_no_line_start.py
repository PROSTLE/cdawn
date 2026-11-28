"""07 D238 (W9.2 F2): a start at evaluator values with no conveyor line (R_COMM 30 or 40 on the 1 km forest) ends cleanly
with S32's flag in the run's own log, instead of a `ValueError` traceback before any drone connects. The twin and the
`uavsim` runner log one `mission_not_possible` event with the console's sentence, the check that failed and the values
in force, launch no drone (never armed, never RTL: S6) and end the run with `mission_end`. Nothing here sets a lower
bound on R_COMM: the refusal is the designer failing at the values given."""
from __future__ import annotations

import json
import os
import sys

import pytest

from cdawn.autonomy import conveyor as cv
from cdawn.twin.sim import Simulation

SCEN = "uavsim_forest_1000"
# The designer's refusal at R_COMM 40 on 1 km, without 07 D209's range search (which takes minutes cold: B14 review
# F3); the full search refuses too (W9.2 README F2), checked by the slow test below and by the twin flight of 07 D238
FAST = {"policy": {"mode": "conveyor", "start_range_fallback_step_m": 0}}


def _events(sim) -> list[dict]:
    return sim.rec.events


def _assert_clean_refusal(sim, r_comm: float) -> None:
    ev = [e for e in _events(sim) if e.get("ev") == "mission_not_possible"]
    assert len(ev) == 1
    e = ev[0]
    assert e["t"] == 0.0 and e["R_COMM"] == r_comm and e["fleet"] == len(sim.vehicles)
    assert e["R_SAFE"] == sim.live.r_safe_m and e["T_MAX_BATTERY_s"] == sim.live.t_max_battery_s
    assert e["reason"] and e["flag"] == cv.no_line_flag(r_comm, e["reason"])     # the console's sentence
    assert sim.conveyor is None and sim.duration == 0.0
    sim.run()
    for _ in range(50):                                  # a caller that steps on anyway moves only the clock
        sim.step()
    sim.finish()
    evs = _events(sim)
    assert not any(x.get("ev") in ("sortie", "sortie_overtime", "out_of_charge", "collision", "separation_violation",
                                   "geofence_exit") for x in evs)
    assert all(v.on_ground and v.airborne_s == 0.0 for v in sim.vehicles.values())
    end = [x for x in evs if x.get("ev") == "mission_end"]
    assert len(end) == 1 and all(end[0]["home"].values())
    assert all(v["airborne_s"] == 0.0 for v in end[0]["vehicles"].values())


def test_the_flag_is_the_consoles_sentence():
    e = cv.NoLine("two drones come within 17.6 m, below R_SAFE + buffer", 40.0, 20.0, 1200.0, 24)
    assert isinstance(e, ValueError) and str(e) == e.reason          # the refusal itself, as before (07 D200)
    ev = e.event(3.5)
    assert ev == {"t": 3.5, "ev": "mission_not_possible",
                  "flag": "no conveyor line fits at R_COMM 40 m (two drones come within 17.6 m, below R_SAFE + buffer)",
                  "reason": e.reason, "R_COMM": 40.0, "R_SAFE": 20.0, "T_MAX_BATTERY_s": 1200.0, "fleet": 24}


def test_twin_at_rcomm_40_on_1km_flags_and_launches_nothing():
    sim = Simulation(SCEN, seed=1, fleet=24, log_dir=False, params_override={"R_COMM": 40}, overrides=FAST)
    _assert_clean_refusal(sim, 40.0)


@pytest.mark.skipif(not os.environ.get("CDAWN_SLOW"), reason="set CDAWN_SLOW=1: 07 D209's range search (minutes cold)")
@pytest.mark.parametrize("r_comm", [30.0, 40.0])
def test_twin_with_the_full_start_search_flags_too(r_comm):
    sim = Simulation(SCEN, seed=1, fleet=24, log_dir=False, params_override={"R_COMM": r_comm},
                     overrides={"policy": {"mode": "conveyor"}})
    _assert_clean_refusal(sim, r_comm)


def test_twin_writes_the_flag_to_its_log_file(tmp_path):
    sim = Simulation(SCEN, seed=1, fleet=24, log_dir=tmp_path, params_override={"R_COMM": 40}, overrides=FAST)
    sim.run()
    sim.finish()
    evs = [json.loads(x) for x in (sim.run_dir / "events.jsonl").read_text().splitlines()]
    assert [e["ev"] for e in evs if e["ev"] in ("provenance", "mission_not_possible", "mission_end")] == \
        ["provenance", "mission_not_possible", "mission_end"]


# ---------------------------------------------------------------------------------------------- uavsim runner, fake fleet
def _fake_runner(tmp_path, r_comm: float, r_safe: float):
    pytest.importorskip("pymavlink")
    from tests.test_uavsim_conveyor_hook import manifest8
    from tests.test_uavsim_runner import FakeCopter, NoCamera, World
    from cdawn.backends.uavsim import runner as R
    from cdawn.backends.uavsim.link import MavLink

    p = tmp_path / "params.yaml"
    p.write_text(f"R_SAFE: {r_safe}\nR_COMM: {r_comm}\nT_MAX_BATTERY: 20\n", encoding="utf-8")
    w, m = World(), manifest8()
    copters = {v.name: FakeCopter(w, v.sysid, v.spawn_enu) for v in m.vehicles}
    sent = []
    for c in copters.values():                           # every command and setpoint a drone receives
        c.mav.command_long_send = (lambda *a, c=c: sent.append(("cmd", c.sysid, a[2])))
        c.mav.set_position_target_local_ned_send = (lambda *a, c=c: sent.append(("sp", c.sysid)))
    links = {v.name: MavLink(v, source_system=250, conn=copters[v.name]) for v in m.vehicles}
    r = R.Runner(scenario=SCEN, out=tmp_path / "run", manifest=m, params_path=str(p), links=links, feed=NoCamera(),
                 decoder=object(), overrides={"policy": {"mode": "conveyor"}})
    return R, r, copters, sent


# R_SAFE 35 m: no relay spacing flies on the fake fleet's eight pads at any range (as on every world, 07 D200)
NO_LINE = (40.0, 35.0)


def test_runner_connect_flags_and_touches_no_drone(tmp_path):
    R, r, copters, sent = _fake_runner(tmp_path, *NO_LINE)
    r.connect()
    assert r.not_possible is not None and r.conveyor is None and r.t_start is None
    e = r.not_possible
    assert e["ev"] == "mission_not_possible" and e["R_COMM"] == 40.0 and e["R_SAFE"] == 35.0 and e["fleet"] == 8
    assert e["flag"] == cv.no_line_flag(40.0, e["reason"])
    assert not sent and not r.pilots                      # nothing armed, no mode set, no setpoint: all on their pads
    assert all(not c.armed and c.max_alt < 1.0 for c in copters.values())
    s = r.finish("mission_not_possible")
    evs = [json.loads(x) for x in (tmp_path / "run" / "events.jsonl").read_text().splitlines()]
    assert [x["ev"] for x in evs if x["ev"] in ("mission_not_possible", "mission_end")] == \
        ["mission_not_possible", "mission_end"]
    assert s["why"] == "mission_not_possible" and s["phases"] == {}


def test_runner_main_ends_normally_with_the_flag(tmp_path, monkeypatch, capsys):
    R, r, copters, sent = _fake_runner(tmp_path, *NO_LINE)
    monkeypatch.setattr(R, "Runner", lambda **kw: r)
    monkeypatch.setattr(sys, "argv", ["runner", "--out", str(tmp_path / "run"), "--policy-mode", "conveyor"])
    assert R.main() == 0                                  # no traceback, exit 0
    out = capsys.readouterr().out
    assert "mission_not_possible" in out and "no conveyor line fits at R_COMM 40 m" in out
    evs = [json.loads(x) for x in (tmp_path / "run" / "events.jsonl").read_text().splitlines()]
    end = [x for x in evs if x["ev"] == "mission_end"]
    assert len(end) == 1 and end[0]["why"] == "mission_not_possible"
    assert not any(x["ev"] == "runner_error" for x in evs)
    assert not sent and all(not c.armed for c in copters.values())


def test_runner_refusal_writes_a_valid_mission_log(tmp_path):
    """FLIGHTS_PENDING row L / Q0: the refused start's mission log opens with `start` (the values in force, no clock:
    no link was read) and ends with `abort` naming why, so `tools/mission_log_check.py` passes it (it failed on Q0's
    `abort`-only log)."""
    from cdawn.eval import mission_log as M
    R, r, copters, sent = _fake_runner(tmp_path, *NO_LINE)
    r.connect()
    r.finish("mission_not_possible")
    _, problems = M.validate(tmp_path / "run")
    assert problems == [], problems
    recs = [x for x in M.read(tmp_path / "run") if x["kind"] == "mission"]
    assert [x["event"] for x in recs] == ["start", "abort"]
    assert "R_COMM 40.0 m" in recs[0]["note"] and recs[0]["clock"].startswith("none")
    assert len(recs[0]["fleet"]) == 8 and recs[1]["note"] == "mission_not_possible"
    assert not sent
