"""Brief B04 step 0 (F9, F10, 07 D139): seeds that vary the flight, every loss logged with its slot and its
07 D121 recovery, and `all_home` over every drone not lost to an injected failure."""
from __future__ import annotations

import json

import pytest
import yaml

from cdawn.config.loader import SCENARIOS_DIR
from cdawn.eval import batch
from cdawn.eval.metrics import LiveMetrics
from cdawn.twin.sim import Simulation

PROFILES = yaml.safe_load((SCENARIOS_DIR / "eval_profiles.yaml").read_text(encoding="utf-8"))
SCORING = {"priority": {"survivor": 1.0}, "match_radius_m": 5.0, "unconfirmed_credit": 0.5, "late_credit": 0.5,
           "tau_find_s": 600.0}


def test_a_varied_schedule_is_a_function_of_the_seed_and_inside_the_window():
    a = batch.vary_schedule(PROFILES["fail1"], 3)
    assert a == batch.vary_schedule(PROFILES["fail1"], 3)
    times = {batch.vary_schedule(PROFILES["fail1"], s)[0]["t"] for s in range(1, 11)}
    assert len(times) == 10 and all(450.0 <= t <= 1050.0 for t in times)
    assert all(0.0 <= batch.vary_schedule(PROFILES["fail1"], s)[0]["pick_u"] < 1.0 for s in range(1, 11))


def test_steps_sharing_a_window_share_one_draw():
    for s in range(1, 6):
        f3 = batch.vary_schedule(PROFILES["fail3"], s)
        assert len({st["t"] for st in f3}) == 1                     # three losses, still at one moment
        assert len({st["pick_u"] for st in f3}) == 3                # of three drones drawn apart
        on, off = batch.vary_schedule(PROFILES["gcs_outage"], s)
        assert off["t"] - on["t"] == pytest.approx(90.0)            # the outage keeps its length


def test_without_vary_a_profile_flies_as_before():
    for name, steps in PROFILES.items():
        plain = batch.plain_schedule(steps or [])
        assert all("vary_t" not in st and "pick" not in st and "pick_u" not in st for st in plain), name
    assert batch.plain_schedule(PROFILES["fail1"]) == [{"t": 600, "cmd": "fail", "role": "any"}]
    assert batch.vary_schedule(PROFILES["baseline"] or [], 1) == []
    assert batch.vary_schedule(PROFILES["ber_1e-4"], 7) == PROFILES["ber_1e-4"]


def _conveyor(seed: int, vary: bool, until: float = 80.0) -> Simulation:
    sim = Simulation("uavsim_forest_500", seed=seed, fleet=19, log_dir=False, params_override={"R_COMM": 50.0},
                     overrides={"policy": {"mode": "conveyor"}}, use_tuned=False, vary=vary)
    sim.run(until)
    return sim


def _flight(sim: Simulation) -> str:
    return json.dumps([e for e in sim.rec.events if e.get("ev") != "provenance"], sort_keys=True, default=str)


def test_a_varied_seed_replays_bit_for_bit_and_draws_the_measured_spread():
    a, b = _conveyor(2, True), _conveyor(2, True)
    assert _flight(a) == _flight(b)
    to = [e for e in a.rec.events if e.get("ev") == "vary_takeoff"]
    assert to and to[0]["first"] and 17.5 <= to[0]["arm_to_air_s"] <= 20.25
    assert all(6.95 <= e["arm_to_air_s"] <= 7.30 for e in to[1:])
    delays = {v.extra["delay_s"] for v in a.vehicles.values()}
    assert len(delays) > 1 and all(0.55 <= d <= 0.80 for d in delays)
    assert _flight(_conveyor(3, True)) != _flight(a)


def test_without_vary_nothing_is_drawn():
    sim = _conveyor(2, False, until=30.0)
    assert sim.vary is None and sim.vary_rng is None
    assert not any(e.get("ev") == "vary_takeoff" for e in sim.rec.events)
    assert all("delay_kf" not in v.extra for v in sim.vehicles.values())


def test_a_loss_is_logged_with_its_slot_and_all_home_skips_only_injected_losses():
    sim = _conveyor(1, False, until=420.0)
    on = [n for n, ag in sim.agents.items() if ag.conv_slot and ag.conv_slot[1] is not None]
    assert on
    sim.fail_uav(on[-1])
    ev = [e for e in sim.rec.events if e.get("ev") == "disturbance" and e.get("kind") == "uav_failure"][-1]
    assert ev["phase"] == "station" and ev["slot_kind"] in ("link", "search") and ev["slot"] >= 1.0
    sim.finish()
    home = [e for e in sim.rec.events if e.get("ev") == "mission_end"][-1]["home"]
    assert on[-1] not in home and len(home) == len(sim.vehicles) - 1
    flat = next(n for n in sim.vehicles if n not in sim.injected)
    sim.vehicles[flat].alive, sim.vehicles[flat].status = False, "out_of_charge"
    sim.finish()
    home = [e for e in sim.rec.events if e.get("ev") == "mission_end"][-1]["home"]
    assert home[flat] is False                                  # F10: a drone run flat is a drone not home


def test_conveyor_losses_carry_slot_and_recovery_with_never_written_as_never():
    m = LiveMetrics(SCORING, ["survivor"], 10.0)
    m.event({"t": 0.0, "ev": "conveyor_schedule", "n_slots": 3, "period_s": 10.0, "line_end_s": 300.0, "tag": 1.0})
    m.event({"t": 100.0, "ev": "disturbance", "kind": "uav_failure", "drone": "uav_0", "phase": "station",
             "slot": 2.0, "slot_kind": "link"})
    m.event({"t": 250.0, "ev": "disturbance", "kind": "uav_failure", "drone": "uav_1", "phase": "station",
             "slot": 3.0, "slot_kind": "search"})
    m.event({"t": 320.0, "ev": "disturbance", "kind": "uav_failure", "drone": "uav_2", "phase": "home"})
    for t in range(0, 300):
        k = 2 if 100 <= t < 160 else (3 if t % 10 >= 2 else 2)
        m.event(_state(float(t), k))
    s = m.summary()
    a, b, c = s["conveyor_losses"]
    assert (a["slot_kind"], a["slot"], a["recovery_s"], a["never"]) == ("link", 2.0, 60.0, False)
    assert (b["slot_kind"], b["recovery_s"], b["never"]) == ("search", 0.0, False)
    assert c["after_line_end"] and c["recovery_s"] is None and not c["never"]
    assert s["conveyor_recovery_s"] == [60.0, 0.0]                # D121's list as before
    m = LiveMetrics(SCORING, ["survivor"], 10.0)                  # a hole that lasts to the line's end
    m.event({"t": 0.0, "ev": "conveyor_schedule", "n_slots": 3, "period_s": 10.0, "line_end_s": 300.0, "tag": 1.0})
    m.event({"t": 100.0, "ev": "disturbance", "kind": "uav_failure", "drone": "uav_0", "phase": "station",
             "slot": 4.0, "slot_kind": "search"})
    for t in range(0, 300):
        m.event(_state(float(t), 2 if t >= 100 else (3 if t % 10 >= 2 else 2)))
    (d,) = m.summary()["conveyor_losses"]
    assert d["never"] and d["recovery_s"] is None and not d["after_line_end"]


def _state(t, working, n_total=5):
    return {"t": t, "ev": "state", "drones": {f"uav_{i}": {"state": "WORKING" if i < working else "ENROUTE"}
                                                for i in range(n_total)}}
