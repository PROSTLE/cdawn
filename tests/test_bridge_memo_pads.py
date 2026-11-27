"""07 D232: `bridge._Memo` shared by every route a planning cycle checks, and one answer per (t, entry) in the phases
`Schedule.where` computes without the pad (waiting at the entry point, entering, on station, climbing out, from the
entrant's step time on). The memo must give, for every pad, exactly what `Schedule.where` gives, in any query order."""
import random

import pytest

from cdawn.autonomy import bridge as br
from cdawn.autonomy import conveyor as cv
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

EP = load_params()
SC = load_scenario("uavsim_forest_500").with_overrides({"policy": {"mode": "conveyor"}})
MAN = parse_manifest(make_manifest(SC, build_world(SC, 1), 20), "<test>")


@pytest.mark.parametrize("r_comm", [50.0, 100.0])
def test_the_memo_answers_as_the_schedule_from_every_pad(r_comm):
    s = cv.schedule_from_scenario(SC, MAN, r_comm, EP.r_safe_m, EP.t_max_battery_s, None)
    pads = list(s.pads.values())
    n = s.ch.n_slots
    qs = [(round(i * 0.7, 3), e, p) for i in range(0, 4300) for e in range(1, 3 * n + 4) for p in pads[::3]]
    random.Random(7).shuffle(qs)
    memo = br._Memo(s)
    for t, e, p in qs[:60000]:
        got = memo.where(t, e, p)
        want = s.where(t, e, p)
        assert got == want, (t, e, p)
    assert len(memo._wi) > 1000                                 # the pad-free answers were used, not just stored
