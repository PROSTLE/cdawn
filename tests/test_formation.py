"""Conveyor-line geometry and sizing (brief B02, Part 2 gate item 1): property tests.

Every property is checked on the organisers' world at many random R_COMM, R_SAFE, T_MAX_BATTERY,
fleet and apron values, and on the same world turned and mirrored so that nothing depends on the
GCS standing west of the area. Random times and step fractions are drawn between the positions the
analyser itself samples, so a rule that only holds on its grid would fail here.
"""

import math
import random
from dataclasses import replace

import numpy as np
import pytest

from cdawn.autonomy import formation as fm
from cdawn.autonomy.safety import Airspace
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

SC = load_scenario("uavsim_forest_500")
EP = load_params()
WORLD = build_world(SC, 1)
MANIFEST = parse_manifest(make_manifest(SC, WORLD, len(WORLD.pads)), "<test>")
CEILING = SC.num("comms.r_comm_ceiling_m")

# The analyser samples a sweep at SWEEP_SAMPLES positions and a step at STEP_SAMPLES fractions; a
# distance can dip between samples by less than this. It is a tenth of policy.separation_buffer_m,
# so a pass here still leaves the planning buffer over R_SAFE itself.
GRID_TOL_M = 0.1 * SC.num("policy.separation_buffer_m")
TIMES_PER_CHAIN = 40


def base(r_comm=None, **over) -> fm.ChainInputs:
    inp = fm.inputs_from_scenario(SC, MANIFEST, EP.r_comm_m if r_comm is None else r_comm, EP.r_safe_m,
                                  EP.t_max_battery_s)
    return replace(inp, **over)


def turned(inp: fm.ChainInputs, quarter_turns: int, mirror: bool) -> fm.ChainInputs:
    """The same world rotated by quarter turns about the origin and optionally mirrored in x."""
    def pt(p):
        x, y = (-p[0], p[1]) if mirror else (p[0], p[1])
        for _ in range(quarter_turns % 4):
            x, y = -y, x
        return (x, y)
    x0, x1, y0, y1 = inp.extent
    cs = [pt(c) for c in ((x0, y0), (x1, y1))]
    extent = (min(c[0] for c in cs), max(c[0] for c in cs), min(c[1] for c in cs), max(c[1] for c in cs))
    return replace(inp, extent=extent, gcs_xy=pt(inp.gcs_xy), pads_xy=tuple(pt(p) for p in inp.pads_xy))


def random_inputs(rng: random.Random) -> fm.ChainInputs:
    """Evaluator-style changes (S22, S26): the three live parameters, the fleet, and the apron times."""
    inp = base(r_comm=rng.uniform(0.3 * CEILING, CEILING),
               r_safe_m=rng.uniform(0.5 * EP.r_safe_m, 1.25 * EP.r_safe_m),
               t_max_s=rng.uniform(0.4, 1.25) * EP.t_max_battery_s,
               fleet=rng.randint(4, len(MANIFEST.vehicles)),
               landing_budget_s=rng.uniform(25.0, 115.0),          # 115 s: the worst landing measured (W2.1)
               takeoff_cycle_s=rng.uniform(15.0, 30.0))
    inp = replace(inp, pads_xy=inp.pads_xy[:inp.fleet])
    return turned(inp, rng.randrange(4), rng.random() < 0.5)


def cases(n: int, seed: int = 2026):
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        inp = random_inputs(rng)
        out.append((inp, fm.design(inp)))
    return out


CASES = cases(120)
FEASIBLE = [(inp, ch) for inp, ch in CASES if ch.feasible]


def pairwise_min(pts) -> float:
    a = np.array(pts)
    if len(a) < 2:
        return math.inf
    d = np.linalg.norm(a[:, None, :] - a[None, :, :], axis=-1)
    d[np.diag_indices(len(a))] = np.inf
    return float(d.min())


def hops(pts) -> list[float]:
    return [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]


def random_w(rng, ch):
    return rng.uniform(ch.w_lo, ch.w_hi)


# ------------------------------------------------------------------ the sample is worth testing
def test_the_random_sample_exercises_both_outcomes():
    assert len(FEASIBLE) >= 60, "too few feasible chains to test the properties"
    assert any(not ch.feasible for _, ch in CASES), "no infeasible case: the 'say so' path is untested"
    assert any(ch.n_search < ch.n_search_full for _, ch in FEASIBLE), "no shortened line in the sample"
    assert any(ch.n_search == ch.n_search_full for _, ch in FEASIBLE), "no full line in the sample"
    assert any(ch.arm_hops >= 2 for _, ch in FEASIBLE)
    for _, ch in CASES:
        if not ch.feasible:
            assert ch.reason, "an infeasible configuration must say why (S32)"


def test_organisers_world_has_a_line_at_every_range_up_to_the_ceiling():
    """Head-start defect 1: at R_COMM 100 the old single-elbow arm 'could not fold short enough'."""
    step = (CEILING - EP.r_comm_m) / 10.0
    for k in range(11):
        ch = fm.design(base(r_comm=EP.r_comm_m + k * step))
        assert ch.feasible, (EP.r_comm_m + k * step, ch.reason)
        assert ch.arm_hops >= 2 and ch.min_pair_step_m >= base().min_sep_m


