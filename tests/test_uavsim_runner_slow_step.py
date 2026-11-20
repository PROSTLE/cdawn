"""B05 review F2: `runner_slow_step`'s `sim_s` is what the slow step cost in simulation time. Before, it was the clock
right after the step, which nothing advances during a step (no link is read), so it was 0.0 by construction. Now each
record carries the overrun of the tick that follows it: how far the simulation clock ran past one tick while the runner
was busy. The fake fleet of `test_uavsim_conveyor_hook.py`; its world moves on only when a link is read, so a step that
moves it on stands for ArduPilot flying on while the runner computes. Skipped where pymavlink is not installed."""
from __future__ import annotations

import json

import pytest

pytest.importorskip("pymavlink")

from cdawn.backends.uavsim import runner as R  # noqa: E402

from tests.test_uavsim_conveyor_hook import _runner, b08_params  # noqa: E402,F401

STALL_TICKS = 25              # fake world ticks (0.1 s each) that pass inside one slow agent step


def _fly(params, tmp_path, monkeypatch, stall_at: float | None):
    monkeypatch.setattr(R, "SLOW_STEP_S", -1.0)          # log every step: the wall time is not under test
    r, _, copters = _runner(params, tmp_path)
    world = next(iter(copters.values())).w
    r.connect()
    name = next(iter(r.agents))
    ag = r.agents[name]
    real = ag.step
    hit = {}

    def step(t, *a, **k):
        out = real(t, *a, **k)
        if stall_at is not None and not hit and t >= r.t_start + stall_at:
            hit["t"] = t
            for _ in range(STALL_TICKS):
                world.tick()
        return out

    ag.step = step
    while r.t < r.t_start + 60.0:
        r.step()
    r.finish("test")
    evs = [json.loads(x) for x in (tmp_path / "run" / "events.jsonl").read_text().splitlines()]
    return evs, r, name, hit.get("t")


def test_a_slow_step_carries_the_simulation_time_it_cost(b08_params, tmp_path, monkeypatch):
    evs, r, name, t_hit = _fly(b08_params, tmp_path, monkeypatch, stall_at=30.0)
    slow = [e for e in evs if e.get("ev") == "runner_slow_step"]
    mine = [e for e in slow if e["t"] == t_hit]
    assert {e["part"] for e in mine} >= {name, "gcs"}            # every slow step of that tick
    cost = STALL_TICKS * 0.1
    assert all(abs(e["sim_s"] - cost) <= r.dt + 0.11 for e in mine)    # the tick that followed ran on by the stall
    others = [e for e in slow if e["t"] != t_hit and e["sim_s"] is not None]
    assert others and max(e["sim_s"] for e in others) <= 0.11    # an ordinary tick overruns by at most a fake tick
    assert [e["sim_s"] for e in slow if e["t"] == r.t] in ([], [None] * len([e for e in slow if e["t"] == r.t]))


def test_the_flight_is_otherwise_unchanged_by_the_logging(b08_params, tmp_path, monkeypatch):
    a, _, _, _ = _fly(b08_params, tmp_path / "a", monkeypatch, stall_at=None)
    monkeypatch.setattr(R, "SLOW_STEP_S", 1e9)                    # nothing logged
    r, _, _ = _runner(b08_params, tmp_path / "b")
    r.connect()
    while r.t < r.t_start + 60.0:
        r.step()
    r.finish("test")
    b = [json.loads(x) for x in (tmp_path / "b" / "run" / "events.jsonl").read_text().splitlines()]

    def strip(evs):
        return [{k: v for k, v in e.items() if k != "design_wall_s"} for e in evs
                if e.get("ev") not in ("provenance", "runner_slow_step")]
    assert strip(a) == strip(b)
