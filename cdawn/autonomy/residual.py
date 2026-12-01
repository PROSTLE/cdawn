"""Brief B12 (07 D212): search the part of the mission area the conveyor line never passes over.

The line hangs off a relay chain that starts at the GCS. Where the chain cannot stretch across the area (R_COMM 50,
R_SAFE 25, T_MAX_BATTERY 15 min, ...) part of the area is never under any drone's camera, so a site there is never
found. This module finds that part from the line the drones fly and sends drones over it once, after the last site has
appeared and before the mission ends (the brief's option (c), flown as a checked route). Pure functions plus two thin
drivers: `Planner` (run by the GCS) and `fly` (run by the drone that holds an order).

The uncovered area (`uncovered`). From the chain of the schedule in force (`formation.design` / `design_start` for the
live parameters, so B11's stretched hops and start ranges included) and nothing else: a grid of cells over the
manifest's mission extent; a cell is covered if, at its own sweep coordinate (clamped to the sweep's limits), a
point of the chain (every slot and every point between two slots, `formation._points`: a split chain's line slides
along itself, and every airborne drone's camera decodes, relays included) is within half the camera footprint of it
(across the line along u, along the sweep along w). Recomputed whenever the schedule changes (a panel change of
R_COMM, R_SAFE or T_MAX_BATTERY replaces it). At R_COMM 100 it is empty and nothing here acts.

The path (`lanes`). Each connected patch of uncovered cells is swept by lanes along the sweep axis, one camera lane
(`footprint_across x (1 - lane_overlap)`) apart, laid from the area's far edge inward so that edge is under a lane;
a lane runs over the stretch of the patch beside it. Lanes of one patch are joined end to end at the search layer;
patches are joined through the cruise layer.

The route (`Excursion`). Like a bridge (07 D144) it waits over its pad and transits at the cruise layer, two
separations above the search layer, where no scheduled drone flies; it comes down to the search layer only over the
uncovered area, where no slot of the line ever is. It is taken only if, sampled every `bridge.CHECK_DT_S`, it stays one
separation from every scheduled drone (the apron as columns, `bridge._Traffic`) and from every other route the GCS
holds (bridges, switch-off landings, other excursions), it lands inside `T_MAX_BATTERY - landing_reserve` from its
launch, and it is down by the mission's end (a report counts only if it reaches the GCS before then, 02 §4). It
launches no earlier than lets it reach its first lane after the last site has appeared (`sites.timing.window_s`, S12),
so one pass sees every site there. Fair play (S17): only the chain, the manifest, the scenario and the schedule; no
site position, no ground truth. Never RTL.

Where that one sweep cannot fly every lane (the 1 km forest), the outer search flies in two waves (B15, `Planner._size_waves`):
every lane once from the start, by drones that are back on their pads in time (`_order_early`), and a late wave that flies
every lane it can after the last site has appeared (`_order_late`), the time before that spent over lanes nobody is left to
fly then. Lanes are flown at `lane_mps` (B15-1). A report needs no more than the mission's end; the landing may come after.

What it finds is reported as any find (07 D194: re-sent until its image is in at the GCS); out of range on the patch,
the drone carries it home and it is delivered as it comes back in range over the apron."""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import bridge as br
from . import formation as fm
from . import geofence

CELL_FRACTION = 0.25       # grid cell side as a fraction of the camera footprint along track (a resolution)
SLOT_SAMPLES = 4           # chain points sampled per slot for coverage (a resolution)
START_DT_S = 1.0           # launch and descent times tried this far apart (as bridge.START_DT_S)
PATCH_MIN_FRAMES = 0.5     # a patch smaller than this many camera frames is left out (a speck between two samples)
EARLY_KEY = 10_000         # 07 D223: part keys of the earlier rounds are EARLY_KEY x round + piece (the final round's are
#                            0, 1, ...); a book-keeping offset, not a world value
EMERGENCY_KEY = EARLY_KEY * EARLY_KEY   # an emergency dispatch's part keys are EMERGENCY_KEY + n (n = 0, 1, ...): above
#                            every final and earlier-round key; a book-keeping offset, not a world value


def last_drop(changes: tuple) -> tuple | None:
    """The last T_MAX_BATTERY drop among a schedule's changes, (kind, t_c, t_max_s, J, ...), or None. Not a geometry
    change, nor a skip (07 D205: ("skip", j, leaver), three long): read as a drop, a skip's missing J crashed the GCS
    (twin, R_COMM 50 seed 1, a pad drone switched off at 60 s and the gate link drone at 180 s: IndexError once the
    sweep was ordered; `eval_results/residual_skip_20261123/`)."""
    drops = [c for c in changes if c[0] not in ("geometry", "skip")]
    return drops[-1] if drops else None


# ------------------------------------------------------------------ the uncovered area
@dataclass(frozen=True)
class Area:
    """Uncovered cells in the line's frame: u along the line from the near edge, w along the sweep."""
    axis: int
    sign: float
    u_near: float
    width: float
    w_min: float
    w_max: float
    cu: tuple[float, ...]                    # cell centres along u
    cw: tuple[float, ...]                    # cell centres along w
    open: tuple[tuple[int, int], ...]        # (iu, iw) of the uncovered cells kept
    cell_m2: float
    left_out_m2: float = 0.0                 # specks below PATCH_MIN_FRAMES

    @property
    def area_m2(self) -> float:
        return len(self.open) * self.cell_m2

    def xy(self, u: float, w: float) -> tuple[float, float]:
        a = self.u_near + self.sign * u
        return (a, w) if self.axis == 0 else (w, a)


def uncovered(ch: fm.Chain, inp: fm.ChainInputs) -> Area:
    """The cells of the mission extent no camera footprint of the chain passes over in a full sweep."""
    axis, sign, u_near, width, _gap, w_min, w_max = fm._frame(inp)
    c = max(CELL_FRACTION * inp.footprint_along_m, 1e-3)
    nu, nw = max(1, math.ceil(width / c)), max(1, math.ceil((w_max - w_min) / c))
    cu = (np.arange(nu) + 0.5) * width / nu
    cw = w_min + (np.arange(nw) + 0.5) * (w_max - w_min) / nw
    hx, hw = inp.footprint_across_m / 2.0, inp.footprint_along_m / 2.0
    qs = np.arange(1.0, ch.n_slots + 1e-9, 1.0 / SLOT_SAMPLES)
    grid = np.zeros((nu, nw), bool)
    if ch.pivot:                                     # brief B14: the pivot line's footprints, cell by cell
        from . import pivot as pv
        U, W = np.meshgrid(cu, cw, indexing="ij")
        a = u_near + sign * U
        grid = ~pv.covered_xy(ch, inp, *((a, W) if axis == 0 else (W, a)))
    for j, w in enumerate(cw if not ch.pivot else ()):
        wc = min(max(float(w), ch.w_lo), ch.w_hi)
        pts = np.asarray(fm._points(ch, wc, list(qs)), float)
        pu = sign * (pts[:, axis] - u_near)
        pw = pts[:, 1 - axis]
        near_w = np.abs(pw - w) <= hw + 1e-9
        if not near_w.any():
            grid[:, j] = True
            continue
        du = np.abs(cu[:, None] - pu[None, near_w])
        grid[:, j] = ~(du <= hx + 1e-9).any(axis=1)
    cell_m2 = (width / nu) * ((w_max - w_min) / nw)
    keep, left = [], 0.0
    for comp in _components(grid):
        if len(comp) * cell_m2 < PATCH_MIN_FRAMES * inp.footprint_across_m * inp.footprint_along_m:
            left += len(comp) * cell_m2
            continue
        keep += comp
    return Area(axis, sign, u_near, width, float(w_min), float(w_max), tuple(float(x) for x in cu),
                tuple(float(x) for x in cw), tuple(sorted(keep)), cell_m2, left)


def _components(grid: np.ndarray) -> list[list[tuple[int, int]]]:
    seen = np.zeros_like(grid)
    out = []
    nu, nw = grid.shape
    for i in range(nu):
        for j in range(nw):
            if not grid[i, j] or seen[i, j]:
                continue
            stack, comp = [(i, j)], []
            seen[i, j] = True
            while stack:
                a, b = stack.pop()
                comp.append((a, b))
                for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    x, y = a + da, b + db
                    if 0 <= x < nu and 0 <= y < nw and grid[x, y] and not seen[x, y]:
                        seen[x, y] = True
                        stack.append((x, y))
            out.append(comp)
    return out


# ------------------------------------------------------------------ the lanes
def lanes(area: Area, ch: fm.Chain, inp: fm.ChainInputs) -> list[list[tuple[tuple[float, float], tuple[float, float]]]]:
    """Per patch, its lanes in flying order: [(start xy, end xy), ...] at the search layer. A lane covers the cells
    within half a lane of its line; it runs over each stretch of them (clamped to the sweep's limits, where the
    footprint reaches the area's edge). A stretch ends where the line's coverage cuts the lane for more than one camera
    frame (07 D225); where a lane has two stretches the patch splits in two, flown one after the other through the
    cruise layer (`_core`), so no lane crosses the line's own area on the search layer."""
    if not area.open:
        return []
    lane = inp.footprint_across_m * (1.0 - inp.lane_overlap)
    cells = set(area.open)
    grid = np.zeros((len(area.cu), len(area.cw)), bool)
    for i, j in cells:
        grid[i, j] = True
    # clamped to where the footprint reaches the area's edge (07 D222: not to the line's sweep limits, which with a
    # sweep band stop short of the area; with no band the two are the same)
    w_a, w_b = area.w_min + inp.footprint_along_m / 2.0, area.w_max - inp.footprint_along_m / 2.0
    if w_b < w_a:
        w_a, w_b = ch.w_lo, ch.w_hi
    gap = inp.footprint_along_m
    out = []
    for comp in _components(grid):
        us = [area.cu[i] for i, _ in comp]
        u_hi = min(area.width - lane / 2.0, max(us))
        strips, active = [], []                  # strips: [(u, a, b), ...] with one stretch per lane
        u = max(area.width - lane / 2.0, lane / 2.0)
        while u + lane / 2.0 >= min(us) - 1e-9 and u >= -lane:
            ws = sorted({area.cw[j] for i, j in comp if abs(area.cu[i] - u) <= lane / 2.0 + 1e-9})
            if not ws and u > u_hi + lane:
                u -= lane
                continue
            # 07 D225: the stretches of the lane. Before, a lane ran from the patch's first cell beside it to its last:
            # on 1 km the area north and south of the sweep band joins round the line's far end into one patch, so
            # every lane beside the line crossed the band on the search layer, where the line's drones search (twin,
            # R_COMM 100 seed 1: every outer-search route from 104 s on met one 20.6-24.9 m away inside the band)
            runs, lo = [], None
            for k, w in enumerate(ws):
                if lo is None:
                    lo = w
                if k + 1 == len(ws) or ws[k + 1] - w > gap + 1e-9:
                    runs.append((lo, w))
                    lo = None
            uu = min(max(u, lane / 2.0), area.width - lane / 2.0)
            nxt, used = [], set()
            for r0, r1 in runs:
                a, b = min(max(r0, w_a), w_b), min(max(r1, w_a), w_b)
                if b - a <= 1e-6:
                    # a stretch wholly beyond the clamp (or one cell long) is a point: a pass of half a camera frame
                    # each way inside the clamp, so the drone flies over it on the search layer (twin, B14 pivot line
                    # at R_COMM 50: a 0 m lane at the south edge had no search leg and `sizing` raised StopIteration)
                    a, b = max(w_a, a - gap / 2.0), min(w_b, b + gap / 2.0)
                    if b - a <= 1e-6:
                        continue
                # the stretch continues the first strip whose last stretch it overlaps along w, else starts one
                k = next((k for k in active if k not in used and a <= strips[k][-1][2] + 1e-9
                          and strips[k][-1][1] <= b + 1e-9), None)
                if k is None:
                    strips.append([])
                    k = len(strips) - 1
                strips[k].append((uu, a, b))
                used.add(k)
                nxt.append(k)
            active = nxt
            u -= lane
        out.extend(k_lanes for k_lanes in strips if k_lanes)
    return [_serpentine(area, k) for k in out]


def _serpentine(area: Area, k_lanes):
    best, best_len = None, math.inf
    for order in (k_lanes, k_lanes[::-1]):
        for first_up in (True, False):
            segs, up = [], first_up
            for u, a, b in order:
                p, q = (area.xy(u, a), area.xy(u, b)) if up else (area.xy(u, b), area.xy(u, a))
                segs.append((p, q))
                up = not up
            n = sum(math.dist(p, q) for p, q in segs) + sum(math.dist(segs[i][1], segs[i + 1][0])
                                                            for i in range(len(segs) - 1))
            if n < best_len:
                best, best_len = segs, n
    return best


def search_m(patches) -> float:
    return sum(math.dist(p, q) for segs in patches for p, q in segs) + \
        sum(math.dist(segs[i][1], segs[i + 1][0]) for segs in patches for i in range(len(segs) - 1))



def emergency_lane(area: Area, inp: fm.ChainInputs, x: float, y: float, r: float, fence=None):
    """The patch an emergency dispatch flies over a marked region (x, y), radius `r`: one lane along the sweep axis
    through it, as `lanes` lays them (clamped to where the footprint reaches the area's edge, the lane inside the
    area across it), from `r` before the point to `r` past it, at least one camera frame long. [] if the point or the
    lane is outside the geofence (`fence`, the margin inside it). Only the mark, the area's frame and the scenario."""
    lane = inp.footprint_across_m * (1.0 - inp.lane_overlap)
    a_r, w_r = (x, y) if area.axis == 0 else (y, x)
    u = (a_r - area.u_near) * area.sign
    u = min(max(u, lane / 2.0), max(area.width - lane / 2.0, lane / 2.0))
    w_a, w_b = area.w_min + inp.footprint_along_m / 2.0, area.w_max - inp.footprint_along_m / 2.0
    if w_b < w_a:
        w_a, w_b = area.w_min, area.w_max
    half = max(r, inp.footprint_along_m / 2.0)
    a, b = min(max(w_r - half, w_a), w_b), min(max(w_r + half, w_a), w_b)
    if b - a <= 1e-6:
        return []
    p, q = area.xy(u, a), area.xy(u, b)
    if fence is not None and not all(fence.contains(c[0], c[1], fence.margin) for c in (p, q, (x, y))):
        return []
    return [[(p, q)]]


def over_t(r, x: float, y: float) -> float | None:
    """When the search legs of route `r` pass nearest (x, y) (time along the leg, linear), or None (no search leg)."""
    best = None
    for lg in r.legs:
        if not lg.search:
            continue
        (ax, ay), (bx, by) = lg.a[:2], lg.b[:2]
        l2 = (bx - ax) ** 2 + (by - ay) ** 2
        f = 0.0 if l2 <= 0.0 else min(max(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / l2, 0.0), 1.0)
        d = math.dist((ax + f * (bx - ax), ay + f * (by - ay)), (x, y))
        if best is None or d < best[0] - 1e-9:
            best = (d, lg.t0 + f * (lg.t1 - lg.t0))
    return None if best is None else best[1]


def land_out_climb_points(s, pad):
    """`land_out.climb_points` (imported here, as `candidate_spots` is, to keep the modules' import order)."""
    from .land_out import climb_points
    return climb_points(s, pad)