# ------------------------------------------------------------------ gate item 1: spacing at every time
def test_neighbours_within_radio_spacing_and_every_pair_separated_at_all_times():
    rng = random.Random(1)
    for inp, ch in FEASIBLE:
        for _ in range(TIMES_PER_CHAIN):
            t = rng.uniform(0.0, 4.0 * EP.t_max_battery_s)
            w, _rate = fm.sweep_w(ch, inp, t)
            pts = fm.slots_at(ch, w)
            assert len(pts) == ch.n_slots
            chain = [inp.gcs_xy] + pts
            assert max(hops(chain)) <= inp.hop_m + 1e-6, "a hop exceeds relay_spacing_fraction x R_COMM"
            assert pairwise_min(pts) >= inp.min_sep_m - GRID_TOL_M, "two slots closer than R_SAFE + buffer"


def test_slot_position_depends_only_on_slot_time_and_inputs():
    rng = random.Random(2)
    for inp, ch in FEASIBLE[:20]:
        again = fm.design(inp)
        assert again == ch
        t = rng.uniform(0.0, EP.t_max_battery_s)
        for slot in range(1, ch.n_slots + 1):
            p, v = fm.slot_state(ch, inp, slot, t)
            assert p == fm.slot_state(again, inp, slot, t)[0]
            assert p == fm.slots_at(ch, fm.sweep_w(ch, inp, t)[0])[slot - 1]
            assert math.hypot(*v) <= inp.v_max_mps + 1e-6, "a slot moves faster than the vehicle can"


def test_search_slots_sweep_together_at_the_search_speed_between_the_inset_edges():
    rng = random.Random(3)
    for inp, ch in FEASIBLE[:30]:
        _axis, _sign, _u, _width, _gap, w_min, w_max = fm._frame(inp)
        assert ch.w_lo == pytest.approx(w_min + inp.footprint_along_m / 2.0)
        assert ch.w_hi == pytest.approx(w_max - inp.footprint_along_m / 2.0)
        ws = [fm.sweep_w(ch, inp, 0.25 * k)[0] for k in range(int(8 * ch.pass_s) + 8)]
        assert min(ws) == pytest.approx(ch.w_lo, abs=2.0) and max(ws) == pytest.approx(ch.w_hi, abs=2.0)
        t = rng.uniform(0.0, 10.0 * ch.pass_s)
        w, rate = fm.sweep_w(ch, inp, t)
        v = fm.sweep_speed(ch, inp)            # a split chain may sweep slower than the policy's speed (07 D133)
        assert v <= inp.search_speed_mps + 1e-9 and (ch.split or v == inp.search_speed_mps)
        assert ch.w_lo - 1e-9 <= w <= ch.w_hi + 1e-9 and abs(rate) <= v + 1e-9
        a = fm.sweep_accel(ch, inp)
        ramp = v ** 2 / (2.0 * a)
        if t > v / a and ch.w_lo + ramp + 1e-6 < w < ch.w_hi - ramp - 1e-6:
            assert abs(rate) == pytest.approx(v)    # at the sweep speed between the turns
        coords = {round(p[1 - ch.axis], 6) for q, p in enumerate(fm.slots_at(ch, w), start=1) if not fm.is_link(ch, w, q)}
        assert coords == {round(w, 6)}, "search slots are not abreast on one line"


def test_the_analysers_own_grid_is_the_curve_the_drones_are_given():
    """`design` checks arrays (`_grid`); agents call `slot_point`. They must be the same chain."""
    rng = random.Random(12)
    for inp, ch in FEASIBLE[:40]:
        ws = np.array([random_w(rng, ch) for _ in range(5)])
        fracs = np.array([0.0] + [rng.random() for _ in range(3)])
        grid = fm._grid(ch, ws, fracs)
        assert grid.shape == (len(ws), len(fracs), ch.n_slots, 2)
        for a, w in enumerate(ws):
            assert np.allclose(grid[a, 0], np.array(fm.slots_at(ch, float(w))), atol=1e-6)
            for b, f in enumerate(fracs):
                assert np.allclose(grid[a, b, :-1], np.array(fm.step_points(ch, float(w), float(f))), atol=1e-6)


# ------------------------------------------------------------------ gate item 1: geofence
def test_every_slot_stays_inside_the_geofence():
    rng = random.Random(4)
    for inp, ch in FEASIBLE:
        x0, x1, y0, y1 = inp.fence
        for _ in range(TIMES_PER_CHAIN):
            w = random_w(rng, ch)
            for x, y in fm.slots_at(ch, w) + fm.step_points(ch, w, rng.random()):
                assert x0 - 1e-6 <= x <= x1 + 1e-6 and y0 - 1e-6 <= y <= y1 + 1e-6


def test_chain_fence_lies_inside_the_safety_layers_fence():
    """`ChainInputs.fence` is the one `design` checks; the SafetyLayer enforces `Airspace.fence_box`."""
    for r in (EP.r_comm_m, CEILING):
        inp = base(r_comm=r)
        air = Airspace.derive(MANIFEST, inp.r_safe_m, inp.buffer_m, SC.num("world.gcs.pads.spacing_m"))
        a, b, c, d = air.fence_box()
        x0, x1, y0, y1 = inp.fence
        assert a <= x0 and x1 <= b and c <= y0 and y1 <= d
        ch = fm.design(inp)
        for k in range(200):
            w = ch.w_lo + (ch.w_hi - ch.w_lo) * k / 199.0
            assert all(air.in_fence(x, y) for x, y in fm.slots_at(ch, w))


