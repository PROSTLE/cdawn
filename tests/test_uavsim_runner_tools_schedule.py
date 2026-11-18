"""Brief B10 step 2: the `uavsim` analysis tools rebuild the schedule a run flew, whichever design the checking code
plans. Since the split chain (07 D135) `formation.design` plans a split chain at R_COMM 50 where B09's flight 3 flew
today's line; `flown_schedule` (tools/uavsim_conveyor_check.py) checks the rebuilt schedule against the turns the
runner logged and falls back to `formation._design_classic`. Uses flight 3's manifest (the run's own, in eval_results);
skipped where that file is absent (the twin's Docker image excludes eval_results)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MAN = ROOT / "eval_results/uavsim_conveyor2_20261118/b09_flight3_20261118T041357Z_manifest.json"
if not MAN.exists():
    pytest.skip("flight 3's manifest is not in this checkout", allow_module_level=True)
sys.path.insert(0, str(ROOT / "tools"))

from uavsim_conveyor_check import flown_schedule  # noqa: E402

from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import LiveParams, load_manifest_file, load_scenario  # noqa: E402
from cdawn.config.params import EvalParams  # noqa: E402


def _cs(s, t_start, split=None, steps=40):    # the runner logs two rounds of the roster
    """The runner's `conveyor_schedule` event for schedule `s` (built at clock origin 0): turns in mission time."""
    cs = {"t_start": t_start, "turns": [{"step": j, "takeoff": round(s.takeoff_at(j), 2)}
                                        for j in range(1, steps + 1)]}
    if split is not None:
        cs["split"] = split
    return cs


@pytest.fixture(scope="module")
def setup():
    sc = load_scenario("uavsim_forest_500").with_overrides({"policy": {"mode": "conveyor"}})
    man = load_manifest_file(str(MAN))
    live = LiveParams.from_eval(EvalParams(r_safe_m=20.0, r_comm_m=50.0, t_max_battery_s=1200.0, source="<test>"),
                                sc.num("comms.r_comm_ceiling_m"))
    return sc, man, live


def test_a_split_chain_flight_rebuilds_with_the_analysers_own_design(setup):
    sc, man, live = setup
    s, how = flown_schedule(sc, man, live, {"t_start": 0.0, "turns": []})
    assert how == "design" and s.ch.split                    # at R_COMM 50 the analyser plans a split chain
    s2, how2 = flown_schedule(sc, man, live, _cs(s, 24.0, split=True))
    assert how2 == "design" and s2.ch.split and s2.ch.n_slots == s.ch.n_slots


def test_flight_3s_line_rebuilds_with_the_classic_design(setup):
    sc, man, live = setup
    keep = fm._design
    fm._design = fm._design_classic
    try:
        classic, _ = flown_schedule(sc, man, live, {"t_start": 0.0, "turns": []})
    finally:
        fm._design = keep
    assert not classic.ch.split and classic.ch.n_slots == 16     # flight 3: 16 slots, 7 link (B09 Result)
    s, how = flown_schedule(sc, man, live, _cs(classic, 24.13))  # flight 3's event has no `split` key
    assert how == "_design_classic" and not s.ch.split and s.ch.n_slots == 16
    assert fm._design is keep                                    # the analyser is left as it was


def test_no_design_matching_raises(setup):
    sc, man, live = setup
    with pytest.raises(AssertionError):
        flown_schedule(sc, man, live, {"t_start": 0.0, "turns": [{"step": 1, "takeoff": -999.0}]})