# ------------------------------------------------------------------ the route
@dataclass(frozen=True)
class Leg:
    t0: float
    t1: float
    a: tuple[float, float, float]            # (x, y, height above its pad)
    b: tuple[float, float, float]
    v: float                                 # speed cap on the leg (rest to rest)
    search: bool = False                     # over the uncovered area at the search layer


@dataclass(frozen=True)
class Excursion:
    """One drone's flight over part of the uncovered area. The apron is where the line is busiest (a launch and a
    landing every period, returning drones holding over their pads on the return layer), so near it the excursion
    keeps to the line's own layers: the autopilot's take-off and our climb to the search layer over its pad, on up
    over its pad to the cruise layer (07 D265), then at that layer to a climb point on open ground
    (`land_out.candidate_spots`: two separations from every pad, the GCS, the gate and the waiting point) and out; back to a climb
    point, where it waits at the cruise layer for its slot on the apron, down to the search layer, over its pad and
    down. Or it lands on an open-ground spot straight from the cruise layer (07 D142's landing) and stays there."""
    part: int                                # which piece of the path (0, 1, ...)
    sysid: int
    pad: tuple[float, float]
    t0: float                                # launch command
    t_top: float                             # at the search layer over its pad by now (the column ends)
    z: float                                 # cruise layer, height above its pad
    legs: tuple[Leg, ...]                    # from t_top to over `cp_in` at the cruise layer
    t_down: float                            # leaves the cruise layer over `cp_in` (it waits there until then)
    cp_in: tuple[float, float]               # where it comes down: a climb point, or its landing spot
    descent_s: float                         # pad: the descent from the search layer; spot: from the cruise layer
    land_hold_s: float                       # pad: the apron is taken this long from `t_desc`; spot: = descent_s
    tag: float = 0.0                         # the schedule it was checked against
    recalled: bool = False
    slack_s: float = 0.0                     # policy.bridge_takeoff_slack_s: how late the autopilot's take-off may be
    spot: tuple[float, float] | None = None  # it lands on this open-ground spot (= cp_in), not on its pad
    zs: float = 0.0                          # the search layer (height above its pad)
    drop_s: float = 0.0                      # pad: cruise -> search layer over cp_in
    over_s: float = 0.0                      # pad: cp_in -> over its pad at the search layer
    t_cut: float = -math.inf                 # B15-6: switched off in flight: from here its route differs from the order's
    # B15 merge: its own open-ground spot if a live T_MAX_BATTERY drop leaves no way home inside the new limit (`recall`).
    # Chosen by the GCS when it plans the route, two separations from every spot taken and reserved (07 D228), and sent
    # in the order over the radio, so the drone and the GCS recall onto the same spot and no two drones share one
    reserve: tuple[float, float] | None = None

    @property
    def t_desc(self) -> float:
        """The descent to the ground starts (over its pad, or on its spot)."""
        return self.t_down if self.spot is not None else self.t_down + self.drop_s + self.over_s

    @property
    def t_land(self) -> float:
        return self.t_desc + self.land_hold_s

    @property
    def t_home(self) -> float:
        return self.legs[-1].t1 if self.legs else self.t_top

    def ready_s(self, s) -> float:
        """On its pad and charged again (a bridge's rule: one more landing budget after `t_land`)."""
        return self.t_land + s.landing_budget + s.swap

    def search_s(self) -> float:
        return sum(lg.t1 - lg.t0 for lg in self.legs if lg.search)

    def report_hold(self) -> Leg | None:
        """Its hover at the report point (`report_points`), if it has one."""
        return next((lg for lg in reversed(self.legs) if lg.a == lg.b and not lg.search), None)

    def as_dict(self) -> dict:
        rh = self.report_hold()
        return {"part": self.part, "sysid": self.sysid, "t0": round(self.t0, 2), "t_home": round(self.t_home, 2),
                "t_land": round(self.t_land, 2), "search_s": round(self.search_s(), 1), "z": round(self.z, 1),
                "spot": None if self.spot is None else [round(c, 1) for c in self.spot],
                "reserve": None if self.reserve is None else [round(c, 1) for c in self.reserve],
                "report": None if rh is None else {"xy": [round(c, 1) for c in rh.a[:2]], "t": round(rh.t0, 1)},
                **({"recalled": True} if self.recalled else {})}

    # ------------- where it is
    def pos(self, s, t: float) -> tuple[float, float, float] | None:
        """(x, y, height) the route flies at t; None before the launch and once down."""
        inp = s.inp
        a = inp.a_max_mps2
        if t < self.t0 or t > self.t_land:
            return None
        if t < self.t_top or not self.legs:
            if t < self.t0 + inp.arm_to_air_s:
                return self.pad[0], self.pad[1], 0.0
            z = inp.takeoff_handoff_m + fm.leg_pos(self.zs - inp.takeoff_handoff_m, inp.climb_max_mps, a,
                                                   t - self.t0 - inp.arm_to_air_s)
            return self.pad[0], self.pad[1], min(self.zs, z)
        if t < self.t_home:
            for lg in self.legs:
                if t <= lg.t1:
                    return _leg_at(lg, t, a)
        c = self.cp_in
        if t < self.t_down:
            return c[0], c[1], self.z
        if self.spot is not None:
            return c[0], c[1], max(0.0, self.z - fm.leg_pos(self.z, s.descent, a, t - self.t_down))
        tau = t - self.t_down
        if tau < self.drop_s:
            return c[0], c[1], self.z - fm.leg_pos(self.z - self.zs, s.descent, a, tau)
        tau -= self.drop_s
        if tau < self.over_s:
            d = math.dist(c, self.pad)
            k = fm.leg_pos(d, inp.v_max_mps, a, tau) / d if d > 1e-9 else 1.0
            return c[0] + k * (self.pad[0] - c[0]), c[1] + k * (self.pad[1] - c[1]), self.zs
        return self.pad[0], self.pad[1], max(0.0, self.zs - fm.leg_pos(self.zs, s.descent, a, t - self.t_desc))

    def band(self, s, t: float) -> tuple[float, float] | None:
        """On the apron: the heights over its pad it may be at. Highest: lifted at the launch command and climbing at
        the vehicle's limit (as `bridge.band`). Lowest: the autopilot's take-off `slack_s` later than planned, then
        climbing at the limit; descending, its planned height `slack_s` ahead (it cannot come down faster than
        `vehicle.descent_max_mps`), and the ground for the rest of the landing window."""
        inp = s.inp
        if self.t0 <= t < self.t_top:
            hi = min(self.zs, inp.takeoff_handoff_m + inp.climb_max_mps * (t - self.t0))
            late = self.t0 + inp.arm_to_air_s + self.slack_s
            lo = 0.0 if t < late else min(hi, inp.takeoff_handoff_m + fm.leg_pos(
                self.zs - inp.takeoff_handoff_m, inp.climb_max_mps, inp.a_max_mps2, t - late))
            return lo, hi
        if self.spot is None and self.t_desc <= t <= self.t_land:
            ahead = self.pos(s, min(t + self.slack_s, self.t_land))
            return (0.0 if ahead is None else ahead[2]), max(inp.takeoff_handoff_m, self.pos(s, t)[2])
        return None

    def item_at(self, s, t: float):
        """As `bridge._Traffic` items: ("c", pad, hi) on the apron, ("p", xyz) in flight, None on the ground. Read by
        the bridge and switch-off planners (`bridge._Check.hits`, `land_out.plan_switch_off`) so they keep clear."""
        b = self.band(s, t)
        if b is not None:
            return ("c", self.pad, b[1])
        q = self.pos(s, t)
        return None if q is None or q[2] <= 1.0 else ("p", q)

    def dist_to(self, s, t: float, p, col, pad) -> float:
        """Distance from a point p (or the column `col` = (lo, hi) over `pad`) to this route at t. Through a
        `bridge._Memo`'s cache when `s` is one (07 D232)."""
        ri = getattr(s, "route_item", None)
        it = ri(self, t) if ri is not None else self.item_at(s, t)
        if it is None:
            return math.inf
        if it[0] == "p":
            return br._seg_dist(it[1], pad, col[1], max(col[0], 1.0)) if col else math.dist(p, it[1])
        if col:
            return br._col_dist(pad, (max(col[0], 1.0), col[1]), it[1], (1.0, it[2]))
        return br._seg_dist(p, it[1], it[2], 1.0)


def _leg_at(lg: Leg, t: float, a: float) -> tuple[float, float, float]:
    d = math.dist(lg.a, lg.b)
    k = fm.leg_pos(d, lg.v, a, t - lg.t0) / d if d > 1e-9 else 1.0
    k = min(max(k, 0.0), 1.0)
    return tuple(lg.a[i] + k * (lg.b[i] - lg.a[i]) for i in range(3))


class _LegBuilder:
    def __init__(self, s, start, t: float):
        self.s, self.cur, self.t, self.out = s, tuple(start), t, []

    def go(self, b, v, search=False):
        s = self.s
        b = tuple(b)
        d = math.dist(self.cur, b)
        if d <= 1e-9:
            return
        if abs(b[2] - self.cur[2]) > 1e-9 and math.dist(self.cur[:2], b[:2]) <= 1e-9:
            v = s.inp.climb_max_mps if b[2] > self.cur[2] else s.descent
        dt = fm.leg_time(d, v, s.inp.a_max_mps2)
        self.out.append(Leg(self.t, self.t + dt, self.cur, b, v, search))
        self.t += dt
        self.cur = b

    def hold(self, dt: float):
        """Hover where it is for dt (a leg from a point to itself)."""
        self.out.append(Leg(self.t, self.t + dt, self.cur, self.cur, 0.0))
        self.t += dt


BUSY_FRACTION = 0.8        # B15-5: the late wave takes the farthest run of lanes at least this share of the longest it could fly
RUNS_TRIED = 4             # B15-5: runs of lanes tried for a late launch ...
SHORTER_TRIED = (0, 1, 2, 4)                # ... and how many lanes shorter than the longest each is tried (search effort)
EXCURSION_EXTRA_BUFFERS = 1.0               # B15-8: buffers more than a separation between two excursions in flight
PLAN_BLOCKS = 3000         # B15-7: blocks of samples one planning cycle may check (search effort)
LATE_EARLY_FRACTION = 0.25  # B15-2: the late wave launches from when its battery reaches the mission's end less this share of
#                            the time after the last site: a pad's launch gaps come hundreds of seconds apart
REPORT_WAITS_S = (0.0, 10.0, 20.0, 30.0, 45.0, 60.0)     # B15-4: waits over a report point tried (search effort)
LAUNCH_GAPS = 4            # B15-2: launch gaps a spare considered for the late wave (the best of them; search effort)
EARLY_WAIT_PERIODS = 4     # B15-2: line periods an early piece may wait for a landing gap on the apron (one launch and one
#                            landing a period: an allowance for the search of a gap, not a limit)
REPORT_POINTS = 6          # report points tried, farthest from the pads, the gate and the entry point first


@dataclass(frozen=True)
class Report:
    """Where and how long an excursion hovers to send its reports (docs/04: from the scenario, 07 D213)."""
    range_fraction: float      # policy.residual_report_range_fraction: of R_COMM, 3-D from the GCS
    hold_s: float              # policy.plan_refresh_s + policy.residual_report_margin_s: one report re-send period and more

    @classmethod
    def from_scenario(cls, sc) -> "Report":
        p = "policy."
        return cls(range_fraction=sc.num(p + "residual_report_range_fraction"),
                   hold_s=sc.num(p + "plan_refresh_s") + sc.num(p + "residual_report_margin_s"))


def report_points(s, rep: Report) -> list[tuple[float, float, float]]:
    """`_report_points`, computed once per schedule (a pure function of it and `rep`; sizing asks thousands of times)."""
    return s.derived(("residual.report_points", repr(rep)), lambda: _report_points(s, rep))


def _report_points(s, rep: Report) -> list[tuple[float, float, float]]:
    """Points within `rep.range_fraction` x R_COMM (3-D) of the GCS, one separation inside the fence and from every pad, the
    gate and the line's entry point, where an excursion hovers on its way home so its reports reach the GCS before
    the run ends. Out over the uncovered area it is out of range of the line (twin seed 19, R_COMM 50: 68-437 m from
    the nearest connected node while it searched; it found the three sites the line missed and none was delivered).
    The hover is halfway between the take-off hand-off and the search layer, low enough to reach past the apron,
    whose pads surround the GCS (twin: 9-19 m from it). The gate and entry are kept off because the line's returning
    drones hold at the search layer there (twin R_COMM 50: (-325, 0, 20) through the unwind); the route check keeps
    it clear of every scheduled drone, sample by sample. Empty when no such point is in range (nothing is planned)."""
    inp = s.inp
    m = inp.min_sep_m
    z = 0.5 * (inp.takeoff_handoff_m + s.zs)
    reach = rep.range_fraction * inp.r_comm_m
    if reach <= z:
        return []
    rho_max = math.sqrt(reach ** 2 - z ** 2)
    g = inp.gcs_xy
    keep_off = list(inp.pads_xy) + [s.ch.gate_xy, s.tm.entry_xy]
    fx0, fx1, fy0, fy1 = inp.fence
    fence = geofence.of_schedule(s)
    out = []
    for rho in (rho_max, 0.9 * rho_max, 0.75 * rho_max):
        for k in range(72):
            a = 2.0 * math.pi * k / 72.0
            x, y = g[0] + rho * math.cos(a), g[1] + rho * math.sin(a)
            if not (fx0 + m <= x <= fx1 - m and fy0 + m <= y <= fy1 - m):
                continue
            if fence is not None and not fence.in_main(x, y):     # 07 D263: over the organisers' open ground
                continue
            clear = min(math.dist((x, y), p) for p in keep_off)
            if clear >= m - 1e-9:
                out.append((-clear, k, rho, (float(x), float(y), z)))
    out.sort()
    # B15-4: where the range reaches the cruise layer, first a hover there, over the side of the GCS towards the area:
    # no way down and back up (46 s at R_COMM 100), and nothing scheduled comes within a separation of that layer
    z_hi = s.zs + 2.0 * m
    high = []
    if reach > z_hi:
        rho = math.sqrt(reach ** 2 - z_hi ** 2)
        x0, x1, y0, y1 = inp.extent
        c = math.atan2(0.5 * (y0 + y1) - g[1], 0.5 * (x0 + x1) - g[0])
        for a in (c, c + math.pi / 3.0, c - math.pi / 3.0):
            hx, hy = float(g[0] + rho * math.cos(a)), float(g[1] + rho * math.sin(a))
            if fence is None or fence.in_main(hx, hy):          # 07 D263
                high.append((hx, hy, z_hi))
    # points half a separation apart: drones of one wave report at about the same time
    low = []
    for *_, p in out:
        if len(low) < REPORT_POINTS and all(math.dist(p, q) >= 0.5 * m for q in low):
            low.append(p)
    return high + low


def _report_legs(s, start, t: float, rp, z_hi: float, hold_s: float, wait_s: float = 0.0) -> tuple[Leg, ...]:
    """From `start` on the cruise layer to over `rp` (a wait there of `wait_s` for a returning line drone to pass below),
    down to it, a hover of `hold_s` (`Report.hold_s`), back up to cruise."""
    lb = _LegBuilder(s, start, t)
    if lb.cur[2] < z_hi - 1e-9:
        lb.go((lb.cur[0], lb.cur[1], z_hi), s.inp.climb_max_mps)
    lb.go((rp[0], rp[1], z_hi), s.inp.v_max_mps)
    if rp[2] < z_hi - 1e-9:
        if wait_s > 0.0:
            lb.hold(wait_s)
        lb.go(rp, s.descent)
    lb.hold(hold_s)
    lb.go((rp[0], rp[1], z_hi), s.inp.climb_max_mps)
    return tuple(lb.out)


