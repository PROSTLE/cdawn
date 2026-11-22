"""Brief B11 fixes 3 and 4 (07 D206, D207): a live R_COMM rise or R_SAFE drop leaves the conveyor line valid, and an
R_COMM drop after which no line fits leaves it separated as built: in both the line flies on with no announcement and
no new line. A change that tightens the line and has a line that fits is still announced (07 D111)."""
from __future__ import annotations

import pytest

from cdawn.twin.sim import Simulation


def _fly(name: str, value: float, r_comm: float = 50.0, t_change: float = 60.0, t_end: float = 120.0) -> Simulation:
    sim = Simulation("uavsim_forest_500", seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                     fleet=20, params_override={"R_COMM": r_comm, "R_SAFE": 20.0}, use_tuned=False)
    while sim.t < t_change:
        sim.step()
    sim.set_param(name, value)
    while sim.t < t_end:
        sim.step()
    return sim


@pytest.mark.parametrize("name,value,why", [("r_comm", 100.0, "still valid"), ("r_safe", 15.0, "still valid"),
                                            ("r_comm", 30.0, "no line fits")])
def test_the_line_flies_on(name, value, why):
    sim = _fly(name, value)
    ev = sim.rec.events
    assert not [e for e in ev if e.get("ev") == "conveyor_change_announced"]
    kept = [e for e in ev if e.get("ev") == "conveyor_change_kept"]
    assert len(kept) == 1 and kept[0]["built_for"] == [50.0, 20.0] and kept[0]["why"] == why
    assert sim.gcs.turns.s.last_entry is None or sim.gcs.turns.s.last_entry > 20   # only the line end, no cut-off
    assert sim.gcs.turns.s.successor is None


def test_a_tightening_change_with_a_line_is_still_announced():
    sim = _fly("r_comm", 50.0, r_comm=100.0)
    ev = sim.rec.events
    ann = [e for e in ev if e.get("ev") == "conveyor_change_announced"]
    assert len(ann) == 1 and ann[0]["successor_t0"] is not None
    assert not [e for e in ev if e.get("ev") == "conveyor_change_kept"]
