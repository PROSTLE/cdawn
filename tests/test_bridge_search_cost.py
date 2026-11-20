"""07 D178: a bridge search must not stall the `uavsim` runner (B05 step 2: every GCS step after a loss took 45-92 s
wall in the twin, one search 180 s, while ArduPilot flew on). The speed-ups are exact: the routes are the ones the code
before D178 (`c5acba9`) returns, recorded here, and the separation checks it makes are counted (deterministic, not wall
time) against a bound the code before broke by far (717,854 checks for `plan`, 488,605 and 242,164 for `recall`; after:
9,063, 5,473, 3,244; `eval_results/b05_stall_20261120/`). `_Traffic.at`'s shortcut for a drone back on its pad gives
what `Schedule.where` gives at every sample, asked in any order."""
from __future__ import annotations

import random

import pytest

from cdawn.autonomy import bridge as br
from cdawn.autonomy import conveyor as cv
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

EP = load_params()
SC = load_scenario("uavsim_forest_500").with_overrides({"policy": {"mode": "conveyor"}})
WD = build_world(SC, 1)
MAN = parse_manifest(make_manifest(SC, WD, 20), "<test>")
S = cv.schedule_from_scenario(SC, MAN, 50.0, EP.r_safe_m, EP.t_max_battery_s, None)
SPARES = [x for x in S.fleet_sysids if x not in S.roster.sysids]
E = min((abs(S.slot_q(480.0, e) - 3.0), e) for e in range(1, 90) if S.slot_q(480.0, e) is not None)[1]

# what `bridge.plan` at c5acba9 returns for this case (check values)
OLD_ROUTE = br.Route(entry=14, sysid=20, pad=(-374.0, -9.0), t0=766.0, t_top=801.0, z=70.0, t_go=801.0,
                     t_join=835.4363524999891, t_leave=1191.857153746217,
                     join_xy=(-98.09522022826175, 108.59261080440368), leave_xy=(27.082391636622617, 195.84196183868997),
                     home_s=49.4807980058593, t_desc=1253.0, descent_s=35.888888888888886, land_hold_s=49.0,
                     z_relay=45.0, high=(), layer_s=9.666666666666668, spot=None)
MAX_CHECKS = 20000            # separation checks one search may make here (the code before made 242,164 to 717,854)


@pytest.fixture
def counted(monkeypatch):
    n = {"hits": 0}
    orig = br._Check.hits

    def hits(self, *a):
        n["hits"] += 1
        return orig(self, *a)

    monkeypatch.setattr(br._Check, "hits", hits)
    return n


def test_plan_returns_the_old_route_with_few_checks(counted):
    assert E == 14 and SPARES == [20]
    r = br.plan(S, E, SPARES[0], 483.0, S.roster.owner, (), spares=SPARES)
    assert r == OLD_ROUTE
    assert counted["hits"] <= MAX_CHECKS, counted["hits"]


@pytest.mark.parametrize("t_c,t_max_s,t_desc,spot", [
    (900.0, 900.0, 930.0406944716008, (-299.0, -150.0)),   # no pad gap: open ground (07 D175)
    # waits over its pad for a gap; 1492.0 before 07 D183's brake moved the unwind's landings, and the gap, by 1 s
    (1000.0, 900.0, 1491.0, None),
])
def test_recall_returns_the_old_landing_with_few_checks(counted, t_c, t_max_s, t_desc, spot):
    u = S.with_tmax(t_c, t_max_s)
    counted["hits"] = 0
    r, ok = br.recall(u, OLD_ROUTE, t_c, u.roster.owner, spares=SPARES)
    assert ok and r.t_desc == t_desc and r.spot == spot
    assert counted["hits"] <= MAX_CHECKS, counted["hits"]


def _at_reference(tr: br._Traffic, k: int) -> list:
    """`_Traffic.at` before 07 D178: `Schedule.where` at every sample."""
    s, t = tr.s, k * br.CHECK_DT_S
    hand = s.inp.takeoff_handoff_m
    out = []
    for e, pl in tr.pads.items():
        t_to = s.takeoff_at(e)
        if t < t_to - 1e-9:
            continue
        ds = s.descent_start(e)
        for pad in pl:
            sp = s.where(t, e, pad)
            if t_to <= t <= t_to + s.inp.arm_to_air_s + tr.slack or ds <= t <= ds + s.landing_budget:
                out.append(("c", pad, max(hand, sp.pos[2])))
            elif sp.phase != cv.PAD and sp.pos[2] > 1.0:
                out.append(("p", sp.pos))
    return out


def test_traffic_shortcut_is_where():
    chk = br._Check(S, E, SPARES[0], 483.0, S.roster.owner, (), SPARES)
    ks = list(range(int(400 / br.CHECK_DT_S), int(2400 / br.CHECK_DT_S), 3))
    random.Random(7).shuffle(ks)                        # asked out of order, as the search does
    for k in ks:
        assert chk.traffic.at(k) == _at_reference(chk.traffic, k), k
    assert chk.traffic._down                            # the shortcut was taken