def lane_mps(inp: fm.ChainInputs) -> float:
    """B15-1: the speed over a lane. At the search height the marker decodes whatever the speed (`uavsim`, W1.5: 0-10
    m/s the same per-frame rate at 15 and 20 m; the footprint along the track is in view for footprint / speed x
    frame rate frames, about 50 at 9 m/s and 10 Hz), so the line's search speed (which its arm's folding sets) does
    not bind an excursion. It flies as fast as a sliding drone of the line plans to (`formation.SLIDE_MARGIN` below
    the vehicle's top speed, room to catch up with its clock), never slower than the line searches."""
    return max(inp.search_speed_mps, inp.v_max_mps / fm.SLIDE_MARGIN)


def _core(s, start, t_start: float, patches, z_hi: float, low: bool = False) -> tuple[Leg, ...]:
    """From `start` (on the cruise layer) over every lane of `patches`, ending back on the cruise layer. `low`: from one
    patch to the next straight on the search layer (shorter; the check decides whether it is clear), else through the
    cruise layer."""
    inp = s.inp
    lb = _LegBuilder(s, start, t_start)
    for pi, segs in enumerate(patches):
        p0 = segs[0][0]
        if low and pi:
            lb.go((p0[0], p0[1], s.zs), lane_mps(inp))
        if lb.cur[2] < z_hi - 1e-9 and not (low and pi):
            lb.go((lb.cur[0], lb.cur[1], z_hi), inp.climb_max_mps)
        lb.go((p0[0], p0[1], z_hi if not (low and pi) else s.zs), inp.v_max_mps)
        lb.go((p0[0], p0[1], s.zs), s.descent)
        for i, (p, q) in enumerate(segs):
            if i:
                lb.go((p[0], p[1], s.zs), lane_mps(inp), True)
            lb.go((q[0], q[1], s.zs), lane_mps(inp), True)
    if lb.cur[2] < z_hi - 1e-9:
        lb.go((lb.cur[0], lb.cur[1], z_hi), inp.climb_max_mps)
    return tuple(lb.out)


def _timing(s, slack_s: float) -> dict:
    inp = s.inp
    a = inp.a_max_mps2
    z_hi = s.zs + 2.0 * inp.min_sep_m
    return {"z_hi": z_hi,
            "climb_s": inp.arm_to_air_s + slack_s + fm.leg_time(max(s.zs - inp.takeoff_handoff_m, 0.0),
                                                                 inp.climb_max_mps, a),
            "up_s": fm.leg_time(z_hi - s.zs, inp.climb_max_mps, a),
            "drop_s": fm.leg_time(z_hi - s.zs, s.descent, a),
            "pad_descent_s": fm.leg_time(s.zs, s.descent, a),
            "spot_descent_s": fm.leg_time(z_hi, s.descent, a),
            "land_hold_s": s.landing_budget}            # the line's landing budget, from the return layer: a bound


def _out_legs(s, pad, cp, t_top: float, z_hi: float) -> tuple[Leg, ...]:
    """From the top of its take-off over its pad: 07 D265, up over its own pad to the cruise layer first, then across to
    the climb point `cp` there. Before, it crossed at the search layer and climbed over `cp`: since 07 D263 put the climb
    points in the corridor, that leg ran over the pad row at the height the line's entrants climb to and fly out at, and
    a lag behind the clock (the safety layer slowing it near a late entrant) left it over the next take-off (twin, T3
    R_SAFE 25: 22.94 m). The same two legs in the other order: the route's times, length and climb are unchanged."""
    lb = _LegBuilder(s, (pad[0], pad[1], s.zs), t_top)
    lb.go((pad[0], pad[1], z_hi), s.inp.climb_max_mps)
    lb.go((cp[0], cp[1], z_hi), s.inp.v_max_mps)
    return tuple(lb.out)


def duration_s(s, patches, pad, slack_s: float, cp=None, *, rep: Report,
               climb_s_per_m: float = 0.0) -> tuple[float, float]:
    """(launch -> back over a climb point at the cruise layer, launch -> first lane) for one drone flying `patches`
    from `pad` by the climb point `cp` (default: its pad: a bound for sizing). The first also counts
    `climb_s_per_m` per metre climbed (07 D227, as `plan` charges it)."""
    tm = _timing(s, slack_s)
    cp = cp or pad
    out = _out_legs(s, pad, cp, tm["climb_s"], tm["z_hi"])
    core = _core(s, out[-1].b if out else (pad[0], pad[1], tm["z_hi"]), out[-1].t1 if out else tm["climb_s"],
                 patches, tm["z_hi"])
    end = core[-1] if core else out[-1]
    first = next((lg.t0 for lg in core if lg.search), end.t1)
    rps = report_points(s, rep)
    rl = ()
    if rps:                                              # by its report point (the first tried), as `plan` flies it
        rl = _report_legs(s, end.b, end.t1, rps[0], tm["z_hi"], rep.hold_s)
        end = rl[-1]
    back = fm.leg_time(math.dist(end.b[:2], cp), s.inp.v_max_mps, s.inp.a_max_mps2)
    up = s.zs + sum(max(0.0, lg.b[2] - lg.a[2]) for lg in tuple(out) + tuple(core) + tuple(rl))
    return end.t1 + back + climb_s_per_m * up, first


def split(s, patches, pad, slack_s: float, budget_s: float, max_parts: int, *, rep: Report,
          climb_s_per_m: float = 0.0):
    """The path cut into contiguous pieces at lane boundaries, each as many lanes as fit `budget_s` (launch -> back
    over a climb point), in flying order: the fewest pieces for that order. At most `max_parts` are kept; a lane that
    fits no piece on its own, and the lanes beyond the last piece kept, are left out (the GCS logs how many it flies)."""
    lanes_ = [(pi, seg) for pi, segs in enumerate(patches) for seg in segs]

    def fits(chunk) -> bool:
        return duration_s(s, _regroup(chunk), pad, slack_s, rep=rep, climb_s_per_m=climb_s_per_m)[0] <= budget_s + 1e-9

    parts, cur = [], []
    for item in lanes_:
        if fits(cur + [item]):
            cur.append(item)
            continue
        if cur:
            parts.append(cur)
        cur = [item] if fits([item]) else []
    if cur:
        parts.append(cur)
    return [_regroup(p) for p in parts[:max_parts]]


def _regroup(chunk):
    out, last = [], None
    for pi, seg in chunk:
        if pi != last:
            out.append([])
            last = pi
        out[-1].append(seg)
    return out


# ------------------------------------------------------------------ B15: the outer search in two waves
@dataclass(frozen=True)
class Sizing:
    """One drone's flight over a chunk of lanes, timed from a launch at 0 (`sizing`)."""
    to_first_s: float                        # launch -> its first lane
    lanes_s: float                           # first lane -> end of the last one
    report_s: float                          # first lane -> end of its hover at the report point
    total_s: float                           # launch -> back over a climb point, its climbs charged (`duration_s`)


def sizing(s, chunk, pad, slack_s: float, *, rep: Report, climb_s_per_m: float = 0.0) -> Sizing:
    patches = _regroup(chunk)
    tm = _timing(s, slack_s)
    out = _out_legs(s, pad, pad, tm["climb_s"], tm["z_hi"])
    core = _core(s, out[-1].b if out else (pad[0], pad[1], tm["z_hi"]), out[-1].t1 if out else tm["climb_s"],
                 patches, tm["z_hi"])
    first = next(lg.t0 for lg in core if lg.search)
    last = [lg.t1 for lg in core if lg.search][-1]
    end = core[-1]
    rps = report_points(s, rep)
    rl = _report_legs(s, end.b, end.t1, rps[0], tm["z_hi"], rep.hold_s) if rps else ()
    told = next((lg.t1 for lg in reversed(rl) if lg.a == lg.b), end.t1)
    total, _ = duration_s(s, patches, pad, slack_s, rep=rep, climb_s_per_m=climb_s_per_m)
    return Sizing(first, last - first, told - first, total)


def _flat(patches) -> list:
    return [(pi, seg) for pi, segs in enumerate(patches) for seg in segs]


def _lane_key(item) -> tuple:
    """A lane whichever way it is flown."""
    pi, (p, q) = item
    return pi, min(p, q), max(p, q)


def _less(left, pieces: dict) -> list:
    """`left` without the lanes of `pieces` (drone -> (chunk, ...))."""
    gone = {_lane_key(it) for q in pieces.values() for it in q[0]}
    return [it for it in left if _lane_key(it) not in gone]


def _reversed(chunk) -> list:
    return [(pi, (q, p)) for pi, (p, q) in reversed(chunk)]


def balance(lanes_, n: int, cost) -> list | None:
    """`lanes_` (flat, in flying order) cut into at most `n` contiguous chunks with the smallest largest `cost(chunk)`
    (by bisection on the largest cost, each chunk as many lanes as fit it)."""
    def pack(limit):
        out, cur = [], []
        for item in lanes_:
            if cur and cost(cur + [item]) > limit + 1e-9:
                out.append(cur)
                cur = []
                if len(out) >= n:
                    return None
            if not cur and cost([item]) > limit + 1e-9:
                return None
            cur = cur + [item]
        return out + ([cur] if cur else [])

    if not lanes_ or n < 1:
        return None
    hi = cost(lanes_)
    lo, best = max(cost([x]) for x in lanes_), [list(lanes_)]
    got = pack(lo)
    if got is not None:
        return got
    while hi - lo > 1.0:                                 # to a second (a resolution)
        mid = 0.5 * (lo + hi)
        got = pack(mid)
        if got is None:
            lo = mid
        else:
            hi, best = mid, got
    return best


def _assign(gaps: dict, apart: float) -> dict:
    """One launch for each drone of `gaps` (drone -> [(value, time), ...], best first), no two closer than `apart`, with the
    largest total value (the earlier launches on a tie); a drone that can have none gets none."""
    best = [(-1.0, 0.0), {}]
    ids = sorted(gaps)

    def go(i, val, late, got):
        if i == len(ids):
            if (val, -late) > best[0]:
                best[0], best[1] = (val, -late), dict(got)
            return
        x = ids[i]
        for v, t0 in gaps[x]:
            if all(abs(t0 - u) >= apart - 1e-6 for u in got.values()):
                go(i + 1, val + v, late + t0, {**got, x: t0})
        go(i + 1, val, late, got)

    go(0, 0.0, 0.0, {})
    return best[1]


def final_orientation(s, chunk, pad, slack_s: float, *, rep: Report) -> list:
    """The chunk in the direction whose report ends soonest after its first lane starts (its last lane nearest home)."""
    return min((list(chunk), _reversed(chunk)), key=lambda c: sizing(s, c, pad, slack_s, rep=rep).report_s)


