"""07 D262: the end rule (07 D114) keeps every pair of leavers R_SAFE + buffer apart on the return layer, as planned.

`uavsim` Q4 (1 km forest, R_COMM 100, R_SAFE 15, `1547526`) came to 12.79 m: a leaver from an inner slot waited over
its exit point on the return layer while the leaver before it flew home through that point (the schedule itself
had them 3.07 m apart at mission 3107.5 s; 3.14 m at R_COMM 50, R_SAFE 25; 2.04 m at R_COMM 75). The end is now
D117's unwind: home at once, down on arrival. This samples every line entry's `Schedule.where` from the line's end
to its last landing and checks the closest airborne pair against `min_sep_m` (no flight, no safety layer)."""
from __future__ import annotations

import itertools
import math

import pytest

from cdawn.autonomy import conveyor as cv
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

SC = load_scenario("uavsim_forest_1000")
WORLD_ = build_world(SC, 1)
MANIFEST = parse_manifest(make_manifest(SC, WORLD_, len(WORLD_.pads)), "<test>")


def _closest_after_line_end(s: cv.Schedule, dt: float = 0.5) -> tuple[float, float, int, int]:
    lo = max(1, s.last_entry - 4 * s.ch.n_slots - 4)
    ents = range(lo, s.last_entry + 1)
    best = (math.inf, 0.0, 0, 0)
    t, t_end = s.line_end_t, s.last_landing_s()
    while t <= t_end:
        pts = {}
        for e in ents:
            sp = s.where(t, e, s.pads[s.roster.owner(e)])
            if sp.phase != cv.PAD and sp.pos[2] > 1.0:
                pts[e] = sp.pos
        for a, b in itertools.combinations(sorted(pts), 2):
            d = math.dist(pts[a], pts[b])
            if d < best[0]:
                best = (d, t, a, b)
        t += dt
    return best


@pytest.mark.parametrize("r_comm, r_safe", [(100.0, 15.0), (50.0, 25.0)])
def test_leavers_at_the_line_end_are_planned_a_separation_apart(r_comm, r_safe):
    s = cv.schedule_from_scenario(SC, MANIFEST, r_comm, r_safe, load_params().t_max_battery_s, 24)
    d, t, a, b = _closest_after_line_end(s)
    assert d >= s.inp.min_sep_m - 1e-6, f"entries {a} and {b} planned {d:.2f} m apart at {t:.1f} s"
