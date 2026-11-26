"""07 D236: on an overlap apron (a take-off during a landing on a far pad) the schedule launches in the line's checked
`launch_order`, and a GCS hand-over never puts a take-off on a pad the overlap matrix forbids during a landing.

Twin finding W9.2 F1 (`eval_results/w92_params_1km_20261126/`): R_COMM 100 + R_SAFE 15 on the 1 km mirror designed an
overlap apron, but the schedule handed turns out in sysid order: 13 pairs at 12.0 m a flight, a take-off beside a
landing. Judged here on the schedule's own windows: launch command to `apron_hold_s` later, descent start to the end
of the landing budget."""

import pytest

from cdawn.autonomy import conveyor as cv
from cdawn.autonomy import formation as fm
from tests.test_formation import MANIFEST, SC, two_apron_inputs

SLOW = dict(landing_budget_s=60.0, takeoff_cycle_s=25.0)
PAD_SYSIDS = tuple(v.sysid for v in MANIFEST.vehicles)       # `inp.pads_xy` order


@pytest.fixture(scope="module")
def line():
    inp = two_apron_inputs(**SLOW)
    ch = fm.design(inp)
    tm = fm.step_timing(ch, inp)
    assert ch.apron_mode == "overlap" and tm.ok and ch.overlap_lag > 0
    return ch, inp, tm, fm.overlap_matrix(ch, inp)


def build(line, **kw):
    ch, inp, tm, _ = line
    return cv.Schedule.build(ch, inp, tm, tm.takeoff_s, PAD_SYSIDS, SC.num("vehicle.descent_max_mps"),
                             inp.landing_budget_s, inp.swap_s, **kw)


def apron_clashes(s: cv.Schedule, matrix, owner, steps: int) -> tuple[int, list]:
    """(take-off/landing pairs that overlap in time, those whose pads the matrix forbids)."""
    pad = {x: PAD_SYSIDS.index(x) for x in PAD_SYSIDS}
    hold, land = s.ch.apron_hold_s, s.landing_budget
    hits, bad = 0, []
    for j in range(1, steps + 1):
        up = (s.takeoff_at(j), s.takeoff_at(j) + hold)
        for e in range(1, j):
            d0 = s.descent_start(e)
            if d0 < up[1] and up[0] < d0 + land:
                hits += 1
                if not matrix[pad[owner(j)]][pad[owner(e)]]:
                    bad.append((j, owner(j), e, owner(e)))
    return hits, bad


def test_overlap_schedule_launches_in_the_checked_order(line):
    ch, _inp, _tm, matrix = line
    s = build(line, pad_sysids=PAD_SYSIDS)
    assert s.roster.sysids == tuple(PAD_SYSIDS[p] for p in ch.launch_order)
    hits, bad = apron_clashes(s, matrix, s.roster.owner, 4 * ch.fleet_needed)
    assert hits > 0 and bad == []
    # the order the schedule used before (sorted sysids) puts take-offs beside landings on this apron
    old = cv.Roster(tuple(sorted(PAD_SYSIDS))[: ch.fleet_needed])
    assert apron_clashes(s, matrix, old.owner, 4 * ch.fleet_needed)[1]


def test_overlap_line_with_no_pad_map_is_refused(line):
    with pytest.raises(ValueError, match="overlap apron"):
        build(line)


def test_handovers_keep_the_overlap_apron(line):
    ch, _inp, _tm, matrix = line
    s = build(line, pad_sysids=PAD_SYSIDS)
    s.t_eff = 30.0
    book = cv.TurnKeeper(s, s.t_eff)
    everyone = set(PAD_SYSIDS)
    moved = 0
    for k, x in enumerate(s.roster.sysids[:4]):           # one line drone after another stops being fit
        t = s.takeoff_at(1 + k * ch.fleet_needed // 4)
        moved += len(book.update(t, everyone, everyone - {x}, {s.tag: everyone}))
    assert moved > 0
    hits, bad = apron_clashes(s, matrix, book.view(s).owner, 4 * ch.fleet_needed)
    assert hits > 0 and bad == []