def test_slots_keep_clear_of_every_pad():
    """A drone climbing out of a pad passes the search layer: no slot may be within R_SAFE + buffer."""
    rng = random.Random(5)
    for inp, ch in FEASIBLE:
        for _ in range(TIMES_PER_CHAIN // 2):
            w = random_w(rng, ch)
            for p in fm.slots_at(ch, w) + fm.step_points(ch, w, rng.random()):
                assert min(math.dist(p, pad) for pad in inp.pads_xy) >= inp.min_sep_m - GRID_TOL_M


# ------------------------------------------------------------------ gate item 1: coverage
def covered_by_scan(inp, ch, width, n=4000) -> float:
    half = inp.footprint_across_m / 2.0
    hit = sum(1 for k in range(n) if any(abs((k + 0.5) * width / n - u) <= half for u in ch.search_u))
    return hit / n


def covered_area_by_scan(inp, ch, width, n=1000) -> float:
    """A split chain (07 D133): each row of the sweep is the width share under the line's slots there."""
    half = inp.footprint_across_m / 2.0
    cells = (np.arange(n) + 0.5) * width / n
    rows = []
    for w in fm._sweep_samples(ch):
        us = np.array([ch.sign * (p[ch.axis] - ch.u_near) for q, p in enumerate(fm.slots_at(ch, w), start=1)
                       if not fm.is_link(ch, w, q)])
        rows.append(float((np.abs(cells[:, None] - us[None, :]) <= half).any(axis=1).mean()) if len(us) else 0.0)
    return float(np.mean(rows))


def test_search_footprints_cover_the_width_or_the_stated_share():
    for inp, ch in FEASIBLE:
        width = fm._frame(inp)[3]
        if ch.split:
            scan = covered_area_by_scan(inp, ch, width)
            assert ch.covered_fraction == pytest.approx(scan, abs=2e-3), "covered share is not what the footprints cover"
            assert ch.covered_fraction >= fm._design_classic(inp).covered_fraction + fm.SPLIT_GAIN_MIN
            if ch.covered_fraction < 1.0 - 1e-9:
                assert ch.reason in ("fleet", "apron", "step") or ch.reason.startswith("battery"), ch.reason
            continue
        scan = covered_by_scan(inp, ch, width)
        assert ch.covered_fraction == pytest.approx(scan, abs=2e-3), "covered share is not what the footprints cover"
        gaps = [b - a for a, b in zip(ch.search_u, ch.search_u[1:])]
        assert all(g <= inp.footprint_across_m * (1.0 - inp.lane_overlap) + 1e-6 for g in gaps), "footprints leave a gap"
        if ch.n_search == ch.n_search_full:
            assert scan == 1.0 and ch.reason == ""
        else:
            assert ch.reason in ("fleet", "apron", "step") or ch.reason.startswith("battery"), ch.reason
            assert ch.covered_fraction < 1.0


def test_the_line_is_never_shorter_than_it_has_to_be():
    """One more search slot than the analyser gives must break the battery, the apron or the fleet."""
    for inp, ch in FEASIBLE:
        if ch.split:
            # one slot more: beyond today's line it cannot fit (its far end flies farther home on the same apron,
            # 07 D133); within it, that split chain cannot be sized even at the slowest sweep
            classic = fm._design_classic(inp)
            assert ch.n_slots <= classic.n_slots
            if ch.n_slots < classic.n_slots:
                lane = inp.footprint_across_m * (1.0 - inp.lane_overlap)
                more = fm._geometry_split(inp, ch.n_slots + 1, classic.n_search_full, min(inp.hop_m, lane), lane / 2.0)
                slow = min(fm.SPLIT_SWEEP_FRACTIONS)
                for g in ([] if isinstance(more, str) else more[:fm.SPLIT_TRIES]):
                    if fm.entry_point(g, inp) is None:
                        continue
                    g = replace(g, sweep_mps=inp.search_speed_mps * slow, max_slot_speed_mps=g.max_slot_speed_mps * slow)
                    assert isinstance(fm._sizing(inp, g), str)
            continue
        if ch.n_search == ch.n_search_full:
            continue
        lane = inp.footprint_across_m * (1.0 - inp.lane_overlap)
        longer = replace(ch, n_search=ch.n_search + 1,
                         search_u=ch.search_u + (ch.search_u[-1] + min(inp.hop_m, lane),))
        assert isinstance(fm._sizing(inp, longer), str)


# ------------------------------------------------------------------ gate item 1: a step in motion
def test_a_step_keeps_spacing_and_separation_while_drones_are_in_motion():
    rng = random.Random(6)
    for inp, ch in FEASIBLE:
        for _ in range(TIMES_PER_CHAIN):
            w, f = random_w(rng, ch), rng.random()
            moving = fm.step_points(ch, w, f)
            assert len(moving) == ch.n_slots - 1
            if len(moving) > 1:
                assert max(hops(moving)) <= inp.hop_m + 1e-6, "a hop exceeds the radio spacing during a step"
                assert pairwise_min(moving) >= inp.min_sep_m - GRID_TOL_M, "two drones too close during a step"


def test_a_step_starts_and_ends_on_slots_and_moves_outward_only():
    rng = random.Random(7)
    for inp, ch in FEASIBLE[:40]:
        w = random_w(rng, ch)
        slots = fm.slots_at(ch, w)
        for got, want in zip(fm.step_points(ch, w, 0.0), slots[:-1]):
            assert got == pytest.approx(want, abs=1e-6)
        for got, want in zip(fm.step_points(ch, w, 1.0), slots[1:]):
            assert got == pytest.approx(want, abs=1e-6)
        fs = [k / 10.0 for k in range(11)]
        for i in range(1, ch.n_slots):                       # distance still to go never grows: no drone turns back
            togo = [math.dist(fm.slot_point(ch, w, i + f), slots[i]) for f in fs]
            if i > ch.n_link or ch.arm_hops < 2:             # straight stretch: strictly along the segment
                assert all(a >= b - 1e-6 for a, b in zip(togo, togo[1:]))
            path = sum(math.dist(fm.slot_point(ch, w, i + a), fm.slot_point(ch, w, i + b)) for a, b in zip(fs, fs[1:]))
            assert path <= inp.hop_m + 1e-6, "a step is longer than one radio spacing"


def test_a_step_stays_safe_while_the_line_keeps_sweeping():
    """A step takes several seconds and the line moves meanwhile: sample (time, fraction) pairs along one step."""
    rng = random.Random(8)
    for inp, ch in FEASIBLE[:40]:
        t0 = rng.uniform(0.0, 6.0 * ch.pass_s)
        duration = 2.0 * inp.hop_m / inp.v_max_mps
        for k in range(21):
            f = k / 20.0
            w = fm.sweep_w(ch, inp, t0 + f * duration)[0]
            assert pairwise_min(fm.step_points(ch, w, f)) >= inp.min_sep_m - GRID_TOL_M


# ------------------------------------------------------------------ gate item 1: the battery limit
def apron_timeline(inp, ch, cycles=3):
    """Every take-off and landing window of `cycles` rotations of the fleet, on the step clock, as
    the module's docstring defines them. Returns (windows, per-drone flights). A launch is
    `ch.takeoff_s` before its step and holds the apron for `ch.apron_hold_s` (B02 fifth session: the
    autopilot's arm-to-air time, 07 D106; before, both were `takeoff_cycle_s`)."""
    n, per, size = ch.n_slots, ch.period_s, ch.fleet_needed
    pads = ch.launch_order if ch.apron_mode == "overlap" else tuple(range(size))
    takeoffs, landings, flights = [], [], {}
    for j in range(cycles * size):
        pad = pads[j % size]
        up = (j * per - ch.takeoff_s, j * per - ch.takeoff_s + ch.apron_hold_s)
        down_start = (j + n) * per + ch.landing_start_s
        down = (down_start, down_start + inp.landing_budget_s)
        takeoffs.append((up, pad))
        landings.append((down, pad))
        flights.setdefault(pad, []).append((up[0], down[1], (j + n) * per))
    return takeoffs, landings, flights


def overlaps(a, b, eps=1e-6) -> bool:
    return a[0] < b[1] - eps and b[0] < a[1] - eps


def test_rotation_never_plans_a_sortie_above_the_battery_limit():
    for inp, ch in FEASIBLE:
        assert ch.period_s > 0 and ch.fleet_needed <= inp.fleet
        _ups, _downs, flights = apron_timeline(inp, ch)
        for pad, legs in flights.items():
            for up, down, left in legs:
                assert down - up == pytest.approx(ch.sortie_s)
                assert down - up <= inp.t_max_s - inp.landing_reserve_s + 1e-6, "planned sortie above T_MAX_BATTERY"
                assert left + ch.time_home_s <= down - inp.landing_budget_s + 1e-6, "lands before it can be home"
            for (_u0, d0, _l0), (u1, _d1, _l1) in zip(legs, legs[1:]):
                assert u1 >= d0 + inp.swap_s - 1e-6, "relaunched before the battery swap is done"


def test_time_home_is_the_longest_real_flight_from_the_last_slot():
    rng = random.Random(9)
    for inp, ch in FEASIBLE[:40]:
        for _ in range(20):
            last = fm.slots_at(ch, random_w(rng, ch))[-1]
            for pad in inp.pads_xy:
                fly = math.dist(last, pad) / inp.v_max_mps + inp.min_sep_m / inp.climb_max_mps
                assert fly <= ch.time_home_s + 1e-6


def test_the_apron_never_has_two_movements_it_cannot_hold_at_once():
    seen = set()
    for inp, ch in FEASIBLE:
        seen.add(ch.apron_mode)
        ups, downs, _ = apron_timeline(inp, ch)
        matrix = fm.overlap_matrix(ch, inp)
        ups_w, downs_w = [u for u, _ in ups], [d for d, _ in downs]
        assert not any(overlaps(a, b) for a, b in zip(ups_w, ups_w[1:])), "two take-offs at once"
        assert not any(overlaps(a, b) for a, b in zip(downs_w, downs_w[1:])), "two landings at once"
        for up, a in ups:
            for down, b in downs:
                if overlaps(up, down):
                    assert ch.apron_mode == "overlap", "sequential apron with a take-off during a landing"
                    assert matrix[a][b], f"take-off from pad {a} during a landing on pad {b}: too close"
    assert "sequential" in seen


def test_overlap_needs_the_landers_pad_clear_of_the_whole_departure_track():
    inp = base()
    ch = fm.design(inp)
    matrix = fm.overlap_matrix(ch, inp)
    sep = inp.min_sep_m
    for a in range(len(inp.pads_xy)):
        track = fm.departure_track(ch, inp, a)
        assert track[0] == pytest.approx(inp.pads_xy[a]) and track[-1] == pytest.approx(ch.gate_xy)
        dense = [(p[0] + (q[0] - p[0]) * k / 200.0, p[1] + (q[1] - p[1]) * k / 200.0)
                 for p, q in zip(track, track[1:]) for k in range(201)]
        for b in range(len(inp.pads_xy)):
            closest = min(math.dist(inp.pads_xy[b], d) for d in dense)
            if matrix[a][b]:
                assert a != b and closest >= sep - 1e-6
            elif a != b:
                assert closest < sep + 0.2
    # the organisers' apron (S2, S47: 4 x 6 pads, 6 m apart) is too compact for a whole rotation to overlap
    assert ch.overlap_pads < len(inp.pads_xy)


def two_apron_inputs(**over) -> fm.ChainInputs:
    """A made-up apron in two groups, one each side of the mast, far enough apart to overlap."""
    inp = base(r_comm=CEILING)
    gx, gy = inp.gcs_xy
    off = 2.0 * inp.min_sep_m
    pads = tuple((gx - 6.0 * (k // 2), gy + (off if k % 2 else -off) + (3.0 if (k // 2) % 2 else -3.0))
                 for k in range(len(inp.pads_xy)))
    return replace(inp, pads_xy=pads, **over)


def test_overlap_on_far_apart_pads_holds_a_line_the_sequential_apron_cannot():
    slow = dict(landing_budget_s=60.0, takeoff_cycle_s=25.0)
    compact, split = fm.design(base(r_comm=CEILING, **slow)), fm.design(two_apron_inputs(**slow))
    assert compact.apron_mode == "sequential" and compact.reason == "apron"
    assert split.apron_mode == "overlap" and split.n_slots > compact.n_slots
    assert split.period_s < slow["landing_budget_s"] + slow["takeoff_cycle_s"]
    assert split.period_s >= max(slow.values()) - 1e-6
    inp = two_apron_inputs(**slow)
    order, matrix = split.launch_order, fm.overlap_matrix(split, inp)
    assert len(order) == split.fleet_needed == len(set(order))
    ups, downs, flights = apron_timeline(inp, split, cycles=4)
    hits = 0
    for up, a in ups:
        for down, b in downs:
            if overlaps(up, down):
                hits += 1
                assert matrix[a][b]
    assert hits > 0
    for legs in flights.values():
        for (_u0, d0, _l0), (u1, _d1, _l1) in zip(legs, legs[1:]):
            assert u1 >= d0 + inp.swap_s - 1e-6


def test_launch_order_search_is_sound():
    rng = random.Random(10)
    for _ in range(200):
        n = rng.randint(3, 9)
        m = [[a != b and rng.random() < 0.55 for b in range(n)] for a in range(n)]
        size, lag = rng.randint(2, n), rng.randint(1, 12)
        order = fm._launch_order(m, list(range(n)), size, lag)
        if order is not None:
            assert len(set(order)) == size
            assert all(m[order[j]][order[(j - lag) % size]] for j in range(size))
        elif lag % size and size <= 6:                       # small enough to try every order
            import itertools
            assert not any(all(m[p[j]][p[(j - lag) % size]] for j in range(size))
                           for c in itertools.combinations(range(n), size) for p in itertools.permutations(c))


# ------------------------------------------------------------------ sizing behaves like a physical thing
def test_period_is_the_longest_that_fits_and_respects_the_apron():
    for inp, ch in FEASIBLE:
        assert ch.apron_hold_s >= inp.takeoff_cycle_s - 1e-6 and ch.takeoff_s >= ch.apron_hold_s - 1e-6
        both = inp.landing_budget_s + ch.apron_hold_s
        if ch.apron_mode == "sequential":
            assert ch.period_s >= both - 1e-6
        else:
            assert max(inp.landing_budget_s, ch.apron_hold_s) - 1e-6 <= ch.period_s
        assert ch.landing_start_s >= ch.time_home_s - 1e-6
        lead = ch.takeoff_s - ch.apron_hold_s           # the apron frees this long before a step
        phase = (ch.landing_start_s + lead) % ch.period_s
        phase = 0.0 if ch.period_s - phase < 1e-6 else phase
        room = ch.period_s - inp.landing_budget_s - (ch.apron_hold_s if ch.apron_mode == "sequential" else 0.0)
        assert phase <= room + 1e-6, "a landing runs into the next take-off"


def test_a_faster_apron_a_bigger_fleet_or_a_longer_battery_never_shortens_the_line():
    rng = random.Random(11)
    for inp, ch in FEASIBLE[:40]:
        for better in (replace(inp, landing_budget_s=inp.landing_budget_s * rng.uniform(0.5, 0.95)),
                       replace(inp, takeoff_cycle_s=inp.takeoff_cycle_s * rng.uniform(0.5, 0.95)),
                       replace(inp, t_max_s=inp.t_max_s * rng.uniform(1.05, 1.5)),
                       replace(inp, swap_s=inp.swap_s * rng.uniform(0.3, 0.9))):
            got = fm.design(better)
            assert got.feasible
            if ch.split or got.split:     # the line's length then changes with the sweep: compare the share covered
                assert got.covered_fraction >= ch.covered_fraction - 1e-3
            else:
                assert got.n_search >= ch.n_search


def test_turning_or_mirroring_the_world_changes_nothing_but_the_frame():
    for r in (EP.r_comm_m, 0.5 * (EP.r_comm_m + CEILING), CEILING):
        ref_inp = base(r_comm=r)
        ref = fm.design(ref_inp)
        for q in range(4):
            for mirror in (False, True):
                inp = turned(ref_inp, q, mirror)
                ch = fm.design(inp)
                assert (ch.n_link, ch.n_search, ch.fleet_needed, ch.apron_mode) == \
                       (ref.n_link, ref.n_search, ref.fleet_needed, ref.apron_mode)
                assert ch.period_s == pytest.approx(ref.period_s) and ch.min_pair_m == pytest.approx(ref.min_pair_m, abs=1e-6)
                a = np.array(fm.slots_at(ref, ref.w_start))
                b = np.array(fm.slots_at(ch, ch.w_start))
                da = np.linalg.norm(a[:, None] - a[None], axis=-1)
                db = np.linalg.norm(b[:, None] - b[None], axis=-1)
                assert np.allclose(da, db, atol=1e-6), "the formation changed shape when the world was turned"


def test_infeasible_configurations_say_why():
    tiny = fm.design(base(r_comm=0.2 * CEILING))
    assert not tiny.feasible and "R_SAFE + buffer" in tiny.reason
    b = base()          # no time on station at all, whatever the scenario's apron values (120 s was enough at a 45 s landing)
    flat = fm.design(base(t_max_s=b.takeoff_cycle_s + b.landing_budget_s + b.landing_reserve_s))
    assert not flat.feasible and flat.reason.startswith("battery")
    wide = fm.design(base(r_safe_m=3.0 * EP.r_safe_m))
    assert not wide.feasible and wide.reason
    assert fm.slots_at(tiny, 0.0) == [] and fm.step_points(tiny, 0.0, 0.5) == []


def test_nothing_about_the_organisers_world_is_typed_into_the_module():
    """A different area, mast and pad grid must work through the same functions (docs/04)."""
    inp = base(r_comm=CEILING)
    other = replace(inp, extent=(120.0, 920.0, -80.0, 420.0), gcs_xy=(20.0, 170.0),
                    pads_xy=tuple((20.0 - 8.0 * (k % 3), 150.0 + 8.0 * (k // 3)) for k in range(12)), fleet=12)
    ch = fm.design(other)
    assert ch.feasible, ch.reason
    assert ch.axis == 0 and ch.sign == 1.0 and ch.u_near == 120.0
    assert ch.n_search_full > fm.design(inp).n_search_full            # a wider area needs more search slots
    for k in range(50):
        w = ch.w_lo + (ch.w_hi - ch.w_lo) * k / 49.0
        pts = fm.slots_at(ch, w)
        assert max(hops([other.gcs_xy] + pts)) <= other.hop_m + 1e-6
        assert pairwise_min(pts) >= other.min_sep_m - GRID_TOL_M


# ---------------------------------------------------------------------------------------- entry and step timing
# brief B02 fourth session, step 2 (07 D92): the entrant's waiting point and the durations of a step
# flown on the clock. Fewer configurations than above: `entry_point` searches a grid (about 1-3 s).
ENTRY_CASES = [(base(r_comm=rc), q, m) for rc in (50.0, 75.0, 100.0) for q, m in ((0, False), (1, True))]


@pytest.fixture(scope="module", params=range(len(ENTRY_CASES)))
def entry_case(request):
    inp0, q, m = ENTRY_CASES[request.param]
    inp = turned(inp0, q, m)
    ch = fm.design(inp)
    assert ch.feasible, ch.reason
    tm = fm.step_timing(ch, inp)
    assert tm.ok, tm.reason
    return inp, ch, tm


def _seg_min(pts, a, b) -> float:
    return min(fm._seg_dist(p, a, b) for p in pts)


def test_entry_point_is_clear_of_pads_slots_and_steps_between_the_analysers_samples(entry_case):
    inp, ch, tm = entry_case
    rng = random.Random(7)
    sep = inp.min_sep_m
    w_pt = tm.entry_xy
    assert min(math.dist(w_pt, p) for p in inp.pads_xy) >= sep
    x0, x1, y0, y1 = inp.fence
    assert x0 <= w_pt[0] <= x1 and y0 <= w_pt[1] <= y1
    for _ in range(TIMES_PER_CHAIN):
        w = random_w(rng, ch)
        f = rng.random()
        rest = fm.slots_at(ch, w)
        moving = fm.step_points(ch, w, f)
        assert min(math.dist(w_pt, p) for p in rest + moving) >= sep - GRID_TOL_M
        # on to the gate (slots 2 .. n at rest) and in from every pad (every slot, at rest or stepping)
        assert _seg_min(rest[1:], w_pt, ch.gate_xy) >= sep - GRID_TOL_M
        for pad in inp.pads_xy:
            assert _seg_min(rest + moving, pad, w_pt) >= sep - GRID_TOL_M
    assert _seg_min(inp.pads_xy, w_pt, ch.gate_xy) >= sep


def test_a_slide_never_needs_more_than_the_vehicles_top_speed(entry_case):
    inp, ch, tm = entry_case
    rng = random.Random(8)
    dt = 0.05
    for _ in range(TIMES_PER_CHAIN):
        t = rng.uniform(0.0, 4.0 * ch.pass_s)
        rate = fm.SLIDE_PEAK / tm.slide_s                  # the smoothstep's peak rate, in slots per second
        f = rng.uniform(0.0, 1.0 - dt * rate)
        k = rng.randint(1, ch.n_slots - 1)
        a = fm.slot_state(ch, inp, k + f, t)[0]
        b = fm.slot_state(ch, inp, k + f + dt * rate, t + dt)[0]
        assert math.dist(a, b) / dt <= inp.v_max_mps * (1 + 1e-6)


def test_a_step_and_an_entry_fit_inside_every_period(entry_case):
    inp, ch, tm = entry_case
    a = inp.a_max_mps2
    # the vertical part: the autopilot's arm-to-air time (07 D106), then our climb from its hand-off height
    up = inp.arm_to_air_s + fm.leg_time(inp.search_agl_m - inp.takeoff_handoff_m, inp.climb_max_mps, a)
    assert inp.arm_to_air_s > 0.0, "the organisers' world flies ArduCopter's take-off (scenario vehicle.takeoff)"
    assert fm.takeoff_vertical_s(inp) == pytest.approx(up)
    assert tm.climb_s == pytest.approx(fm.leg_time(inp.min_sep_m, inp.climb_max_mps, a))
    assert tm.step_s == pytest.approx(tm.climb_s + tm.slide_s + tm.enter_s + tm.takeoff_s - up)
    assert tm.step_s <= ch.period_s + fm.TOL_M
    # the fill (07 D116): no phase 1, the sweep held, so a slide at the vehicle's limits; one slide ends before
    # the next begins, the next entrant leaves its pad's column once this one is at the gate, one take-off
    # clears the apron before the next
    assert 0.0 < tm.fill_slide_s <= tm.slide_s and 0.0 <= tm.fill_lead_s <= tm.fill_slide_s
    assert tm.fill_period_s == pytest.approx(max(tm.fill_slide_s, tm.fill_slide_s - tm.fill_lead_s + tm.enter_s
                                                 + tm.takeoff_s - up, fm.takeoff_apron_s(inp, tm.entry_xy)))
    assert tm.fill_period_s <= tm.step_s + fm.TOL_M
    assert tm.takeoff_s >= fm.takeoff_apron_s(inp, tm.entry_xy) >= inp.takeoff_cycle_s
    assert tm.takeoff_s == pytest.approx(ch.takeoff_s)
    out = max(fm.leg_time(math.dist(p, tm.entry_xy), inp.v_max_mps, a) for p in inp.pads_xy)
    assert tm.takeoff_s >= up + out - 1e-9


def test_the_analyser_never_returns_a_line_its_step_timing_rejects():
    """B08 review finding (a): `design` returned lines `step_timing` rejected (10 min battery with
    12-18 drones at R_COMM 100; landing 34 s with take-off 19 s at 50). The step time is a floor on
    the rotation period now (brief B02 fifth session)."""
    for inp, ch in FEASIBLE[:30]:
        tm = fm.step_timing(ch, inp)
        assert tm.ok, tm.reason
        assert ch.takeoff_s == pytest.approx(tm.takeoff_s)
    for r in (50.0, 75.0, 100.0):
        for over in (dict(t_max_s=600.0, fleet=12, pads_xy=base().pads_xy[:12]),
                     dict(t_max_s=600.0, fleet=18, pads_xy=base().pads_xy[:18]),
                     dict(landing_budget_s=34.0), dict(landing_budget_s=34.0, takeoff_cycle_s=26.0)):
            inp = base(r_comm=r, **over)
            ch = fm.design(inp)
            if ch.feasible:
                tm = fm.step_timing(ch, inp)
                assert tm.ok, (r, over, tm.reason)


def test_a_take_off_holds_the_apron_until_it_is_clear_of_every_pad(entry_case):
    """07 D62: a take-off is finished when the drone is R_SAFE + buffer clear of the apron. Along the
    schedule's own take-off (`conveyor.Schedule.where` flies these legs), no drone is within a
    separation of another pad after `apron_hold_s` from its launch."""
    inp, ch, tm = entry_case
    a, w = inp.a_max_mps2, tm.entry_xy
    up = fm.takeoff_vertical_s(inp)
    for p in inp.pads_xy:
        d = math.dist(p, w)
        for i in range(200):
            t = ch.apron_hold_s + i * 0.1
            k = fm.leg_pos(d, inp.v_max_mps, a, t - up) / d
            x = (p[0] + k * (w[0] - p[0]), p[1] + k * (w[1] - p[1]))
            assert min(math.dist(x, q) for q in inp.pads_xy) >= inp.min_sep_m - 0.2, (p, t)


def test_a_leg_is_flown_within_the_speed_and_acceleration_limits():
    rng = random.Random(9)
    for _ in range(300):
        d, v, a = rng.uniform(0.0, 300.0), rng.uniform(0.5, 12.0), rng.choice([rng.uniform(0.3, 5.0), math.inf])
        T = fm.leg_time(d, v, a)
        assert fm.leg_pos(d, v, a, 0.0) == 0.0 and fm.leg_pos(d, v, a, T + 1.0) == pytest.approx(d)
        dt = T / 400 if T > 0 else 1.0
        prev, pv = 0.0, 0.0
        for i in range(1, 401):
            x = fm.leg_pos(d, v, a, i * dt)
            sp = (x - prev) / dt
            assert x >= prev - 1e-9 and sp <= v * (1 + 1e-6) + 1e-9
            if math.isfinite(a) and i > 1:
                assert abs(sp - pv) / dt <= a * 1.05 + 1e-6
            prev, pv = x, sp


def test_entrant_hears_the_drone_leaving_the_gate_before_it_passes_radio_range_of_the_mast():
    """Brief B02, entry: the entrant must be in radio range of the drone sliding out of slot 1
    whenever that drone is farther than R_COMM from the mast, so the chain to the mast is not cut by
    the step. Holds at R_COMM 100 (the kill criterion's range). At 75 and 50 no waiting point clear
    of the pads and slots satisfies it (searched on the same grid, 2026-11-17, 07 D92): the link to
    the mast drops for part of every entry there, a connectivity cost reported in the brief."""
    inp = base(r_comm=100.0)
    ch = fm.design(inp)
    tm = fm.step_timing(ch, inp)
    for w in np.linspace(ch.w_lo, ch.w_hi, 61):
        for f in np.linspace(0.0, 1.0, 41):
            p = fm.slot_point(ch, float(w), 1.0 + float(f))
            if math.dist(p, inp.gcs_xy) > inp.r_comm_m:
                assert math.dist(p, tm.entry_xy) <= inp.r_comm_m
    assert math.dist(tm.entry_xy, inp.gcs_xy) <= inp.r_comm_m


def test_a_fill_slide_stays_within_the_vehicles_speed_and_acceleration(entry_case):
    """07 D116: with the sweep held at w_start a fill slide is a smoothstep between standing slots; its
    peak speed and acceleration, sampled along every slot's path, are within v_max and a_max."""
    inp, ch, tm = entry_case
    T = tm.fill_slide_s
    dt = T / 400.0
    for k in range(1, ch.n_slots):
        pts = [fm.slot_point(ch, ch.w_start, k + fm.smoothstep(i * dt / T)) for i in range(401)]
        v = [math.dist(a, b) / dt for a, b in zip(pts, pts[1:])]
        assert max(v) <= inp.v_max_mps * (1 + 1e-6)
        acc = [abs(b - a) / dt for a, b in zip(v, v[1:])]
        assert max(acc) <= inp.a_max_mps2 * (1 + 1e-2)


def test_the_sweep_turns_and_starts_at_a_rate_every_slot_can_follow():
    """B02 step 6(b), 07 D120: the line slows to rest at each limit and starts from rest at `sweep_accel`, so
    no slot needs more than a_max / SLIDE_MARGIN from the sweep; its rate never jumps, and a pass takes
    `sweep_pass_s`."""
    rng = random.Random(21)
    for inp, ch in FEASIBLE[:30]:
        a = fm.sweep_accel(ch, inp)
        assert math.isfinite(a) and a * ch.max_slot_speed_mps / inp.search_speed_mps <= inp.a_max_mps2 / fm.SLIDE_MARGIN + 1e-9
        dt = 0.05
        assert fm.sweep_w(ch, inp, 0.0) == (pytest.approx(ch.w_start), pytest.approx(0.0))
        for _ in range(40):
            t = rng.uniform(0.0, 6.0 * ch.pass_s)
            (w0, r0), (w1, r1) = fm.sweep_w(ch, inp, t), fm.sweep_w(ch, inp, t + dt)
            assert abs(r1 - r0) <= a * dt + 1e-6, "the sweep's rate jumps"
            assert abs((w1 - w0) / dt - (r0 + r1) / 2.0) <= a * dt + 1e-6, "rate and position disagree"
        span = ch.w_hi - ch.w_lo
        near = [fm.sweep_w(ch, inp, k * 0.1) for k in range(1, int(4 * ch.pass_s / 0.1))]
        at_ends = [abs(r) for w, r in near if min(w - ch.w_lo, ch.w_hi - w) < 1e-3 * span + a * 0.01]
        assert at_ends and min(at_ends) <= a * 0.1 + 1e-9, "the line does not come to rest at a limit"
        assert ch.pass_s == pytest.approx(fm.sweep_pass_s(ch, inp)) and ch.pass_s >= span / inp.search_speed_mps


def test_the_analyser_names_what_holds_the_line():
    """Brief B02 seventh session, small item (a): the reason said "apron" where the step time binds
    (`eval_results/b02_review6_20261118/f6_limits.txt`). At R_COMM 50 today's line is held by the apron (a landing then
    a take-off's hold, 60.1 s a period); with a 15 s landing (and a 10 s take-off cycle) by the step, 55.7-59.5 s."""
    inp = base(r_comm=50.0)
    assert fm._design_classic(inp).reason == "apron"
    for over in (dict(landing_budget_s=15.0), dict(landing_budget_s=15.0, takeoff_cycle_s=10.0)):
        short = fm._design_classic(replace(inp, **over))
        assert short.n_search < short.n_search_full and short.reason == "step"
        # one more search slot does not fit
        longer = replace(short, n_search=short.n_search + 1,
                         search_u=short.search_u + (short.search_u[-1] + min(inp.hop_m, inp.footprint_across_m
                                                                              * (1.0 - inp.lane_overlap)),))
        assert isinstance(fm._sizing(replace(inp, **over), longer), str)