def with_first_look(s, chunk, pad, t0: float, t_final: float, slack_s: float, cp=None, others=()) -> tuple[list, list]:
    """`chunk`'s lanes flown from `t_final` on, with the time before it (the launch is at `t0`) spent over `others` (lanes
    nobody flies after `t_final`; the last of them just before it) and, before those, over the same lanes back and forth:
    as many lanes as fit, the first one cut to fit. Returns the patches and the lanes of `others` flown whole."""
    tm = _timing(s, slack_s)
    out = _out_legs(s, pad, cp or pad, tm["climb_s"], tm["z_hi"])
    start, ts = (out[-1].b, out[-1].t1) if out else ((pad[0], pad[1], tm["z_hi"]), tm["climb_s"])
    chunk = list(chunk)
    n_fin = sum(1 for lg in _core(s, start, ts, _regroup(chunk), tm["z_hi"]) if lg.search)

    def arrival(pre) -> float:
        """When the first lane of the final pass starts (launch at 0), after `pre`."""
        legs = [lg for lg in _core(s, start, ts, _regroup(pre + chunk), tm["z_hi"]) if lg.search]
        return legs[len(legs) - n_fin].t0

    gap = t_final - t0
    # walked backwards in time from the final pass: the other lanes, then this chunk's reversed (they end at the first
    # lane's start), then forward, and so on
    back, fwd = [(pi, (q, p)) for pi, (p, q) in chunk], list(reversed(chunk))
    rest = list(others)
    pre: list = []
    seen: list = []
    k = 0
    while arrival(pre) < gap:
        if rest:
            it = rest[-1]
            at = pre[0][1][0] if pre else chunk[0][1][0]     # flown towards what comes after it
            pi, (p, q) = it
            if math.dist(p, at) < math.dist(q, at):
                p, q = q, p
        else:
            pi, (p, q) = (back if (k // len(chunk)) % 2 == 0 else fwd)[k % len(chunk)]
        full = [(pi, (p, q))] + pre
        if arrival(full) <= gap:
            pre = full
            if rest:
                seen.append(rest.pop())
            else:
                k += 1
            continue

        def cut(f):
            return (pi, ((p[0] + (1.0 - f) * (q[0] - p[0]), p[1] + (1.0 - f) * (q[1] - p[1])), q))

        lo, hi = 0.0, 1.0                                # the share of this lane flown (its last part)
        for _ in range(8):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if arrival([cut(mid)] + pre) <= gap else (lo, mid)
        if lo > 0.0:
            pre = [cut(lo)] + pre
        break
    return _regroup(pre + chunk), seen


def _row(it, j: int) -> tuple:
    return (it[1][0], it[1][1], it[1][2], it[1][2], j) if it[0] == "p" else (it[1][0], it[1][1], 1.0, it[2], j)


@dataclass
class Meter:
    """B15-7: the effort of one planning cycle, in blocks of samples checked (a count, so the same on every machine): the
    GCS's step must not hold the runner up (07 D231: 32-48 s wall a cycle at R_COMM 100 in `uavsim`, read as dead
    autopilots)."""
    limit: int
    n: int = 0

    def spent(self) -> bool:
        return self.n >= self.limit


class _RouteCheck:
    """Separation of an excursion route against the schedule and other routes, by `bridge.CHECK_DT_S` samples
    (`bridge._Check`'s traffic and its `hits`: the apron as columns, every pad a turn may fly from)."""

    def __init__(self, s, sysid: int, t_order: float, owner, others, spares, slack_s: float, sep_m: float, memo=None):
        # `memo` (07 D232): a `bridge._Memo` of `s` shared by the checks of one cycle; the GCS's skip and turn checks pass
        # one (07 D242, D247: `GCSBrain._routes_clear_with`). It changes no answer
        e_ref = max(1, s.clock.last_step(t_order))
        self.chk = br._Check(s, e_ref, sysid, t_order, owner, others, spares, slack_s, memo=memo)
        self.chk.m = max(self.chk.m, sep_m)
        self.s = s
        # B15-2 (planning time only, the answers are `bridge._Check.hits`'s): what is scheduled, and the other excursions,
        # over a block of samples as arrays (the scheduled drones computed once per schedule), and the answers for parts
        # many candidate routes share (a landing from one climb point at one time, ...)
        self.keys = [(e, p) for e, pl in self.chk.traffic.pads.items() for p in pl]
        self.seen = s.derived(("residual.traffic", repr(slack_s)), lambda: {})
        self.sched = s.derived(("residual.blocks", repr(slack_s), tuple(self.keys)), lambda: {})
        self.routes = [r for r in self.chk.others if hasattr(r, "item_at")]
        self.extra = EXCURSION_EXTRA_BUFFERS * s.inp.buffer_m
        self.chk.others = tuple(r for r in self.chk.others if not hasattr(r, "item_at"))
        self._blocks: dict[int, tuple] = {}
        self._ground: dict[int, np.ndarray] = {}
        self.memo: dict = {}
        self.meter = Meter(1 << 60)

    def _sched(self, b: int) -> np.ndarray:
        """Rows (x, y, bottom, top, sample in the block) of every scheduled drone in block `b` of BLOCK samples, from
        `bridge._Traffic.at`'s items. A point is a segment of no height; a column runs from 1 m up to its top."""
        a = self.sched.get(b)
        if a is None:
            rows, tr = [], self.chk.traffic
            for j in range(BLOCK):
                k = b * BLOCK + j
                at = self.seen.setdefault(k, {})
                for key in self.keys:
                    it = at.get(key)
                    if it is None:
                        one = br._Traffic(tr.s, {key[0]: [key[1]]}, tr.slack)
                        one._down = tr._down
                        it = at[key] = tuple(one.at(k))
                    rows += [_row(x, j) for x in it]
            a = self.sched[b] = np.array(rows, float).reshape(-1, 5)
        return a

    def _block(self, b: int) -> tuple:
        """Block `b`: the scheduled drones and the other excursions."""
        a = self._blocks.get(b)
        if a is None:
            rows = []
            t1, t2 = b * BLOCK * br.CHECK_DT_S, (b + 1) * BLOCK * br.CHECK_DT_S
            for r in self.routes:
                if t2 < r.t0 or t1 > r.t_land:
                    continue
                for j in range(BLOCK):
                    it = r.item_at(self.s, (b * BLOCK + j) * br.CHECK_DT_S)
                    if it is not None:
                        # B15-8: two excursions are off the clock schedule, each with its own tracking error (`uavsim`,
                        # B08: 3.1-7.5 m past a waiting point): in flight they are planned further apart than the line
                        rows.append((*_row(it, j), self.extra if it[0] == "p" else 0.0))
            m = self._sched(b)
            m = np.concatenate([m, np.zeros((len(m), 1))], axis=1)
            if rows:
                m = np.concatenate([m, np.array(rows, float)])
            a = self._blocks[b] = (m[:, 0], m[:, 1], m[:, 2], m[:, 3], m[:, 4].astype(int), m[:, 5])
        return a

    def ground(self, t1: float, t2: float) -> bool:
        """Is the bottom of its own pad's column (1 m up to the take-off hand-off) clear of the traffic all the way from t1
        to t2? Every take-off and landing needs it (`Excursion.band`), so a time that fails it needs no closer look."""
        for k in range(int(math.ceil(t1 / br.CHECK_DT_S)), int(math.floor(t2 / br.CHECK_DT_S)) + 1):
            b, j = divmod(k, BLOCK)
            ok = self._ground.get(b)
            if ok is None:
                x, y, lo, hi, idx, _extra = self._block(b)
                gap = np.maximum(np.maximum(lo - self.s.inp.takeoff_handoff_m, 1.0 - hi), 0.0)
                bad = (x - self.chk.pad[0]) ** 2 + (y - self.chk.pad[1]) ** 2 + gap * gap < (self.chk.m - 1e-6) ** 2
                ok = np.ones(BLOCK, bool)
                ok[idx[bad]] = False
                self._ground[b] = ok
            if not ok[j]:
                return False
        return True

    def up(self, r: Excursion) -> bool:
        """The take-off column of a launch at `r.t0` (the same whatever is flown after it)."""
        if ("up", r.t0) not in self.memo:
            self.memo["up", r.t0] = self.ground(r.t0, r.t0 + self.s.inp.arm_to_air_s + r.slack_s - 1e-6) and \
                self.clear(r, r.t0, r.t_top)
        return self.memo["up", r.t0]

    def down(self, r: Excursion) -> bool:
        """Coming down on its pad from over `r.cp_in` at `r.t_down` (the same whatever is flown before it)."""
        key = ("down", r.cp_in, r.t_down)
        if key not in self.memo:
            self.memo[key] = self.ground(r.t_desc + r.descent_s, r.t_land) and self.clear(r, r.t_down, r.t_land)
        return self.memo[key]

    def clear(self, r: Excursion, t1: float, t2: float) -> bool:
        s, chk = self.s, self.chk
        k, k_end = int(math.ceil(t1 / br.CHECK_DT_S)), int(math.floor(t2 / br.CHECK_DT_S))
        lim = chk.m - 1e-6
        while k <= k_end:
            b = k // BLOCK
            self.meter.n += 1
            own = np.full((BLOCK, 4), np.nan)                # x, y, bottom, top of the route at each sample of the block
            rest = []
            for k in range(k, min(k_end, b * BLOCK + BLOCK - 1) + 1):
                t = k * br.CHECK_DT_S
                c = r.band(s, t)
                if c is not None:
                    own[k % BLOCK] = (chk.pad[0], chk.pad[1], max(c[0], 1.0), c[1])
                    rest.append((None, k, c))
                    continue
                p = r.pos(s, t)
                if p is not None and p[2] > 1.0:
                    own[k % BLOCK] = (p[0], p[1], p[2], p[2])
                    rest.append((p, k, None))
            k += 1
            x, y, lo, hi, j, extra = self._block(b)
            if len(x):
                o = own[j]
                gap = np.maximum(np.maximum(lo - o[:, 3], o[:, 2] - hi), 0.0)
                far = lim + np.where(o[:, 2] == o[:, 3], extra, 0.0)     # both in flight (its own column is the apron's)
                if ((x - o[:, 0]) ** 2 + (y - o[:, 1]) ** 2 + gap * gap < far * far).any():      # NaN: not flying
                    return False
            if chk.others:                                   # bridges and switch-off landings, sample by sample
                for p, kk, c in rest:
                    chk.traffic._c[kk] = ()
                    if chk.hits(p, kk, c):
                        return False
        return True

    def once(self, key, r: Excursion, t1: float, t2: float) -> bool:
        """`clear`, kept under `key` (a part of the route that does not depend on the rest of it)."""
        if key not in self.memo:
            self.memo[key] = self.clear(r, t1, t2)
        return self.memo[key]


BLOCK = 32                 # samples tested at once (planning time only)
CLIMB_POINTS = 4           # climb points (nearest first) tried for the way out and the way back (search effort)
SPOTS_TRIED = 12           # landing spots tried, nearest first (as bridge.recall; search effort)


def _make(s, part, sysid, pad, t0, tm, legs, t_down, cp_in, slack_s, spot=None) -> Excursion:
    if spot is not None:
        return Excursion(part, sysid, pad, t0, t0 + tm["climb_s"], tm["z_hi"], legs, t_down, spot,
                         tm["spot_descent_s"], tm["spot_descent_s"], s.tag, False, slack_s, spot, s.zs)
    over = fm.leg_time(math.dist(cp_in, pad), s.inp.v_max_mps, s.inp.a_max_mps2)
    return Excursion(part, sysid, pad, t0, t0 + tm["climb_s"], tm["z_hi"], legs, t_down, cp_in,
                     tm["pad_descent_s"], tm["land_hold_s"], s.tag, False, slack_s, None, s.zs, tm["drop_s"], over)


def _home(s, legs, dest, z_hi) -> tuple[Leg, ...]:
    lb = _LegBuilder(s, legs[-1].b, legs[-1].t1)
    if lb.cur[2] < z_hi - 1e-9:
        lb.go((lb.cur[0], lb.cur[1], z_hi), s.inp.climb_max_mps)
    lb.go((dest[0], dest[1], z_hi), s.inp.v_max_mps)
    return tuple(legs) + tuple(lb.out)


def _land(s, chk, part, sysid, pad, t0, tm, legs, deadline, cps, spots, slack_s, t_from):
    """The first clear landing of a route whose `legs` end on the cruise layer: by a climb point onto its pad (it
    waits over the point for a gap on the apron), else on an open-ground spot. None if neither is clear in time."""
    for cp in cps:
        hl = _home(s, legs, cp, tm["z_hi"])
        r = _make(s, part, sysid, pad, t0, tm, hl, math.inf, cp, slack_s)
        if not chk.clear(r, t_from, r.t_home):
            continue
        td = math.ceil(r.t_home / START_DT_S) * START_DT_S
        kw = int(math.ceil(r.t_home / br.CHECK_DT_S))
        while True:
            cand = replace(r, t_down=td)
            if cand.t_land > deadline + 1e-6:
                break
            k_td = int(math.ceil(td / br.CHECK_DT_S))
            # waiting over the point and coming down from it are the same whatever was flown before: asked once
            while kw < k_td and chk.once(("wait", cp, kw), cand, kw * br.CHECK_DT_S, kw * br.CHECK_DT_S):
                kw += 1
            if kw < k_td:
                break
            if chk.down(cand):
                return cand
            td += START_DT_S
    for q in spots:
        hl = _home(s, legs, q, tm["z_hi"])
        r = _make(s, part, sysid, pad, t0, tm, hl, 0.0, q, slack_s, spot=q)
        r = replace(r, t_down=r.t_home)
        if r.t_land <= deadline + 1e-6 and chk.clear(r, t_from, r.t_land):
            return r
    return None


def _gap(s, chk, part, sysid, pad, tm, cp, slack_s, t_from: float, land_by: float) -> bool:
    """Is there a clear landing on the pad by the climb point `cp`, down by `land_by`, leaving it no earlier than `t_from`?"""
    r = _make(s, part, sysid, pad, 0.0, tm, (Leg(0.0, 1.0, (*pad, tm["z_hi"]), (*cp, tm["z_hi"]), s.inp.v_max_mps),),
              math.inf, cp, slack_s)
    td = math.ceil(t_from / START_DT_S) * START_DT_S
    while True:
        cand = replace(r, t_down=td)
        if cand.t_land > land_by + 1e-6:
            return False
        if chk.down(cand):
            return True
        td += START_DT_S


def free_spots(pts, taken, sep_m: float) -> list:
    """07 D228: the candidate landing spots `pts` two separations `sep_m` or more from every spot in `taken`."""
    return [q for q in pts if all(math.dist(q, w) >= 2.0 * sep_m - 1e-6 for w in taken)]


def plan(s, part: int, patches, sysid: int, t_order: float, owner, others=(), spares=(), slack_s: float = 3.0,
         search_from: float = 0.0, land_by: float = math.inf, sep_m: float = 0.0, taken=(), *,
         rep: Report, launch_by: float = math.inf, climb_s_per_m: float = 0.0, pad_only: bool = False,
         report_by: float = math.inf, meter: Meter | None = None) -> Excursion | None:
    """An excursion over `patches` flown by `sysid` from its pad, launched no earlier than `t_order`, down by
    `land_by` inside its battery limit, reaching its first lane no earlier than `search_from`; clear of the schedule
    `s` and of `others`; or None. Climb points and landing spots are `land_out.candidate_spots` (a landing spot also
    two separations from every spot in `taken`, 07 D228). `climb_s_per_m` (07 D227): battery seconds a metre of climb costs
    beyond its flight time (W / (eta x P_hover), `models.energy`); the route is down that much earlier per metre it
    climbs, so its battery, not only its clock, stays inside T_MAX_BATTERY less the landing reserve. `pad_only` (B15-2):
    no landing on open ground (the drone flies again). `report_by`: its hover at the report point ends by then (B15-2:
    the late wave's reports count to the mission's end; it lands after it, as the line does, inside its battery). A pure
    function of its inputs."""
    from .land_out import candidate_spots
    inp = s.inp
    pad = s.pads.get(sysid)
    if pad is None or not patches:
        return None
    m = max(inp.min_sep_m, sep_m)
    tm = _timing(s, slack_s)
    pts = candidate_spots(s)
    if not pts:
        return None
    reach = land_out_climb_points(s, pad)                # 07 D263: straight from its pad inside the geofence
    if not reach:
        return None
    cps = sorted(reach, key=lambda q: math.dist(q, pad))[:CLIMB_POINTS]
    limit = inp.t_max_s - inp.landing_reserve_s
    rps = report_points(s, rep)
    if not rps:
        return None                                      # its reports could not reach the GCS before the run ends
    chk = _RouteCheck(s, sysid, t_order, owner, others, spares, slack_s, sep_m)
    if meter is not None:
        chk.meter = meter
    if math.isfinite(launch_by):                         # B15-2: no launch in the window: nothing to plan
        t0 = math.ceil(t_order / START_DT_S) * START_DT_S
        while t0 <= launch_by + 1e-9 and not chk.up(_make(s, part, sysid, pad, t0, tm, (), math.inf, cps[0], slack_s)):
            t0 += START_DT_S
        if t0 > launch_by + 1e-9:
            return None
    # the lanes and a report point, timed from a launch at 0 by each way out
    protos = []
    for low in ((True, False) if len(patches) > 1 else (False,)):
        for cp in cps:
            out = _out_legs(s, pad, cp, tm["climb_s"], tm["z_hi"])
            core = _core(s, out[-1].b, out[-1].t1, patches, tm["z_hi"], low)
            if core:
                first = next(lg.t0 for lg in core if lg.search)
                for wait in REPORT_WAITS_S:
                    for rp in rps:
                        if wait and rp[2] >= tm["z_hi"] - 1e-9:
                            continue
                        protos.append((cp, out + core + _report_legs(s, core[-1].b, core[-1].t1, rp, tm["z_hi"],
                                                                    rep.hold_s, wait), first, (low, cp), core[-1].t1))
    if not protos:
        return None
    end_xy = protos[0][1][-1].b[:2]
    # 07 D228: two separations from every spot taken, not one. The spots are a grid one separation apart, so two
    # drones could come down at once on neighbouring spots with nothing between them but the buffer (twin, R_COMM 50
    # seed 5: 23.35 m, one still 2.4 m short of its spot at the cruise layer while the other descended); in `uavsim`
    # ArduCopter's tracking errors are larger (3.1-7.5 m past a waiting point, B08)
    spots = [] if pad_only else sorted(free_spots(pts, taken, m), key=lambda q: math.dist(end_xy, q))[:SPOTS_TRIED]
    shortest = min(p[1][-1].t1 for p in protos) + tm["spot_descent_s"]
    if shortest > limit + 1e-9:
        return None
    to_first = min(p[2] for p in protos)
    t_first = math.ceil(max(t_order, search_from - to_first) / START_DT_S) * START_DT_S
    if pad_only:
        # B15-2: no gap on the apron between the earliest way home and the deadline: no route (the same for every lane)
        last = min(land_by, launch_by + limit)
        if not any(_gap(s, chk, part, sysid, pad, tm, cp, slack_s, t_first + shortest - tm["spot_descent_s"], last)
                   for cp in cps):
            return None
    t0 = t_first
    while t0 + shortest <= land_by + 1e-9 and t0 <= launch_by + 1e-9:     # launch_by: 07 D223's earlier rounds
        by_way: dict = {}
        for cp, proto, first, way, t_core in protos:
            if by_way.get(way[0], cp) != cp:
                continue                                 # one clear way out is enough: what comes after it is the same
            # 07 D227: the take-off from the ground and every climb of the way out, the lanes and the report (the
            # way home and the landing only descend or stay on the cruise layer)
            up = s.zs + sum(max(0.0, lg.b[2] - lg.a[2]) for lg in proto)
            deadline = min(t0 + limit - climb_s_per_m * up, land_by)
            if chk.meter.spent():
                return None
            if t0 + first < search_from - 1e-9:
                continue
            if t0 + next(lg.t1 for lg in reversed(proto) if lg.a == lg.b and not lg.search) > report_by + 1e-6:
                continue
            legs = tuple(replace(lg, t0=lg.t0 + t0, t1=lg.t1 + t0) for lg in proto)
            r = _make(s, part, sysid, pad, t0, tm, legs, math.inf, cp, slack_s)
            if not chk.up(r) or not chk.once(("way", t0, way), r, r.t_top, t0 + t_core)                     or by_way.setdefault(way[0], cp) != cp or not chk.clear(r, t0 + t_core, legs[-1].t1):
                continue
            got = _land(s, chk, part, sysid, pad, t0, tm, legs, deadline, cps, spots, slack_s, legs[-1].t1)
            if got is not None:
                if got.spot is not None:
                    return replace(got, reserve=got.spot)
                rs_ = sorted(free_spots(pts, taken, m), key=lambda q: math.dist(got.cp_in, q))
                return replace(got, reserve=rs_[0] if rs_ else None)
        t0 += START_DT_S
    return None


def earliest_launch(s, sysid: int, t_order: float, owner, others=(), spares=(), slack_s: float = 3.0,
                    sep_m: float = 0.0, until: float = math.inf) -> float | None:
    """The first launch at or after `t_order` whose take-off and way out to the cruise layer (by any of the climb
    points `plan` tries) are clear; None before `until`. The apron is the line's limit, so this, not the lanes,
    usually sets when an excursion can start (twin, R_COMM 50: from the line's unwind on)."""
    from .land_out import candidate_spots
    pad = s.pads.get(sysid)
    pts = candidate_spots(s)
    if pad is None or not pts:
        return None
    tm = _timing(s, slack_s)
    reach = land_out_climb_points(s, pad)                # 07 D263: straight from its pad inside the geofence
    if not reach:
        return None
    cps = sorted(reach, key=lambda q: math.dist(q, pad))[:CLIMB_POINTS]
    outs = [_out_legs(s, pad, cp, tm["climb_s"], tm["z_hi"]) for cp in cps]
    chk = _RouteCheck(s, sysid, t_order, owner, others, spares, slack_s, sep_m)
    t0 = math.ceil(t_order / START_DT_S) * START_DT_S
    while t0 <= until:
        for cp, out in zip(cps, outs):
            legs = tuple(replace(lg, t0=lg.t0 + t0, t1=lg.t1 + t0) for lg in out)
            r = _make(s, 0, sysid, pad, t0, tm, legs, math.inf, cp, slack_s)
            if chk.up(r) and chk.clear(r, r.t_top, legs[-1].t1):
                return t0
        t0 += START_DT_S
    return None


def recall(s, r: Excursion, t_c: float, owner, others=(), spares=(), slack_s: float = 3.0,
           climb_s_per_m: float = 0.0) -> Excursion | None:
    """The excursion when the schedule becomes `s` at `t_c` (a live T_MAX_BATTERY drop): not launched, the order is
    dropped (the GCS plans again from the new line). Launched: if it still lands inside the new battery limit from its
    launch it flies on unchanged; otherwise, over the uncovered area it leaves the lanes now (up to the cruise layer
    where it is) for its landing point, and on its way out or home it keeps its path; it comes down at the first
    descent clear of the new schedule inside the new limit. Where the way kept lands past the limit (B15 merge,
    `eval_results/b15_merge_20261127/`): cut where it is and at the cruise layer straight to its own `reserve` spot, if that
    route is clear of the new schedule and of the drones the drop gives up (not onto their spots) and is down inside the
    limit less its climbs (`climb_s_per_m`, 07 D227), or at least sooner than the way kept; else the way kept: the first
    clear pad descent, else as planned (`recalled` says it was changed). Before, a piece held for its pad (B15-2) whose
    pad had no gap in time hovered over its climb point until a gap past the limit and ran flat (twin, Q2 dry run, T_MAX
    20 -> 10 min at 300 s: uav_22, 590.2 s). The reserve is the GCS's choice made with every spot taken (`plan`), so two
    recalled drones never share a spot; the nearest free spot, chosen here, put two on one (twin, R_COMM 100, a drop at
    300 s). A pure function of (schedule, route, time, roster, `slack_s`, `climb_s_per_m`), so the drone and the GCS
    agree: both pass the route's own `slack_s` and the climb cost of the same power model."""
    if t_c < r.t0:
        return None
    if t_c >= r.t_down:
        return r
    inp = s.inp
    limit = r.t0 + inp.t_max_s - inp.landing_reserve_s
    if r.t_land <= limit + 1e-6:
        return r
    tm = _timing(s, slack_s)
    legs = r.legs
    cur = next((lg for lg in legs if lg.t0 <= t_c <= lg.t1), None)
    if cur is not None and cur.search:
        # B15-6: braked to a stop (was: cut at t_c with a rest-to-rest profile that had not got there, up to 18 m short at
        # 9 m/s: the scheduled point jumped)
        kept = tuple(lg for lg in legs if lg.t1 < t_c) + (_cut(cur, t_c, inp.a_max_mps2),)
        legs = _home(s, kept, r.cp_in, tm["z_hi"])
    base = replace(r, legs=legs, t_down=math.inf, recalled=True, tag=s.tag)
    if base.spot is not None:
        kept_way = replace(base, t_down=base.t_home)
        if kept_way.t_land <= limit + 1e-6:
            return kept_way
    else:
        chk = _RouteCheck(s, r.sysid, t_c, owner, others, spares, slack_s, 0.0)
        td = math.ceil(max(base.t_home, t_c) / START_DT_S) * START_DT_S
        first_clear = None
        for _ in range(int(max(limit - td, 0.0) / START_DT_S) + int(2.0 * s.ch.period_s / START_DT_S) + 1):
            cand = replace(base, t_down=td)
            if chk.clear(cand, max(t_c, base.t_home), cand.t_land):
                if cand.t_land <= limit + 1e-6:
                    return cand
                first_clear = first_clear or cand
                break
            td += START_DT_S
        kept_way = first_clear or replace(base, t_down=math.ceil(max(base.t_home, t_c) / START_DT_S) * START_DT_S)
    # open ground (B15 merge): its way kept lands past the limit (a pad with no gap in time, or a spot behind lanes it
    # would still fly, cut only on a lane): from where it is straight to its reserve spot if that is down inside the limit
    # less its climbs, else if it lands earlier than the way kept. Not onto a spot a drone the drop gives up lands on
    # 07 D263: a drop during its climb over its pad plans from the top of that climb (before, such a piece kept its way
    # and landed past the new limit: test_residual_waves, a launch time the geofence's climb points moved)
    t_r = max(t_c, r.t_top + 1e-3)
    if r.reserve is not None and t_r < r.t_down and (p := r.pos(s, t_r)) is not None:
        from .land_out import plan as land_out_plan
        gone = tuple(land_out_plan(s, s.changes[-1][3], lambda k: s.pads.get(owner(k)), t_c).values()) \
            if s.changes else ()
        m = inp.min_sep_m
        near = [g for g in gone if g.spot is not None and math.dist(g.spot, r.reserve) < 2.0 * m - 1e-6]
        if all(math.dist(g.spot, r.reserve) >= m - 1e-6 for g in near):
            # beside a given-up drone's spot (one separation, `candidate_spots`' grid) only once that drone is down: two
            # descents at once on neighbouring spots came 23.35 m close (07 D228)
            chk_out = _RouteCheck(s, r.sysid, t_c, owner, tuple(others) + gone, spares, slack_s, 0.0)
            up = lambda n: s.zs + sum(max(0.0, lg.b[2] - lg.a[2]) for lg in n.legs)
            fits = lambda n: (n.t_land <= limit - climb_s_per_m * up(n) + 1e-6 or n.t_land < kept_way.t_land - 1e-6) \
                and all(g.t_land <= n.t_desc + 1e-6 for g in near)
            out = _to_spot(s, r, t_r, p, tm, chk_out, [r.reserve], slack_s, fits,
                           wait_until=max(limit, kept_way.t_land) - tm["spot_descent_s"])
            if out is not None:
                return out
    return kept_way


def _onward(s, r: Excursion, t: float, q) -> tuple[Leg, ...] | None:
    """07 D265: `r`'s legs flown on from `t` (no lane) up to the first leg end from which the straight leg to the spot `q`
    stays inside the geofence (`land_out.reachable`), or None if there is none before its lanes."""
    from .land_out import reachable
    out = tuple(lg for lg in r.legs if lg.t1 <= t)
    for lg in r.legs:
        if lg.t1 <= t:
            continue
        if lg.search:
            return None
        out += (lg,)
        if reachable(s, lg.b[:2], [q]):
            return out
    return None


def _cut(cur: Leg, t: float, a: float) -> Leg:
    """`cur` flown until `t` and then braked to a stop: the same positions up to `t` (its profile is rest to rest, so it is
    shortened to end where the braking does), the whole leg if it is braking already."""
    d = math.dist(cur.a, cur.b)
    if d <= 1e-9:
        return replace(cur, t1=t)
    x = fm.leg_pos(d, cur.v, a, t - cur.t0)
    v = (x - fm.leg_pos(d, cur.v, a, t - cur.t0 - 1e-3)) / 1e-3
    d2 = min(d, x + v * v / (2.0 * a))
    if d2 >= d - 1e-6:
        return cur
    k = d2 / d
    b = tuple(cur.a[i] + k * (cur.b[i] - cur.a[i]) for i in range(3))
    return Leg(cur.t0, cur.t0 + fm.leg_time(d2, cur.v, a), cur.a, b, cur.v, cur.search)


def abort(s, r: Excursion, t_order: float, owner, others=(), slack_s: float = 3.0, sep_m: float = 0.0, taken=()) -> Excursion | None:
    """B15-6: the excursion when its drone is switched off in flight: from `t_order` it leaves its lanes, goes up to the
    cruise layer where it is, and lands on the nearest clear open-ground spot (as the line's switched-off drones, 07 D145).
    None when it is not in the middle of its route (climbing out, or already on its way down: it lands soon as it is) or no
    spot is clear now (asked again)."""
    from .land_out import candidate_spots
    if not r.legs or t_order <= r.t_top or t_order >= r.t_down or (r.spot is not None and t_order >= r.legs[-1].t0):
        return None
    tm = _timing(s, slack_s)
    p = r.pos(s, t_order)
    if p is None:
        return None
    chk = _RouteCheck(s, r.sysid, t_order, owner, others, (), slack_s, sep_m)
    m = max(s.inp.min_sep_m, sep_m)
    return _to_spot(s, r, t_order, p, tm, chk, free_spots(candidate_spots(s), taken, m), slack_s,
                    lambda n: n.t_land <= r.t0 + s.inp.t_max_s)


def _to_spot(s, r: Excursion, t: float, p, tm, chk, spots, slack_s: float, fits, wait_until: float = -math.inf) \
        -> Excursion | None:
    """`r` cut at `t` (where it is, `p`): up to the cruise layer in place, at the cruise layer to the nearest of `spots`
    (SPOTS_TRIED of them) and down there, as 07 D142's land-outs: at once, or (`wait_until`) after waiting over the spot
    on the cruise layer for a descent starting by then, START_DT_S apart; the first route that `fits` and is clear by
    `chk` from `t` to its landing, or None. Shared by `abort` (B15-6, no wait) and `recall`'s open-ground fallback."""
    cur = next((lg for lg in r.legs if lg.t0 <= t <= lg.t1), None)
    kept = tuple(lg for lg in r.legs if lg.t1 <= t)
    here = kept + ((_cut(cur, t, s.inp.a_max_mps2),) if cur is not None else (Leg(r.t_home, t, p, p, 0.0),))
    stop = here[-1].b
    from .land_out import reachable
    near = set(reachable(s, stop[:2], spots))
    # 07 D265: over the apron (its climb over its pad, its way across to the climb point) a spot whose straight leg would
    # cut the apron's corner is reached along its planned way out to the first point a straight leg there stays inside
    # (its climb point at the latest); before, such a spot was left out and a T_MAX recall kept a way home past the limit
    for q in sorted(spots, key=lambda q: math.dist(stop[:2], q))[:SPOTS_TRIED]:
        way = here if q in near else _onward(s, r, t, q)
        if way is None:
            continue
        hl = _home(s, way, q, tm["z_hi"])
        n = replace(_make(s, r.part, r.sysid, r.pad, r.t0, tm, hl, 0.0, q, slack_s, spot=q), t_top=r.t_top, t_cut=t,
                    recalled=True)
        td = n.t_home
        while True:
            c = replace(n, t_down=td)
            if fits(c) and chk.clear(c, t, c.t_land):
                return c
            td = math.ceil((td + 1e-9) / START_DT_S) * START_DT_S
            if td > wait_until + 1e-9:
                break
    return None


def _next_turn(s, view, sysid: int, t: float, t_end: float) -> int | None:
    """`sysid`'s next launch turn not yet flown at `t` (its step, when it passes the gate, is not past) taking off
    before `t_end`, or None. A turn whose take-off time has just passed is still ahead: the drone on its pad is
    launching on it (twin seed 2: uav_14 was PAD_READY at 1651.0 s and took off 2 ms later). `RosterView.turns` never
    ends for a drone in the line, and after the line's last launch no step launches, so the scan stops at `t_end`."""
    for j in view.turns(sysid, 0):
        if s.takeoff_at(j) > t_end:
            return None
        if s.clock.step_time(j) >= t - 1e-9 and s.launches_on(j):
            return j
    return None


def climb_s_per_m(g) -> float:
    """07 D227: battery seconds a metre of climb costs beyond its flight time, from the GCS's power model
    (`models.energy.power`: climbing adds W v_z / eta on top of at least hover; level flight and descent cost hover)."""
    p = getattr(g, "power", None)
    return 0.0 if p is None else p.weight_n / p.climb_eff / p.hover


# ------------------------------------------------------------------ the GCS's planner
@dataclass
class Planner:
    """Run by the GCS each planning cycle (`gcs._conveyor_plan`). Holds the orders it gave (`routes`, by part)."""
    t_search: float                          # the last site appears by then (sites.timing.window_s[1], S12), mission s
    t_end: float                             # mission.duration_s, mission s
    max_parts: int                           # policy.residual_max_drones
    lead_s: float                            # policy.bridge_order_lead_s: order -> launch at the earliest
    slack_s: float                           # policy.bridge_takeoff_slack_s
    refresh_s: float                         # policy.plan_refresh_s: a failed search is retried this often
    rep: Report                              # where and how long it hovers to report (policy, 07 D213)
    end_margin_s: float = 0.0                # policy.residual_end_margin_s: the late wave tells this long before the end
    routes: dict[int, Excursion] = field(default_factory=dict)
    done: set = field(default_factory=set)   # parts flown (or given up)
    _key: tuple | None = None
    _area: Area | None = None
    _parts: list = field(default_factory=list)
    _tried: float = -math.inf
    _sched: object = None
    _t_begin: float = math.inf               # orders are looked for from then (a launch that reaches its lanes in time)
    _logged: bool = False                    # an area has been logged (an empty one is logged only after that)
    _sizing: tuple | None = None             # (lanes, sizing pad, tail s, earliest useful launch, budget s)
    _seen: set = field(default_factory=set)  # parts whose drone has said in its telemetry that it holds the order
    # 07 D242: drones this planner sent down on an open-ground spot, sysid -> (part, spot): the drone took the order
    # (`_seen`) and its planned landing is past. A drone on a piece flies to `spot` and stays there (`fly`: LANDED_OUT
    # is final); a recall is the same function on both sides, and the GCS keeps the recalled route. The GCS knows it
    # from its own orders: a piece that lands out of radio range leaves EXCURSION as the last telemetry heard for good
    # (07 D240), so the GCS took it for a drone that may still launch, kept its turns and gave it none to hand over
    down_out: dict = field(default_factory=dict)
    # 07 D213: orders a bridge took from their drone before the launch (sysid -> (part, route, when)); kept in the
    # route checks until the drone's telemetry shows it dropped the order (`on_bridge`), as 07 D198's replaced bridges
    _yielded: dict = field(default_factory=dict)
    # 07 D220: mission time 0 on the schedule's clock (`Schedule.t_origin`). `t_search` and `t_end` are mission
    # seconds; the GCS plans on the schedule's clock, which the uavsim runner starts at its `t_start` (23 s in
    # FLIGHTS_PENDING row 3), so they are compared as `t_origin` + that. Before, uavsim's sweeps had to land by
    # mission 2400 - t_start and could reach their lanes t_start before the last site appears
    _origin: float = 0.0
    # 07 D223: earlier rounds. When the final round (sized for a launch after the last site appears) cannot fly every
    # lane, the same lanes are also cut into full-battery pieces flown before it, round after round, by drones on their
    # pads; they search whatever has appeared by then. Empty where the final round flies every lane (every 500 m case
    # B12 measured), so nothing changes there
    _early: list = field(default_factory=list)
    _piece_round: list = field(default_factory=list)    # 07 D226: each earlier piece's flight number (from 1)
    _early_until: float = -math.inf          # no earlier piece is ordered from then on (B15-2: the late wave is)
    # B15-2: with earlier pieces, the final round is the late wave: `_late` its chunks of lanes (part -> chunk)
    _late: dict = field(default_factory=dict)
    _late_from: float = math.inf             # the late wave is ordered from then on
    _lanes: list = field(default_factory=list)               # every lane, the farthest patch and lane first
    _late_at: dict = field(default_factory=dict)             # spare -> its late launch (the gap that gives it most time)
    _keep: dict = field(default_factory=dict)                # those the late wave needs (an early flight must be back)
    _looked: dict = field(default_factory=dict)              # part -> lanes it flies just before the last site appears
    _gone: set = field(default_factory=set)                  # parts whose drone was switched off in flight (B15-6)
    _off: dict = field(default_factory=dict)                 # sysid -> when: switched off in flight, not yet sent down
    _rot: int = 0                            # B15-7: candidates the last cycle's effort ran out after
    # emergency dispatch (template S7): the operator's marks, each {x, y, r, t_mark, line, part, done, tried}; `line(t)` is
    # when the line's own footprint is first over the region (None: never). Empty until a mark, so nothing acts before
    _marks: list = field(default_factory=list)
    _em_n: int = 0                           # emergency dispatches ordered so far (their keys: EMERGENCY_KEY + n)

    @classmethod
    def from_scenario(cls, sc) -> "Planner | None":
        p = "policy."
        if not bool(sc.opt(p + "residual", False)):
            return None
        return cls(t_search=float(sc.get("sites.timing.window_s")[1]), t_end=sc.num("mission.duration_s"),
                   max_parts=int(sc.num(p + "residual_max_drones")), lead_s=sc.num(p + "bridge_order_lead_s"),
                   slack_s=sc.num(p + "bridge_takeoff_slack_s"), refresh_s=sc.num(p + "plan_refresh_s"),
                   rep=Report.from_scenario(sc), end_margin_s=sc.num(p + "residual_end_margin_s"))

    def switch_off(self, g, sysid: int, t: float) -> None:
        """B15-6: the panel switched this drone off. An order it has not launched on is dropped (its lanes are open again);
        in flight it is sent down on open ground as soon as a way is clear (`_send_down`), not flown to its end."""
        for k, r in list(self.routes.items()):
            if r.sysid != sysid:
                continue
            if t < r.t0:
                del self.routes[k]
                self._seen.discard(k)
                g._bridge_busy.pop(sysid, None)
            else:
                self._off[sysid] = t
                self._gone.add(k)

    def _send_down(self, g, s, t: float) -> None:
        view = g.turns.view(s)
        for x in list(self._off):
            k, r = next(((k, r) for k, r in self.routes.items() if r.sysid == x), (None, None))
            f = next((y for y in g.fleet.values() if y.sysid == x), None)
            if r is None or f is None or t >= r.t_down or (r.spot is not None and t >= r.legs[-1].t0):
                del self._off[x]                         # it is landing as it is
                continue
            taken = list(br.taken_spots(self._others(g, k)))
            taken += [tuple(y.tel["pos"][:2]) for y in g.fleet.values()
                      if y.tel is not None and y.tel.get("state") in ("LANDING_OUT", "LANDED_OUT")]
            n = abort(s, r, t + self.lead_s, view.owner, self._others(g, k), self.slack_s,
                      g.live.snapshot()["r_safe_m"] + g.buffer, taken)
            if n is None:
                continue
            self.routes[k] = n
            del self._off[x]
            g._switch_out.append((f.name, n))
            g.events.append({"t": t, "ev": "excursion_switch_off", "drone": f.name, "part": k, "t_cut": round(n.t_cut, 2),
                             "spot": [round(c, 1) for c in n.spot], "t_land": round(n.t_land, 1)})

    def mark(self, x: float, y: float, r: float, t: float, line) -> None:
        """The operator marked an emergency region (`gcs.emergency`). `line(t)`: when the line's footprint is first over
        it after t, or None. Acted on from the next planning cycle (`_dispatch`)."""
        self._marks.append({"x": x, "y": y, "r": r, "t_mark": t, "line": line, "part": None, "done": False,
                            "tried": -math.inf})

    def _dispatch(self, g, s, t: float) -> None:
        """Emergency dispatch: the drone the outer search would launch next (`_order`, the same candidates in the same
        order, the same route check: separation, battery, landing reserve, spots, geofence) flies the marked region
        first (`emergency_lane`), if it is over it before the line's footprint (`line`). Tried every `refresh_s` until
        a route is ordered, the line is over the region sooner, or the line is there already; ordered again if its
        drone never took it (a bridge took the drone, or it was not on its pad at the launch)."""
        for m in self._marks:
            if m["done"]:
                continue
            if m["part"] is not None:
                if m["part"] in self.routes or m["part"] in self.done:
                    continue
                m["part"] = None                         # dropped before the launch: look again
            if t - m["tried"] < self.refresh_s:
                continue
            m["tried"] = t
            x, y = m["x"], m["y"]
            line = m["line"](t)
            ev = {"t": t, "ev": "emergency_dispatch", "xy": [round(x, 1), round(y, 1)],
                  "line_over_s": None if line is None else round(line - t, 1)}
            if line is not None and line <= t + 1e-9:
                m["done"] = True
                g.events.append({**ev, "dispatched": False, "why": "line over it"})
                continue
            patches = emergency_lane(self._area, s.inp, x, y, m["r"], geofence.of_schedule(s)) \
                if self._area is not None else []
            if not patches:
                m["done"] = True
                g.events.append({**ev, "dispatched": False, "why": "no lane"})
                continue
            key = EMERGENCY_KEY + self._em_n
            late = []

            def accept(r, x=x, y=y, line=line, late=late):
                eta = over_t(r, x, y)
                if eta is None or (line is not None and eta >= line - 1.0):
                    late.append(eta)
                    return False
                return True

            early = bool(self._early) and t < self._late_from
            pad_by = {v: w - s.landing_budget - s.swap for v, w in self._keep.items()} if early else None
            rot = self._rot
            self._order(g, s, t, parts=[(key, lambda _x, _t0, p=patches: [(p, None)])], search_from=t,
                        land_cap=self._end(), pad_by=pad_by, accept=accept)
            self._rot = rot                              # the regular pieces' rotation is theirs
            r = self.routes.get(key)
            if r is not None:
                self._em_n += 1
                m["part"] = key
                f = next((v for v in g.fleet.values() if v.sysid == r.sysid), None)
                eta = over_t(r, x, y)
                g.events.append({**ev, "dispatched": True, "drone": None if f is None else f.name, "part": key,
                                 "t0": round(r.t0, 2), "eta_s": round(eta - t, 1), "t_over": round(eta, 1)})
            elif late:
                m["done"] = True
                g.events.append({**ev, "dispatched": False, "why": "line sooner",
                                 "eta_s": None if late[0] is None else round(late[0] - t, 1)})

    def order_for(self, sysid: int, t: float) -> Excursion | None:
        return next((r for r in self.routes.values() if r.sysid == sysid and t < r.t0), None)

    def flying(self, skip_sysid: int | None = None) -> tuple[Excursion, ...]:
        """The routes ordered or flying (and those a bridge took, until their drone has dropped them), less
        `skip_sysid`'s: a bridge planned for a drone is not checked against that drone's own sweep order."""
        rs_ = tuple(self.routes.values()) + tuple(r for _k, r, _t in self._yielded.values())
        return tuple(r for r in rs_ if r.sysid != skip_sysid)

    def waiting(self, sysid: int, t: float, lead_s: float) -> int | None:
        """07 D213: the part `sysid` holds an order for that a bridge may still take: its launch is far enough off that
        a bridge order sent now (launch `lead_s` from now at the earliest) reaches the drone first, as 07 D198's
        swap rule. None if it holds none."""
        return next((k for k, r in self.routes.items() if r.sysid == sysid and t + lead_s < r.t0 - lead_s), None)

    def yield_to_bridge(self, g, sysid: int, t: float) -> None:
        """07 D213: a bridge takes this drone. Its sweep order is dropped (the part is planned again) and its
        `_bridge_busy` cleared (the bridge sets its own); the drone drops the order when it takes the bridge."""
        k = self.waiting(sysid, t, 0.0)
        if k is None:
            return
        r = self.routes.pop(k)
        self._seen.discard(k)
        self._yielded[sysid] = (k, r, t)
        g._bridge_busy.pop(sysid, None)
        f = next((x for x in g.fleet.values() if x.sysid == sysid), None)
        g.events.append({"t": t, "ev": "excursion_dropped", "drone": None if f is None else f.name, "part": k,
                         "why": "bridge"})

    def _search(self) -> float:
        return self._origin + self.t_search

    def _end(self) -> float:
        return self._origin + self.t_end

    def _tell_by(self) -> float:
        """B15-5: the late wave's reports are in this long before the mission's end (`policy.residual_end_margin_s`)."""
        return self._end() - self.end_margin_s

    def step(self, g, t: float) -> None:
        s = g.turns.s
        self._origin = float(getattr(s, "t_origin", 0.0))
        if s is not self._sched:
            self._on_schedule(g, s, t)
        for x, (k, r, t_y) in list(self._yielded.items()):     # 07 D213: until its drone shows it dropped the order
            f = next((y for y in g.fleet.values() if y.sysid == x), None)
            tel = None if f is None else f.tel
            if t > r.t_land or (tel is not None and tel["t"] > t_y and tel.get("conv_excursion") != k):
                del self._yielded[x]
        if self._off:
            self._send_down(g, s, t)
        # an order flown and down, or one its drone never took by the launch, leaves the books
        for k, r in list(self.routes.items()):
            f = next((x for x in g.fleet.values() if x.sysid == r.sysid), None)
            if t > r.t_land:
                del self.routes[k]
                self.done.add(k)
                if r.spot is not None and k in self._seen:
                    self.down_out[r.sysid] = (k, tuple(r.spot))      # 07 D242
            elif f is not None and f.tel is not None and f.tel.get("conv_excursion") == k:
                self._seen.add(k)
            elif k not in self._seen and f is not None and f.tel is not None and \
                    ((t >= r.t0 and f.tel.get("on_ground")) or (t < r.t0 and not f.tel.get("on_ground"))):
                # never taken: on its pad at the launch, or flying (its own turn) before it; the part is planned again
                g.events.append({"t": t, "ev": "excursion_dropped", "drone": f.name, "part": k,
                                 "why": "on its pad at the launch" if t >= r.t0 else "airborne before the launch"})
                del self.routes[k]
                g._bridge_busy.pop(r.sysid, None)
        if self._marks and s.successor is None:          # emergency dispatch: only after an operator's mark
            self._dispatch(g, s, t)
        if self._early and self._area is not None:                # 07 D223, B15-2: the two waves
            if s.successor is None and t - self._tried >= self.refresh_s:
                self._tried = t
                if t < self._late_from:
                    self._order_early(g, s, t)
                else:
                    self._order_late(g, s, t)
            return
        if t < self._t_begin or self._area is None or not self._parts:
            return
        final = [k for k in list(self.done) + list(self.routes) if k < EARLY_KEY]
        if s.successor is not None or len(final) >= len(self._parts):
            return
        if t - self._tried < self.refresh_s:
            return
        self._tried = t
        self._order(g, s, t)

    def _on_schedule(self, g, s, t: float) -> None:
        """A new schedule (a panel change, a T_MAX_BATTERY drop, the next line): recall what flies, recompute the area."""
        old = self._sched
        self._sched = s
        view = g.turns.view(s)
        # only a T_MAX_BATTERY drop recalls what flies (as the drone does, `on_tmax`): a sweep turn moves no slot into
        # the uncovered area and no launch or landing on the apron, and a change of R_COMM or R_SAFE keeps the line in
        # force until it is flown out (the GCS orders nothing while a successor waits)
        if old is not None and self.routes and s.inp.t_max_s < old.inp.t_max_s - 1e-6:
            for k, r in list(self.routes.items()):
                r2 = recall(s, r, t, view.owner, slack_s=r.slack_s, climb_s_per_m=climb_s_per_m(g))   # as `on_tmax`
                g.events.append({"t": t, "ev": "excursion_recalled_gcs", "part": k, "dropped": r2 is None})
                if r2 is None:
                    del self.routes[k]
                    g._bridge_busy.pop(r.sysid, None)
                else:
                    self.routes[k] = r2
                    g._bridge_busy[r.sysid] = r2.ready_s(s)
        key = (s.ch, s.inp)
        if key == self._key:
            return
        self._key = key
        self._area = uncovered(s.ch, s.inp)
        pat = lanes(self._area, s.ch, s.inp)
        pads = list(s.pads.values())
        self._parts = []
        self._early = []
        self._late, self._late_from, self._lanes, self._keep = {}, math.inf, [], {}
        self._late_at, self._looked = {}, {}
        if pat and pads:
            tm = _timing(s, self.slack_s)
            pad = max(pads, key=lambda q: math.dist(q, self._area.xy(self._area.width, 0.0)))   # the farthest: a bound
            _fly, to_first = duration_s(s, pat, pad, self.slack_s, rep=self.rep)
            launch = self._search() - to_first                # the earliest launch that searches after the last site
            # launch -> back over a climb point, within the battery and the mission, less the way down: onto an
            # open-ground spot straight from the cruise layer when there is one (late in the run the apron is still
            # the line's: it lands a drone every period until about 3000 s, twin R_COMM 50, so every excursion so far
            # came down on a spot); else onto its pad after up to a period waiting over the point for a gap. `plan`
            # still tries its pad first and checks the real landing
            from .land_out import candidate_spots
            tail = tm["spot_descent_s"] if candidate_spots(s) else \
                tm["drop_s"] + tm["pad_descent_s"] + tm["land_hold_s"] + s.ch.period_s
            budget = min(s.inp.t_max_s - s.inp.landing_reserve_s, self._end() - launch) - tail
            self._parts = split(s, pat, pad, self.slack_s, max(budget, 0.0), self.max_parts, rep=self.rep,
                                climb_s_per_m=climb_s_per_m(g))
            self._t_begin = launch - self.lead_s - 2.0 * self.refresh_s
            self._sizing = (pat, pad, tail, launch, budget)
            self._early = []
            if sum(len(seg) for part in self._parts for seg in part) < sum(len(q) for q in pat):     # 07 D223
                self._size_waves(g, s, t, view, pat, pad, tail)
        self.done = {k for k in self.done if k < 0}
        if not self._area.open and not self._logged:
            return                                       # nothing uncovered (R_COMM 100): the flight is as before
        self._logged = True
        g.events.append({"t": t, "ev": "residual_area", "tag": s.tag, "r_comm_m": s.inp.r_comm_m,
                         "r_safe_m": s.inp.r_safe_m, "t_max_s": round(s.inp.t_max_s, 1),
                         "area_m2": round(self._area.area_m2, 1), "left_out_m2": round(self._area.left_out_m2, 1),
                         "patches": len(pat), "lanes": sum(len(p) for p in pat), "search_m": round(search_m(pat), 1),
                         "parts": len(self._parts),
                         "lanes_flown": sum(len(seg) for part in self._parts for seg in part)})

    def _others(self, g, skip: int | None = None) -> tuple:
        return tuple(g.bridges.values()) + tuple(g.switch_routes.values()) + \
            tuple(r for k, r in self.routes.items() if k != skip) + tuple(r for _k, r, _t in self._yielded.values())

    def _full(self, s, tail: float) -> float:
        return s.inp.t_max_s - s.inp.landing_reserve_s - tail

    def _run(self, s, left, pad, t0: float, full: float, k: float) -> tuple[list, float, float] | None:
        """The longest run of `left` from its first lane that a drone launched at `t0` can fly from when the last site has
        appeared (or from when it gets there) and tell in time (`_tell_by`), inside its battery, in the direction that
        ends nearest home; when that final pass starts; the metres of its lanes. None if not one lane fits."""
        best = None
        for n in range(1, len(left) + 1):
            c = final_orientation(s, left[:n], pad, self.slack_s, rep=self.rep)
            z = sizing(s, c, pad, self.slack_s, rep=self.rep, climb_s_per_m=k)
            t_fin = max(self._search(), t0 + z.to_first_s)
            if t_fin + z.report_s > self._tell_by() or (t_fin - t0 - z.to_first_s) + z.total_s > full:
                break
            best = (c, t_fin, sum(math.dist(p, q) for _pi, (p, q) in c))
        return best

    def _options(self, s, left, pad, t0: float, full: float, k: float) -> list[tuple[list, float, float]]:
        """B15-2: the chunks a drone launched at `t0` could fly in the late wave, each a run of neighbouring open lanes of
        one patch (`_run`; a run across two patches flies through the cruise layer or across the line's own area). First
        the farthest whose lanes are at least half the longest's (BUSY_FRACTION for a drone launched too late for more than one
        far lane: it takes many near ones instead), then the others, longest first."""
        order = {_lane_key(it): i for i, it in enumerate(self._lanes)}
        runs, cur = [], []
        for it in left:
            if cur and (it[0] != cur[-1][0] or order[_lane_key(it)] != order[_lane_key(cur[-1])] + 1):
                runs.append(cur)
                cur = []
            cur = cur + [it]
        if cur:
            runs.append(cur)
        # each run from its far end and, where that differs, from its near end
        got = []
        for r in runs:
            for lanes_ in (r, r[::-1]) if len(r) > 1 else (r,):
                q = self._run(s, lanes_, pad, t0, full, k)
                if q is not None and all({_lane_key(i) for i in q[0]} != {_lane_key(i) for i in o[0]} for o in got):
                    got.append(q)
        if not got:
            return []
        longest = max(q[2] for q in got)
        late = min(q[1] for q in got) > self._search() + 1e-9        # launched too late to be there when the last site appears
        share = BUSY_FRACTION if late else 0.5
        first = next(q for q in got if q[2] >= share * longest)      # `left` is the farthest first
        return [first] + sorted((q for q in got if q is not first), key=lambda q: -q[2])

    def _take(self, s, left, pad, t0: float, full: float, k: float) -> tuple[list, float] | None:
        """The chunk a drone launched at `t0` would fly (the first of `_options`), and when its final pass starts."""
        got = self._options(s, left, pad, t0, full, k)
        return (got[0][0], got[0][1]) if got else None

    def _size_waves(self, g, s, t: float, view, pat, pad, tail: float) -> None:
        """B15-2: the outer search in two waves. A drone on an excursion rarely flies twice: the apron is the line's, and
        most of its pads have a gap to land on or to launch from only every few hundred seconds, so most came down on
        open ground, where they stay, and what was left for the sites that appear late was little (twin, 07 D228: 2 to
        4 of 29 lanes flown after the last site). So the spares are kept for a late wave: the first launch each pad
        allows (`_keep`) from `_late_from` on, each drone flying the farthest lanes nobody else will (`_take`) after the
        last site has appeared, and the time before that over the same lanes. The early wave flies every lane once from
        the start; a drone the late wave needs flies it only if it lands back on its pad in time for its late launch,
        one it does not need (the pads that allow no launch in time) may end on open ground."""
        k = climb_s_per_m(g)

        def far(seg):
            return math.dist(((seg[0][0] + seg[1][0]) / 2.0, (seg[0][1] + seg[1][1]) / 2.0), s.inp.gcs_xy)

        pat = [p if far(p[0]) >= far(p[-1]) else [(q, o) for o, q in reversed(p)] for p in pat]
        pat.sort(key=lambda p: -far(p[0]))
        self._lanes = flat = _flat(pat)
        full = self._full(s, tail)
        window = self._tell_by() - self._search()
        # a launch from then on can tell what it finds up to the mission's end, less a share of the window at most
        self._late_from = self._end() - full - LATE_EARLY_FRACTION * window
        self._early_until = self._late_from
        sep = g.live.snapshot()["r_safe_m"] + g.buffer
        spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
        # each spare's late launch: of the gaps its pad allows, the choice that leaves them together the most time over
        # their lanes after the last site has appeared; two launches a take-off, a way out of the apron and a planning
        # cycle apart
        tm = _timing(s, self.slack_s)
        apart = tm["climb_s"] + fm.leg_time(s.inp.min_sep_m, s.inp.v_max_mps, s.inp.a_max_mps2) + self.refresh_s
        gaps = {}
        for x in spares:
            z = sizing(s, flat[-1:], s.pads[x], self.slack_s, rep=self.rep, climb_s_per_m=k)
            back = z.total_s - z.to_first_s - z.report_s
            t0 = max(t, self._late_from)
            gaps[x] = []
            while True:
                t0 = earliest_launch(s, x, t0, view.owner, (), (), self.slack_s, sep, until=self._end())
                if t0 is None or t0 + z.to_first_s >= self._tell_by():
                    break
                v = min(self._tell_by(), t0 + full - back) - max(self._search(), t0 + z.to_first_s)
                if v > 0.0:
                    gaps[x].append((v, t0))
                t0 += 0.5 * s.ch.period_s                # past this gap (at most one a line period)
            gaps[x] = sorted(gaps[x], key=lambda p: (-p[0], p[1]))[:LAUNCH_GAPS]
        self._late_at = _assign(gaps, apart)
        pieces = self._forecast(s, self._late_at, flat, full, k)
        left = _less(flat, pieces)

        # the early wave: the fewest pieces that leave `EARLY_WAIT_PERIODS` line periods to wait for a landing gap, as
        # equal as they cut
        def early_s(chunk):
            return sizing(s, chunk, pad, self.slack_s, rep=self.rep, climb_s_per_m=k).total_s

        budget = min(full - EARLY_WAIT_PERIODS * s.ch.period_s, self._late_from - t)
        m = len(split(s, pat, pad, self.slack_s, max(budget, 0.0), len(flat), rep=self.rep, climb_s_per_m=k))
        self._early = [_regroup(c) for c in balance(flat, m, early_s)] if m else \
            split(s, pat, pad, self.slack_s, max(full, 0.0), len(s.pads), rep=self.rep, climb_s_per_m=k)
        self._piece_round = [1] * len(self._early)
        # a drone is kept for the late wave where its chunk there is at least half an early piece
        half = 0.5 * min(sizing(s, _flat(p), pad, self.slack_s, rep=self.rep).lanes_s for p in self._early) \
            if self._early else 0.0
        self._keep = {x: self._late_at[x] for x, (c, _t) in pieces.items()
                      if sizing(s, c, pad, self.slack_s, rep=self.rep).lanes_s >= half}
        g.events.append({"t": t, "ev": "residual_early", "parts": len(self._early),
                         "lanes_flown": sum(len(seg) for part in self._early for seg in part),
                         "until": round(self._early_until, 1),
                         "late_launch": {x: round(v, 1) for x, v in self._late_at.items()},
                         "late_lanes": {x: len(c) for x, (c, _t) in pieces.items()},
                         "late_needs": sorted(self._keep), "late_lanes_left": len(left),
                         "early_s": [round(early_s(_flat(p)), 1) for p in self._early]})

    def _forecast(self, s, at: dict, left, full: float, k: float) -> dict:
        """The chunks the drones of `at` (drone -> launch) would take of `left`, in order of their launches."""
        out, left = {}, list(left)
        for x in sorted(at, key=lambda x: (at[x], x)):
            got = self._take(s, left, s.pads[x], at[x], full, k) if left else None
            if got is not None:
                out[x] = got
                left = _less(left, {x: got})
        return out

    def _order_early(self, g, s, t: float) -> None:
        """07 D223: order the earlier pieces. 07 D226: each piece flies again as soon as its last flight is down. B15-2:
        by the drones the late wave needs if they are back on their pads, charged, for their late launch; by the others
        wherever they land."""
        if len(self._piece_round) != len(self._early):
            self._piece_round = [1] * len(self._early)
        parts = []
        for i, piece in enumerate(self._early):
            if EARLY_KEY * self._piece_round[i] + i in self.done:
                self._piece_round[i] += 1
            parts.append((EARLY_KEY * self._piece_round[i] + i, lambda x, t0, p=piece: [(p, None)]))
        self._order(g, s, t, parts=parts, search_from=t, land_cap=self._end(),
                    pad_by={x: v - s.landing_budget - s.swap for x, v in self._keep.items()})

    def _order_late(self, g, s, t: float) -> None:
        """B15-2: the late wave (`_size_waves`): a launch the apron allows now takes the farthest lanes not yet taken."""
        k = climb_s_per_m(g)
        full = self._full(s, self._sizing[2])
        for i in [i for i in self._late if i not in self.routes and i not in self.done or i in self._gone]:
            del self._late[i]                            # an order dropped (or its drone switched off): its lanes are open
            self._looked.pop(i, None)
        taken = {_lane_key(item) for c in self._late.values() for item in c}
        left = [item for item in self._lanes if _lane_key(item) not in taken]
        if not left:
            return
        from .land_out import candidate_spots
        pts = candidate_spots(s)
        waiting = self._waiting(g, s, t)
        looked = {_lane_key(item) for q in self._looked.values() for item in q}

        def tries(x, t0):
            if t0 + self.refresh_s < waiting.get(x, -math.inf):
                return                                   # a later gap leaves it more time over its lanes
            pad = s.pads[x]
            cpts = land_out_climb_points(s, pad)       # 07 D263
            cp = min(cpts, key=lambda q: math.dist(q, pad)) if cpts else pad
            opts = self._options(s, left, pad, t0, full, k)[:RUNS_TRIED]
            done = set()
            # the longest of each run, then shorter ones (a route that misses its deadline, or meets a drone in its way)
            for cut in SHORTER_TRIED:
                for c, _t, _m in opts:
                    n = len(c) - cut
                    if n < 1:
                        continue
                    part = c[:n] if math.dist(c[0][1][0], s.inp.gcs_xy) >= math.dist(c[-1][1][1], s.inp.gcs_xy) else c[-n:]
                    keys = frozenset(_lane_key(i) for i in part)
                    if keys in done:
                        continue
                    done.add(keys)
                    got = self._run(s, part, pad, t0, full, k)
                    if got is None:
                        continue
                    # the lanes no drone is left to fly after the last site: flown just before it
                    rest = _less(left, {x: got})
                    after = self._forecast(s, {y: v for y, v in waiting.items() if y != x}, rest, full, k)
                    rest = [it for it in _less(rest, after) if _lane_key(it) not in looked]
                    last = None
                    for others in ([rest, []] if rest else [[]]):
                        look, seen = with_first_look(s, got[0], pad, t0, got[1], self.slack_s, cp, others)
                        if look != last:
                            yield look, (got[0], seen)
                        last = look

        used = set(self._late) | set(self.routes) | set(self.done)
        key = next(i for i in range(len(used) + 1) if i not in used)
        self._order(g, s, t, parts=[(key, tries)], search_from=t, report_by=self._tell_by())

    def _waiting(self, g, s, t: float) -> dict:
        """The spares that still have their late launch before them (drone -> when): not one that is lost, has a battery
        fault, is down on open ground, flies a late chunk already or holds a turn of the line; one bridging only once it
        is ready again. Asked every cycle, so a drone lost or taken for the line after the waves were sized (B15-5: its
        lanes were kept for it and flown by nobody) is not counted on."""
        by = {f.sysid: f for f in g.fleet.values()}
        flown = {r.sysid for i, r in self.routes.items() if i in self._late}
        view = g.turns.view(s)
        out = {}
        for x, v in self._late_at.items():
            f = by.get(x)
            if x in flown or x in self.down_out or f is None or f.tel is None or f.lost or f.battery_fault \
                    or f.tel.get("state") in ("LANDING_OUT", "LANDED_OUT"):     # 07 D242: down out of range too
                continue
            ready = max(v, g._bridge_busy.get(x, -math.inf))
            if ready < t - 2.0 * s.ch.period_s or _next_turn(s, view, x, t, self._end()) is not None:
                continue                                 # its launch went by, or the line has it
            out[x] = max(ready, t)
        return out

    def _order(self, g, s, t: float, parts=None, search_from: float | None = None, land_cap: float = math.inf,
               pad_by: dict | None = None, report_by: float | None = None, accept=None) -> None:
        """`parts` (07 D223, B15-2): (key, f) of the earlier pieces or the late wave, f(drone, earliest launch) giving the
        patches to try in turn (and the lanes the late wave counts as taken by them); None: the final round's `_parts`.
        `pad_by`: drones that must be back on their pads, not on open ground, by then. `report_by`: as `plan`'s.
        `accept(route)`: the emergency dispatch's test of a checked route (False: the next candidate is tried)."""
        view = g.turns.view(s)
        spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
        by_sysid = {f.sysid: f for f in g.fleet.values()}
        sep = g.live.snapshot()["r_safe_m"] + g.buffer
        busy = {r.sysid for r in self.routes.values()} | set(self._yielded)
        # 07 D213: a spare is the bridge planner's (`gcs._conveyor_bridges`): one is taken only while another stays free
        # for a bridge. Free: reporting, not lost, no battery fault, no bridge or sweep order, not busy after one. Before,
        # the spares were taken first, and at fleet 20 the only spare was ordered at 1651 s for a 1928 s launch: a drone
        # lost after 1651 s had no bridge (twin, R_COMM 50 seed 1, relay switched off at 1700 s: connectivity 83.47 %
        # without B12, 79.61 % with it)
        bridging = {r.sysid for r in g.bridges.values()}
        free = set()
        for x in spares:
            f = by_sysid.get(x)
            if f is None or f.tel is None or f.lost or f.battery_fault or x in busy or x in bridging \
                    or t < g._bridge_busy.get(x, -math.inf) or f.tel.get("state") in ("LANDING_OUT", "LANDED_OUT"):
                continue                                 # B15-2: one down on open ground is no bridge (its battery is spent)
            free.add(x)
        # open-ground spots taken: by the routes the GCS holds, by drones down or landing there, and by the drones a
        # T_MAX_BATTERY drop gave up (`land_out.plan`, as `bridge.recall` counts them)
        from . import land_out as lo
        taken = list(br.taken_spots(self._others(g)))
        taken += [tuple(f.tel["pos"][:2]) for f in g.fleet.values()
                  if f.tel is not None and f.tel.get("state") in ("LANDING_OUT", "LANDED_OUT")]
        drop = last_drop(s.changes)
        if drop is not None:
            taken += [tuple(r.spot) for r in lo.plan(s, drop[3], lambda j: s.pads.get(view.owner(j)),
                                                       drop[1]).values()]
        # 07 D213's spare for a bridge is kept (B15-2) until the line's last launches: from then on it only flies itself out
        bridge_spare = parts is None or s.line_end_t is None or t < s.line_end_t - 2.0 * s.ch.period_s
        cands, nxts = [], {}
        for x in s.fleet_sysids:
            f = by_sysid.get(x)
            if f is None or f.tel is None or f.lost or f.battery_fault or x in busy:
                continue
            if not f.tel["on_ground"] or f.tel.get("state") != "PAD_READY" or t < g._bridge_busy.get(x, -math.inf):
                continue
            rh = f.tel.get("roster_h")
            if rh is None or rh < t - g.t_eff / 2.0:
                continue                                 # it does not hear the GCS
            if bridge_spare and x in spares and not free - {x}:
                continue                                 # 07 D213: the last free spare stays for a bridge
            nxt = _next_turn(s, view, x, t, self._end())
            if nxt is not None and s.ch.apron_mode == "overlap":
                # 07 D236: on an overlap apron a piece lands on open ground and strands the drone's later turns, and no
                # other pad may take them beside the landing then (`Schedule.pad_fits`); the turn flew empty and cut the
                # line (twin, R_COMM 100 + R_SAFE 15 on the 1 km mirror: entries 16 and 32 lost, route to the mast
                # 0.823 -> 0.611). A drone with a turn left takes no piece there
                continue
            cands.append(x)
            nxts[x] = nxt
        # 07 D213: drones with no turn left first, then spares, then drones that land before their next turn
        cands.sort(key=lambda x: (nxts[x] is not None, x in spares, x))
        final_any = any(k < EARLY_KEY for k in list(self.routes) + list(self.done))
        if parts is None and cands and not final_any and self._sizing is not None:
            # the pieces were sized for a launch when the last site appears; the apron may allow one only later (the
            # line lands a drone every period until it unwinds): size them for the first launch it allows
            pat, pad, tail, launch, budget = self._sizing
            t_l = earliest_launch(s, cands[0], max(t + self.lead_s, launch), view.owner, self._others(g), (),
                                  self.slack_s, sep, until=self._end())
            if t_l is not None:
                b2 = min(s.inp.t_max_s - s.inp.landing_reserve_s, self._end() - t_l) - tail
                if b2 < budget - 1e-6:
                    self._parts = split(s, pat, pad, self.slack_s, max(b2, 0.0), self.max_parts, rep=self.rep,
                                      climb_s_per_m=climb_s_per_m(g))
                    self._sizing = (pat, pad, tail, launch, b2)
                    g.events.append({"t": t, "ev": "residual_resized", "first_launch": t_l, "budget_s": round(b2, 1),
                                     "parts": len(self._parts),
                                     "lanes_flown": sum(len(seg) for part in self._parts for seg in part)})
        meter = Meter(PLAN_BLOCKS)
        if parts is not None and cands:                  # B15-7: the candidates the last cycle's effort did not reach first
            n = self._rot % len(cands)
            cands = cands[n:] + cands[:n]
        tried = 0
        for k, f_tries in (parts if parts is not None else
                           [(i, lambda x, t0, c=c: [(c, None)]) for i, c in enumerate(self._parts)]):
            if k in self.routes or k in self.done:
                continue
            for x in list(cands):
                if parts is not None and meter.spent():
                    break
                tried += 1
                if bridge_spare and x in spares and not free - {x}:
                    continue                             # 07 D213: another piece this cycle took the other spare
                nxt = nxts[x]
                land_by = min(self._end(), land_cap) if report_by is None else math.inf      # B15-2: late wave
                pad_only = pad_by is not None and x in pad_by        # B15-2: the late wave needs this drone
                if pad_only:
                    land_by = min(land_by, pad_by[x])
                if nxt is not None:
                    land_by = min(land_by, s.takeoff_at(nxt) - s.landing_budget - s.swap)
                r = chunk = None
                for patches, chunk in f_tries(x, t + self.lead_s):
                    # 07 D224: each turn from its owner's pad only; the GCS gives no turn to a drone whose flight would
                    # pass this route (`gcs._excursion_block`)
                    r = plan(s, k, patches, x, t + self.lead_s, view.owner, self._others(g), (), self.slack_s,
                             search_from=self._search() if search_from is None else search_from, land_by=land_by,
                             sep_m=sep, taken=taken, rep=self.rep,
                             # 07 D223: an earlier piece takes a launch before the next planning cycle or waits for it (a
                             # search to the landing deadline cost minutes of wall time per cycle, twin)
                             launch_by=math.inf if parts is None else t + self.lead_s + self.refresh_s,
                             climb_s_per_m=climb_s_per_m(g), pad_only=pad_only,
                             report_by=math.inf if report_by is None else report_by,
                             meter=None if parts is None else meter)
                    if r is not None or (parts is not None and meter.spent()):
                        break
                if r is None:
                    continue
                if nxt is not None and (s.takeoff_at(nxt) < r.ready_s(s) or r.spot is not None):
                    # W9.2 F5 (07 D240): a drone with a turn left takes only a piece that brings it back to its pad: on
                    # an open-ground spot it never launches again and its turn flies empty (twin, R_COMM 50 seed 1 after
                    # a T_MAX drop: uav_14, handed entry 21 at the drop, landed out at 1631 s; entry 21 at 1981 s never
                    # flew, no bridge, route to the mast 0.94 -> 0.38 from 2000 s)
                    continue
                if accept is not None and not accept(r):
                    continue
                self.routes[k] = r
                g._bridge_busy[x] = r.ready_s(s)
                cands.remove(x)
                free.discard(x)
                if chunk is not None:
                    self._late[k], self._looked[k] = chunk
                if r.spot is not None:                   # the next piece ordered this cycle lands elsewhere: the
                    taken.append(tuple(r.spot))          # route check does not see a drone already down on its spot
                if r.reserve is not None and r.reserve != r.spot:
                    taken.append(tuple(r.reserve))       # B15 merge: its reserve spot is no one else's
                g.events.append({"t": t, "ev": "excursion_ordered", "drone": by_sysid[x].name, **r.as_dict()})
                break
            else:
                g.events.append({"t": t, "ev": "excursion_none", "part": k, "candidates": len(cands)})
            if parts is not None and meter.spent():
                g.events.append({"t": t, "ev": "excursion_effort", "part": k, "tried": tried})
                break
        self._rot = self._rot + max(tried, 1) if parts is not None and meter.spent() else 0


# ------------------------------------------------------------------ on board
def on_order(ag, r: Excursion, t: float) -> None:
    """The GCS orders this drone to fly an excursion. Taken only if it is for this drone, it reaches it before the
    launch (less the dead time), the drone is on its pad and charged, flies no bridge or other excursion, and holds no
    turn before it is ready again."""
    if r.sysid != ag.sysid or ag.conv_excursion is not None or ag.conv_bridge is not None:
        return
    if ag.state != "PAD_READY" or t > r.t0 - ag.cfg.response_delay:
        ag.events.append({"t": t, "ev": "excursion_refused", "drone": ag.name, "part": r.part,
                          "why": "late" if ag.state == "PAD_READY" else ag.state})
        return
    s = ag.conv
    e = ag.conv_entry
    if e is not None and s.takeoff_at(e) < r.ready_s(s):
        ag.events.append({"t": t, "ev": "excursion_refused", "drone": ag.name, "part": r.part, "why": "turn"})
        return
    ag.conv_excursion = r
    ag.events.append({"t": t, "ev": "excursion_taken", "drone": ag.name, **r.as_dict()})


def on_switch(ag, n: Excursion, t: float) -> bool:
    """B15-6: the GCS's way down for a drone switched off on this excursion, over the panel's channel. Taken only if it
    still flies that excursion and the route has not changed under it yet."""
    r = ag.conv_excursion
    if r is None or r.part != n.part or ag.conv_out is not None or ag.state != "EXCURSION" \
            or t > n.t_cut - ag.cfg.response_delay:
        return False
    ag.conv_excursion = n
    return True


def on_bridge(ag, t: float) -> None:
    """07 D213: the drone took a bridge on its pad (`agent._on_bridge`): the bridge wins over a sweep order it holds
    and has not flown (the GCS dropped that order when it ordered the bridge, `Planner.yield_to_bridge`)."""
    r = ag.conv_excursion
    if r is None or ag.state != "PAD_READY":
        return
    ag.conv_excursion = None
    ag.events.append({"t": t, "ev": "excursion_dropped", "drone": ag.name, "part": r.part, "why": "bridge"})


def on_tmax(ag, new, t_c: float, t: float) -> None:
    """A live T_MAX_BATTERY drop seen by the drone (`agent._conveyor_tmax`): the same `recall` as the GCS."""
    r = ag.conv_excursion
    r2 = recall(new, r, t_c, ag._roster_view().owner, slack_s=r.slack_s, climb_s_per_m=climb_s_per_m(ag))
    ag.events.append({"t": t, "ev": "excursion_recalled", "drone": ag.name, "part": r.part, "dropped": r2 is None,
                      **({} if r2 is None else {"t_land": round(r2.t_land, 2)}),
                      **({"spot": [round(c, 1) for c in r2.spot]} if r2 is not None and r2.spot is not None else {})})
    ag.conv_excursion = r2


def fly(ag, t: float, own, pos, beacons):
    """Fly the excursion: the autopilot's take-off at the launch, up to the cruise layer, the lanes, home at the cruise
    layer, the landing as any lander's. Led by the dead time as on the clock; every command through the safety layer
    on what it hears (out of range it hears only the drones near it)."""
    r, s = ag.conv_excursion, ag.conv
    z0 = float(ag.home[2])
    pad = (float(ag.home[0]), float(ag.home[1]))
    if own.on_ground and r.spot is not None and ag.state in ("LANDING_OUT", "LANDED_OUT"):
        if ag.state != "LANDED_OUT":                    # down on open ground (07 D142): it stays there
            ag._go("LANDED_OUT", t, "touchdown_out")
            ag.conv_entry = None
            ag.events.append({"t": t, "ev": "excursion_landed_out", "drone": ag.name, "part": r.part,
                              "xy": [round(float(pos[0]), 1), round(float(pos[1]), 1)]})
        ag._telemetry(t, own)
        return None
    if own.on_ground:
        if ag.state in ("LANDING", "EXCURSION") or (ag.state == "TAKEOFF" and t > r.t_top):
            ag._go("CHARGING", t, "touchdown")
            ag.conv_excursion = None
            ag._conv_ready = t + s.swap
            ag.conv_entry = ag._conv_next(ag._conv_ready, ag._conv_last)
            ag.events.append({"t": t, "ev": "excursion_down", "drone": ag.name, "part": r.part})
            ag._telemetry(t, own)
            return None
        if ag.state != "TAKEOFF":
            ag._go("TAKEOFF", t, "excursion")
            ag.events.append({"t": t, "ev": "excursion_launch", "drone": ag.name, "part": r.part})
    elif ag.state == "TAKEOFF" and float(pos[2]) - z0 >= s.inp.takeoff_handoff_m - ag.HANDOFF_TOL_M:
        ag._go("EXCURSION", t, "airborne")
    ag.task = None
    lead = ag.cfg.response_delay
    if r.spot is not None and r.legs and ag.conv_out is None and t + lead >= r.legs[-1].t0:
        # its last leg and the landing on open ground are 07 D142's (the same path as `land_out.route_pos` flies, as a
        # recalled bridge's, 07 D175): handed to that route, so the uavsim runner lands it on the spot (`conv_out`)
        from .land_out import Route as OutRoute
        lg = r.legs[-1]
        ag.conv_out = OutRoute(r.part, lg.t0, r.pad, 0.0, lg.a[:2], r.spot, lg.t1 - lg.t0, r.z, r.descent_s)
        ag.events.append({"t": t, "ev": "excursion_to_spot", "drone": ag.name, "part": r.part,
                          "spot": [round(c, 1) for c in r.spot]})
    dest = r.spot or pad                                 # where it touches down: past its planned touchdown, there
    p = r.pos(s, t + lead) or (dest[0], dest[1], 0.0)
    nx = r.pos(s, t + lead + 0.5) or (dest[0], dest[1], 0.0)
    down = t + lead >= r.t_desc
    if down and ag.state == "EXCURSION":
        ag._go("LANDING" if r.spot is None else "LANDING_OUT", t, "excursion_home")
    target = np.array([p[0], p[1], z0 + p[2]])
    ff = (np.array(nx) - np.array(p)) / 0.5
    pred = pos + np.asarray(own.vel, float) * lead
    v_des = ff + ag.CONV_GAIN * (target - pred)
    hs = float(np.hypot(v_des[0], v_des[1]))
    if hs > ag.cfg.v_max:
        v_des[:2] *= ag.cfg.v_max / hs
    on_final = down and math.dist(pos[:2], dest) < 1.0
    if on_final:
        h = float(pos[2]) - (z0 if r.spot is None else ag._ground(pos[0], pos[1]))
        v_des[2] = -min(ag.cfg.descent_max, max(0.3, 0.5 * h))
    v_des[2] = max(-ag.cfg.descent_max, min(ag.cfg.climb_max, v_des[2]))
    landing = ag.state in ("LANDING", "TAKEOFF", "LANDING_OUT")
    floor = -1e9 if landing else ag._floor(pos[0], pos[1], ag._look_r())
    ag.conv_slot = ("excursion", None, "sweep")
    sp = ag.safety.filter(t, ag.sysid, pos, v_des, beacons, floor, landing=landing, on_final=on_final,
                          floor_margin=ag.cfg.clearance, v_now=own.vel, v_cap=ag.cfg.v_max,
                          own_landing=ag.state in ("LANDING", "LANDING_OUT"),
                          own_endurance_s=own.battery_j / max(ag.power.hover, 1e-6), tag="excursion")
    ag._record(t, own)
    ag._telemetry(t, own)
    return sp
