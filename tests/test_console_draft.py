"""07 D249: the console opens on a draft (the world and an aircraft on every pad, no line designed) and plans a run only
when Launch or New run asks; planning reports its steps for the panel's loading card and flies at once on Launch."""

from __future__ import annotations

import time

from cdawn.autonomy import formation
from cdawn.server import app as server


def test_draft_opens_without_designing_and_launch_plans_then_flies(tmp_path, monkeypatch):
    monkeypatch.setenv(server.SCENARIO_ENV, "uavsim_forest_500")
    designs = []
    real = formation.design
    monkeypatch.setattr(formation, "design", lambda *a, **k: designs.append(1) or real(*a, **k))
    c = server.Controller()
    assert c.draft and c.paused and not designs                     # nothing planned to open the page
    assert len(c.sim.vehicles) == len(c.sim.world.pads)              # an aircraft on every pad
    assert c.state_payload(0)["draft"] is True
    assert "No run planned yet" in c.init_payload()["feasibility"]["line"]
    assert "error" in c.command({"cmd": "resume"})                   # a draft is never flown
    assert "error" in c.command({"cmd": "fail_role", "role": "relay"})
    seed = c.cfg["seed"]

    steps = []
    step = c._step
    monkeypatch.setattr(c, "_step", lambda s: (steps.append(s), step(s)))
    assert c.command({"cmd": "reset", "seed": seed, "params": {}, "start": True}) == {"reinit": True}
    assert steps == ["world", "design", "fleet", "sim"] and c.progress is None
    assert not c.draft and not c.paused and c.sim.seed == seed       # the layout on screen, flying
    t0 = time.time()
    while c.sim.t == 0 and time.time() - t0 < 10:
        time.sleep(0.05)
    assert c.sim.t > 0


def test_a_refused_run_leaves_the_draft_in_force(tmp_path, monkeypatch):
    monkeypatch.setenv(server.SCENARIO_ENV, "uavsim_forest_500")
    c = server.Controller()
    sim = c.sim
    res = c.command({"cmd": "reset", "fleet": 2, "params": {}, "start": True})
    assert "error" in res and c.sim is sim and c.draft and c.progress is None
