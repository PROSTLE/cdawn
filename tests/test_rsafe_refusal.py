"""07 D200: when no relay spacing flies (R_SAFE 35 m at R_COMM 50; 27 and 30 m were refused until 07 D209, which starts
them with a line built for R_COMM 55 and 60 m, and are still where the first and widest checks differ), the refusal says that every spacing from
`policy.relay_spacing_fraction` to the widest of `policy.relay_spacing_fallback` was tried, and names the check that
refused the widest. Before, the console, the analyser and `Schedule` named the 0.8 attempt's check (`_geometry`: the
gate relay) although the widest attempt failed elsewhere (the entrant's waiting point)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from cdawn.autonomy import formation as fm
from cdawn.autonomy.conveyor import schedule_from_scenario
from cdawn.autonomy.relay import conveyor_feasibility
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.server.app import console_run
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

SC = load_scenario("uavsim_forest_500")
EP = load_params()
WORLD = build_world(SC, 1)
MANIFEST = parse_manifest(make_manifest(SC, WORLD, len(WORLD.pads)), "<test>")
BASE = SC.num("policy.relay_spacing_fraction")
WIDER = tuple(float(f) for f in SC.get("policy.relay_spacing_fallback"))
R_LOW = 50.0
REFUSED = (35.0, 40.0)                       # no spacing up to the widest flies at R_COMM 50, nor any range (D209)


def widest_reason(r_safe: float) -> str:
    inp = fm.inputs_from_scenario(SC, MANIFEST, R_LOW, r_safe, EP.t_max_battery_s)
    last = replace(inp, spacing_fraction=max(WIDER))
    ch = fm.design(last)
    return ch.reason if not ch.feasible else fm.step_timing(ch, last).reason


def says_every_spacing_was_tried(msg: str, r_safe: float) -> None:
    assert f"from {BASE:g} to {max(WIDER):g}" in msg, msg
    assert f"at {max(WIDER):g}: {widest_reason(r_safe)}" in msg, msg


@pytest.mark.parametrize("r_safe", REFUSED)
def test_the_console_names_the_widest_spacing_tried_and_its_check(r_safe):
    inp = fm.inputs_from_scenario(SC, MANIFEST, R_LOW, r_safe, EP.t_max_battery_s)
    assert not fm.flies(inp)
    with pytest.raises(ValueError) as e:
        console_run({"scenario": "uavsim_forest_500", "seed": 1, "policy_mode": "conveyor",
                     "params": {"R_COMM": R_LOW, "R_SAFE": r_safe}})
    says_every_spacing_was_tried(str(e.value), r_safe)


def test_at_27_m_the_widest_attempt_fails_a_different_check_than_the_first():
    """The case that made the old message misleading: 0.8 fails the gate relay's geometry, 0.95 the entrant's wait."""
    inp = fm.inputs_from_scenario(SC, MANIFEST, R_LOW, 27.0, EP.t_max_battery_s)
    assert fm.design(inp).reason != widest_reason(27.0)


def test_the_schedule_and_the_analyser_give_the_same_reason():
    """The twin and the uavsim runner build the line with `schedule_from_scenario`: its error is the run's only word."""
    with pytest.raises(ValueError) as e:
        schedule_from_scenario(SC, MANIFEST, R_LOW, 35.0, EP.t_max_battery_s)
    says_every_spacing_was_tried(str(e.value), 35.0)
    f = conveyor_feasibility(SC, MANIFEST, R_LOW, 35.0, EP.t_max_battery_s)
    assert f["feasible"] is False and f["reason"] == str(e.value)


def test_with_no_fallback_the_reason_is_the_check_itself():
    inp = fm.inputs_from_scenario(SC, MANIFEST, R_LOW, 27.0, EP.t_max_battery_s)
    assert fm.refusal(inp, ()) == fm.design(inp).reason
