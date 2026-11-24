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

What it finds is reported as any find (07 D194: re-sent until its image is in at the GCS); out of range on the patch,
the drone carries it home and it is delivered as it comes back in range over the apron."""
from __future__ import annotations

import functools
import math
import time
from dataclasses import dataclass, field, replace

import numpy as np

from . import bridge as br
from . import formation as fm

CELL_FRACTION = 0.25       # grid cell side as a fraction of the camera footprint along track (a resolution)
SLOT_SAMPLES = 4           # chain points sampled per slot for coverage (a resolution)
START_DT_S = 1.0           # launch and descent times tried this far apart (as bridge.START_DT_S)
PATCH_MIN_FRAMES = 0.5     # a patch smaller than this many camera frames is left out (a speck between two samples)
EARLY_KEY = 10_000         # 07 D223: part keys of the earlier rounds are EARLY_KEY x round + piece (the final round's are
#                            0, 1, ...); a book-keeping offset, not a world value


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


# ------------------------------------------------------------------ the route
@dataclass(frozen=True)
class Leg:
    t0: float
    t1: float
    a: tuple[float, float, float]            # (x, y, height above its pad)
    b: tuple[float, float, float]
    v: float                                 # speed cap on the leg (rest to rest)
    search: bool = False                     # over the uncovered area at the search layer
    rv: bool = False                         # 07 D229: part of a rendezvous with the line (its wait or ride)


@dataclass(frozen=True)
class Excursion:
    """One drone's flight over part of the uncovered area. The apron is where the line is busiest (a launch and a
    landing every period, returning drones holding over their pads on the return layer), so near it the excursion
    keeps to the line's own layers: the autopilot's take-off and our climb only to the search layer over its pad,
    then at that layer to a climb point on open ground (`land_out.candidate_spots`: two separations from every pad,
    the GCS, the gate and the waiting point), up there to the cruise layer and out; back the same way to a climb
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
        return next((lg for lg in self.legs if lg.a == lg.b and not lg.search and not lg.rv), None)

    def rendezvous(self) -> list[float]:
        """07 D229: the start of each ride beside a line drone (its report hold mid-piece)."""
        return [lg.t0 for lg in self.legs if lg.rv and lg.a != lg.b]

    def as_dict(self) -> dict:
        rh = self.report_hold()
        return {"part": self.part, "sysid": self.sysid, "t0": round(self.t0, 2), "t_home": round(self.t_home, 2),
                "t_land": round(self.t_land, 2), "search_s": round(self.search_s(), 1), "z": round(self.z, 1),
                "spot": None if self.spot is None else [round(c, 1) for c in self.spot],
                "report": None if rh is None else {"xy": [round(c, 1) for c in rh.a[:2]], "t": round(rh.t0, 1)},
                **({"rendezvous": [round(x, 1) for x in self.rendezvous()]} if self.rendezvous() else {}),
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
        """Distance from a point p (or the column `col` = (lo, hi) over `pad`) to this route at t."""
        it = self.item_at(s, t)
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


REPORT_POINTS = 3          # report points tried, farthest from the pads, the gate and the entry point first


@dataclass(frozen=True)
class Report:
    """Where and how long an excursion hovers to send its reports (docs/04: from the scenario, 07 D213)."""
    range_fraction: float      # policy.residual_report_range_fraction: of R_COMM, 3-D from the GCS
    hold_s: float              # policy.plan_refresh_s + policy.residual_report_margin_s: one report re-send period and more
    rv_gap_s: float = 0.0      # 07 D229: policy.residual_rendezvous_gap_s when policy.residual_rendezvous is on, else 0 (off)
    rv_reserve: float = 0.0    # 07 D229: policy.residual_rendezvous_reserve_fraction of an earlier piece's battery kept for them
    in_range: bool = False     # 07 D230: policy.residual_in_range: fly a piece's lanes in the order most in reach of the line

    @classmethod
    def from_scenario(cls, sc) -> "Report":
        p = "policy."
        on = bool(sc.opt(p + "residual_rendezvous", False))
        return cls(range_fraction=sc.num(p + "residual_report_range_fraction"),
                   hold_s=sc.num(p + "plan_refresh_s") + sc.num(p + "residual_report_margin_s"),
                   rv_gap_s=float(sc.opt(p + "residual_rendezvous_gap_s", 0.0)) if on else 0.0,
                   rv_reserve=float(sc.opt(p + "residual_rendezvous_reserve_fraction", 0.0)) if on else 0.0,
                   in_range=bool(sc.opt(p + "residual_in_range", False)))


def report_points(s, rep: Report) -> list[tuple[float, float, float]]:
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
    out = []
    for rho in (rho_max, 0.75 * rho_max):
        for k in range(24):
            a = 2.0 * math.pi * k / 24.0
            x, y = g[0] + rho * math.cos(a), g[1] + rho * math.sin(a)
            if not (fx0 + m <= x <= fx1 - m and fy0 + m <= y <= fy1 - m):
                continue
            clear = min(math.dist((x, y), p) for p in keep_off)
            if clear >= m - 1e-9:
                out.append((-clear, k, rho, (float(x), float(y), z)))
    out.sort()
    return [p for *_, p in out[:REPORT_POINTS]]


def _report_legs(s, start, t: float, rp, z_hi: float, hold_s: float) -> tuple[Leg, ...]:
    """From `start` on the cruise layer to over `rp`, down to it, a hover of `hold_s` (`Report.hold_s`), back up to
    cruise."""
    lb = _LegBuilder(s, start, t)
    if lb.cur[2] < z_hi - 1e-9:
        lb.go((lb.cur[0], lb.cur[1], z_hi), s.inp.climb_max_mps)
    lb.go((rp[0], rp[1], z_hi), s.inp.v_max_mps)
    lb.go(rp, s.descent)
    lb.hold(hold_s)
    lb.go((rp[0], rp[1], z_hi), s.inp.climb_max_mps)
    return tuple(lb.out)


def _core(s, start, t_start: float, patches, z_hi: float, low: bool = False) -> tuple[Leg, ...]:
    """From `start` (on the cruise layer) over every lane of `patches`, ending back on the cruise layer. `low`: from one
    patch to the next straight on the search layer (shorter; the check decides whether it is clear), else through the
    cruise layer."""
    inp = s.inp
    lb = _LegBuilder(s, start, t_start)
    for pi, segs in enumerate(patches):
        p0 = segs[0][0]
        if low and pi:
            lb.go((p0[0], p0[1], s.zs), inp.search_speed_mps)
        if lb.cur[2] < z_hi - 1e-9 and not (low and pi):
            lb.go((lb.cur[0], lb.cur[1], z_hi), inp.climb_max_mps)
        lb.go((p0[0], p0[1], z_hi if not (low and pi) else s.zs), inp.v_max_mps)
        lb.go((p0[0], p0[1], s.zs), s.descent)
        for i, (p, q) in enumerate(segs):
            if i:
                lb.go((p[0], p[1], s.zs), inp.search_speed_mps, True)
            lb.go((q[0], q[1], s.zs), inp.search_speed_mps, True)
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
    lb = _LegBuilder(s, (pad[0], pad[1], s.zs), t_top)
    lb.go((cp[0], cp[1], s.zs), s.inp.v_max_mps)
    lb.go((cp[0], cp[1], z_hi), s.inp.climb_max_mps)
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


class _RouteCheck:
    """Separation of an excursion route against the schedule and other routes, by `bridge.CHECK_DT_S` samples
    (`bridge._Check`'s traffic and its `hits`: the apron as columns, every pad a turn may fly from)."""

    def __init__(self, s, sysid: int, t_order: float, owner, others, spares, slack_s: float, sep_m: float):
        e_ref = max(1, s.clock.last_step(t_order))
        self.chk = br._Check(s, e_ref, sysid, t_order, owner, others, spares, slack_s)
        self.chk.m = max(self.chk.m, sep_m)
        self.s = s

    def clear(self, r: Excursion, t1: float, t2: float) -> bool:
        s, hits = self.s, self.chk.hits
        for k in range(int(math.ceil(t1 / br.CHECK_DT_S)), int(math.floor(t2 / br.CHECK_DT_S)) + 1):
            t = k * br.CHECK_DT_S
            b = r.band(s, t)
            if b is not None:
                if hits(None, k, b):
                    return False
                continue
            p = r.pos(s, t)
            if p is not None and p[2] > 1.0 and hits(p, k):
                return False
        return True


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
            while kw < k_td and chk.clear(cand, kw * br.CHECK_DT_S, kw * br.CHECK_DT_S):
                kw += 1
            if kw < k_td:
                break
            if chk.clear(cand, td, cand.t_land):
                return cand
            td += START_DT_S
    for q in spots:
        hl = _home(s, legs, q, tm["z_hi"])
        r = _make(s, part, sysid, pad, t0, tm, hl, 0.0, q, slack_s, spot=q)
        r = replace(r, t_down=r.t_home)
        if r.t_land <= deadline + 1e-6 and chk.clear(r, t_from, r.t_land):
            return r
    return None


def plan(s, part: int, patches, sysid: int, t_order: float, owner, others=(), spares=(), slack_s: float = 3.0,
         search_from: float = 0.0, land_by: float = math.inf, sep_m: float = 0.0, taken=(), *,
         rep: Report, launch_by: float = math.inf, climb_s_per_m: float = 0.0) -> Excursion | None:
    """An excursion over `patches` flown by `sysid` from its pad, launched no earlier than `t_order`, down by
    `land_by` inside its battery limit, reaching its first lane no earlier than `search_from`; clear of the schedule
    `s` and of `others`; or None. Climb points and landing spots are `land_out.candidate_spots` (a landing spot also
    one separation from every spot in `taken`). `climb_s_per_m` (07 D227): battery seconds a metre of climb costs
    beyond its flight time (W / (eta x P_hover), `models.energy`); the route is down that much earlier per metre it
    climbs, so its battery, not only its clock, stays inside T_MAX_BATTERY less the landing reserve. A pure function
    of its inputs."""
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
    cps = sorted(pts, key=lambda q: math.dist(q, pad))[:CLIMB_POINTS]
    limit = inp.t_max_s - inp.landing_reserve_s
    rps = report_points(s, rep)
    if not rps:
        return None                                      # its reports could not reach the GCS before the run ends
    chk = _RouteCheck(s, sysid, t_order, owner, others, spares, slack_s, sep_m)
    # the lanes and a report point, timed from a launch at 0 by each way out
    orders = [patches]
    if rep.in_range:                                     # 07 D230: the order most in reach first, then the shortest
        orders = _in_range_orders(s, rep, tm, pad, cps[0], patches, t_order, search_from)
    protos = []
    for pats in orders:
        for low in ((True, False) if len(pats) > 1 else (False,)):
            for cp in cps:
                out = _out_legs(s, pad, cp, tm["climb_s"], tm["z_hi"])
                core = _core(s, out[-1].b, out[-1].t1, pats, tm["z_hi"], low)
                if core:
                    first = next(lg.t0 for lg in core if lg.search)
                    for rp in rps:
                        protos.append((cp, out + core + _report_legs(s, core[-1].b, core[-1].t1, rp, tm["z_hi"],
                                                                    rep.hold_s), first))
    if not protos:
        return None
    end_xy = protos[0][1][-1].b[:2]
    spots = sorted((q for q in pts if all(math.dist(q, w) >= m - 1e-6 for w in taken)),
                   key=lambda q: math.dist(end_xy, q))[:SPOTS_TRIED]
    shortest = min(lg[-1].t1 for _, lg, _ in protos) + tm["spot_descent_s"]
    if shortest > limit + 1e-9:
        return None
    to_first = min(f for _, _, f in protos)
    t0 = math.ceil(max(t_order, search_from - to_first) / START_DT_S) * START_DT_S
    while t0 + shortest <= land_by + 1e-9 and t0 <= launch_by + 1e-9:     # launch_by: 07 D223's earlier rounds
        for cp, proto, first in protos:
            # 07 D227: the take-off from the ground and every climb of the way out, the lanes and the report (the
            # way home and the landing only descend or stay on the cruise layer)
            up = s.zs + sum(max(0.0, lg.b[2] - lg.a[2]) for lg in proto)
            deadline = min(t0 + limit - climb_s_per_m * up, land_by)
            if t0 + first < search_from - 1e-9:
                continue
            legs = tuple(replace(lg, t0=lg.t0 + t0, t1=lg.t1 + t0) for lg in proto)
            r = _make(s, part, sysid, pad, t0, tm, legs, math.inf, cp, slack_s)
            if not chk.clear(r, t0, r.t_top) or not chk.clear(r, r.t_top, legs[-1].t1):
                continue
            got = _land(s, chk, part, sysid, pad, t0, tm, legs, deadline, cps, spots, slack_s, legs[-1].t1)
            if got is not None:
                if rep.rv_gap_s > 0.0:                   # 07 D229: the same route with rendezvous, if one fits
                    rv = _with_rendezvous(s, rep, tm, legs, deadline - got.t_land, climb_s_per_m, chk,
                                          lambda L: _make(s, part, sysid, pad, t0, tm, L, math.inf, cp, slack_s))
                    if rv is not None:
                        up2 = s.zs + sum(max(0.0, lg.b[2] - lg.a[2]) for lg in rv)
                        dl2 = min(t0 + limit - climb_s_per_m * up2, land_by)
                        r2 = _make(s, part, sysid, pad, t0, tm, rv, math.inf, cp, slack_s)
                        if chk.clear(r2, r2.t_top, rv[-1].t1):
                            got2 = _land(s, chk, part, sysid, pad, t0, tm, rv, dl2, cps, spots, slack_s, rv[-1].t1)
                            # never a spot landing where the route without them lands on its pad: a drone on a spot
                            # stays there, so it cannot take a lost drone's line turns (twin R_COMM 50 fail1 seeds 1
                            # and 9, the same drone lost: one line turn unflown, route to the mast 0.80 -> 0.62)
                            if got2 is not None and (got2.spot is None or got.spot is not None):
                                return got2
                return got
        t0 += START_DT_S
    return None


# ------------------------------------------------------------------ lanes in reach of the line (07 D230, 08 I51)
IN_RANGE_DT_S = 10.0       # the share in reach is sampled this often (a resolution; planning time)


@functools.lru_cache(maxsize=8192)
def _line_xy(s, t: float) -> np.ndarray:
    """(n_slots, 2): every slot of the line at t (geometry only: a slot not yet filled counts; for ranking orders)."""
    return np.asarray(fm._points(s.ch, s.w_at(t), [float(q) for q in range(1, s.ch.n_slots + 1)]), float)


def _reach_share(s, legs, t0: float, reach: float) -> float:
    """Share of the search seconds of `legs` (timed from a launch at 0, launched at `t0`) within `reach` (3-D) of a
    slot of the line or of the GCS, sampled every IN_RANGE_DT_S."""
    g = np.asarray(s.inp.gcs_xy, float)
    a = s.inp.a_max_mps2
    n = tot = 0
    for lg in legs:
        if not lg.search:
            continue
        k = math.ceil(lg.t0 / IN_RANGE_DT_S)
        while k * IN_RANGE_DT_S <= lg.t1:
            tt = k * IN_RANGE_DT_S
            p = _leg_at(lg, tt, a)
            tot += 1
            tq = round(t0 + tt, 1)
            d = np.hypot(np.hypot(*(_line_xy(s, tq) - p[:2]).T), p[2] - s.zs)
            n += bool(d.min() <= reach) or math.hypot(p[0] - g[0], p[1] - g[1], p[2]) <= reach
            k += 1
    return n / tot if tot else 0.0


def _orders(patches):
    """The eight ways to fly the same lanes: patches forward or back, lanes forward or back, each lane's direction
    as laid or reversed (`_serpentine` laid the shortest)."""
    for pord in (patches, patches[::-1]):
        for rev in (False, True):
            for flip in (False, True):
                yield [[(q, p) for p, q in (segs[::-1] if rev else segs)] if flip else list(segs[::-1] if rev else segs)
                       for segs in pord]


def _in_range_orders(s, rep: Report, tm, pad, cp, patches, t_order: float, search_from: float):
    """07 D230: `patches` in the order whose search seconds are most in reach of the line for a launch at the
    earliest it could be, then the order as laid if it differs. Ties keep the order as laid, and an order that takes
    longer than the one as laid is never taken (twin R_COMM 50: with longer orders allowed, sites found fell 0.4-0.5 a
    flight for nothing in reach; `b14_outer_20261124/inrange_c03894d`)."""
    reach = rep.range_fraction * s.inp.r_comm_m
    out = _out_legs(s, pad, cp, tm["climb_s"], tm["z_hi"])
    laid = _core(s, out[-1].b, out[-1].t1, patches, tm["z_hi"])
    if not laid:
        return [patches]
    best, best_sh = patches, -1.0
    for pats in _orders(patches):
        core = _core(s, out[-1].b, out[-1].t1, pats, tm["z_hi"])
        if not core or core[-1].t1 > laid[-1].t1 + 1e-6:
            continue
        first = next(lg.t0 for lg in core if lg.search)
        t0 = math.ceil(max(t_order, search_from - first) / START_DT_S) * START_DT_S
        sh = _reach_share(s, core, t0, reach)
        if sh > best_sh + 1e-9:
            best, best_sh = pats, sh
    return [best] if best == patches else [best, patches]


# ------------------------------------------------------------------ rendezvous with the line (07 D229, 08 I51)
RV_DT_S = 2.0              # meeting times tried this far apart (a resolution)
RV_TRIES = 2               # meetings route-checked per lane end, cheapest first (search effort)
RV_CHECKS = 8              # meetings route-checked per route at most (planning time: each check samples the detour
#                            against every scheduled drone and route; uncapped, one R_COMM 100 order took 91 s wall)
REACH_DT_S = 2.0           # contact sampled this often along the route (a resolution)


def _on_station(s, t: float) -> list[tuple[int, tuple[float, float]]]:
    """(entry, xy) of every line drone on its slot at t, from the schedule alone (the same on every drone)."""
    j = s.clock.last_step(t)
    if j < 1:
        return []
    out = []
    for e in range(max(1, j - s.ch.n_slots - 4), j + 1):
        q = s.slot_q(t, e)
        if q is not None:
            out.append((e, s.point(t, q)))
    return out


def _in_reach(s, p, t: float, reach: float) -> bool:
    """p (x, y, height) is within `reach` (3-D) of a line drone on station at t, or of the GCS."""
    g = s.inp.gcs_xy
    if math.hypot(p[0] - g[0], p[1] - g[1], p[2]) <= reach:
        return True
    dz = p[2] - s.zs
    return any(math.hypot(xy[0] - p[0], xy[1] - p[1], dz) <= reach for _e, xy in _on_station(s, t))


def _rv_height(s, tm, reach: float) -> float | None:
    """The height it rides beside a line drone at: the cruise layer where that is inside `reach` of the search layer
    with a separation of room across, else one separation above the search layer (never closer than a separation to
    the drone it rides beside, whatever the lag across). None where neither is (no rendezvous)."""
    m = s.inp.min_sep_m
    for dz in (tm["z_hi"] - s.zs, m):
        if dz < reach and math.sqrt(reach * reach - dz * dz) >= m:
            return s.zs + dz
    return None


def _rv_legs(s, tm, p0, te: float, h: float, rep: Report, reach: float, budget: float):
    """Detours from a lane end `p0` (search layer, at `te`) to ride beside a line drone for the report hold and back to
    `p0`: up to the cruise layer, across, down to `h`, a wait over the drone's path, the ride (the drone's own path,
    straight between its positions at the start and end of the hold), up, back, down. Cheapest first, at most
    `RV_TRIES`, each (legs, seconds added); only meetings whose ride stays inside `reach` of that drone."""
    inp, a = s.inp, s.inp.a_max_mps2
    z_hi, hold = tm["z_hi"], rep.hold_s
    up = fm.leg_time(z_hi - p0[2], inp.climb_max_mps, a)
    down = fm.leg_time(z_hi - h, s.descent, a) if z_hi - h > 1e-9 else 0.0
    up2 = fm.leg_time(z_hi - h, inp.climb_max_mps, a) if z_hi - h > 1e-9 else 0.0
    last = fm.leg_time(z_hi - p0[2], s.descent, a)
    cands = []
    k = 0
    while k * RV_DT_S <= budget:
        tau = te + k * RV_DT_S
        k += 1
        for e, xy in _on_station(s, tau):
            go = up + fm.leg_time(math.dist(p0[:2], xy), inp.v_max_mps, a) + down
            if te + go > tau + 1e-9:
                continue
            q2 = s.slot_q(tau + hold, e)
            if q2 is None:
                continue
            xy2 = s.point(tau + hold, q2)
            back = up2 + fm.leg_time(math.dist(xy2, p0[:2]), inp.v_max_mps, a) + last
            cost = (tau - te) + hold + back
            if cost <= budget:
                cands.append((cost, tau, e, xy, xy2))
        if cands and k * RV_DT_S > min(c[0] for c in cands):
            break
    out = []
    for cost, tau, e, xy, xy2 in sorted(cands)[:RV_TRIES]:
        lb = _LegBuilder(s, p0, te)
        lb.go((p0[0], p0[1], z_hi), inp.climb_max_mps)
        lb.go((xy[0], xy[1], z_hi), inp.v_max_mps)
        lb.go((xy[0], xy[1], h), s.descent)
        n0 = len(lb.out)
        if tau > lb.t + 1e-9:
            lb.hold(tau - lb.t)
        d = math.dist(xy, xy2)
        if d > 1e-9:
            lb.go((xy2[0], xy2[1], h), max(d / hold, 1e-3))
        else:
            lb.hold(hold)
        ride = lb.out[-1]
        lb.out[n0:] = [replace(lg, rv=True) for lg in lb.out[n0:]]
        ok = True
        tt = ride.t0
        while tt <= ride.t1 + 1e-9:
            q = s.slot_q(tt, e)
            p = _leg_at(ride, tt, a)
            if q is None or math.hypot(*(np.subtract(p[:2], s.point(tt, q))), p[2] - s.zs) > reach:
                ok = False
                break
            tt += 1.0
        if not ok:
            continue
        lb.go((xy2[0], xy2[1], z_hi), inp.climb_max_mps)
        lb.go((p0[0], p0[1], z_hi), inp.v_max_mps)
        lb.go(p0, s.descent)
        out.append((tuple(lb.out), lb.t - te))
    return out


def _with_rendezvous(s, rep: Report, tm, legs, budget: float, climb_s_per_m: float, chk, mk):
    """07 D229 (08 I51): `legs` with a rendezvous at each lane end where the drone has been out of reach of the line
    (and of the GCS) for `rep.rv_gap_s` or more, while the added seconds (climbs charged, 07 D227) fit `budget`; each
    detour checked clear of the schedule and the other routes before it is kept. None if none fits. The lanes, their
    order and the report point are unchanged: every leg after a detour flies the same, later."""
    reach = rep.range_fraction * s.inp.r_comm_m
    h = _rv_height(s, tm, reach)
    srch = [i for i, lg in enumerate(legs) if lg.search]
    if h is None or not srch:
        return None
    a = s.inp.a_max_mps2
    climb = (tm["z_hi"] - s.zs) + (tm["z_hi"] - h)
    out, shift, spent, t_last, n_rv, checks, t_try = [], 0.0, 0.0, legs[0].t0, 0, 0, -math.inf
    for i, lg in enumerate(legs):
        L = replace(lg, t0=lg.t0 + shift, t1=lg.t1 + shift)
        out.append(L)
        tt = L.t0
        while tt <= L.t1 + 1e-9:
            if _in_reach(s, _leg_at(L, tt, a), tt, reach):
                t_last = tt
            tt += REACH_DT_S
        if not lg.search or i >= srch[-1] or L.t1 - t_last < rep.rv_gap_s or L.t1 < t_try or checks >= RV_CHECKS:
            continue
        t_try = L.t1 + rep.hold_s                       # after a lane end with no clear meeting, the next try waits a hold
        for rv, dt in _rv_legs(s, tm, L.b, L.t1, h, rep, reach, budget - spent - climb_s_per_m * climb):
            checks += 1
            # the detour and every leg after it, flown that much later (the shifted lanes met other routes otherwise:
            # twin R_COMM 100 seed 1, 4 of 4 routes refused after the detour was checked alone)
            rest = tuple(replace(x, t0=x.t0 + shift + dt, t1=x.t1 + shift + dt) for x in legs[i + 1:])
            if chk.clear(mk(tuple(out) + rv + rest), L.t1, (rest[-1] if rest else rv[-1]).t1):
                out.extend(rv)
                shift += dt
                spent += dt + climb_s_per_m * climb
                t_last = next(x.t1 for x in rv if x.rv and x.a != x.b) if any(x.rv and x.a != x.b for x in rv) \
                    else rv[-1].t1
                n_rv += 1
                break
    return tuple(out) if n_rv else None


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
    cps = sorted(pts, key=lambda q: math.dist(q, pad))[:CLIMB_POINTS]
    outs = [_out_legs(s, pad, cp, tm["climb_s"], tm["z_hi"]) for cp in cps]
    chk = _RouteCheck(s, sysid, t_order, owner, others, spares, slack_s, sep_m)
    t0 = math.ceil(t_order / START_DT_S) * START_DT_S
    while t0 <= until:
        for cp, out in zip(cps, outs):
            legs = tuple(replace(lg, t0=lg.t0 + t0, t1=lg.t1 + t0) for lg in out)
            r = _make(s, 0, sysid, pad, t0, tm, legs, math.inf, cp, slack_s)
            if chk.clear(r, t0, r.t_top) and chk.clear(r, r.t_top, legs[-1].t1):
                return t0
        t0 += START_DT_S
    return None


def recall(s, r: Excursion, t_c: float, owner, others=(), spares=(), slack_s: float = 3.0) -> Excursion | None:
    """The excursion when the schedule becomes `s` at `t_c` (a live T_MAX_BATTERY drop): not launched, the order is
    dropped (the GCS plans again from the new line). Launched: if it still lands inside the new battery limit from its
    launch it flies on unchanged; otherwise, over the uncovered area it leaves the lanes now (up to the cruise layer
    where it is) for its landing point, and on its way out or home it keeps its path; it comes down at the first
    descent clear of the new schedule inside the new limit, else the first clear one, else as planned (`recalled`
    says it was changed). A pure function, so the drone and the GCS agree."""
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
        p = _leg_at(cur, t_c, inp.a_max_mps2)
        kept = tuple(lg for lg in legs if lg.t1 < t_c) + (Leg(cur.t0, t_c, cur.a, p, cur.v, True),)
        legs = _home(s, kept, r.cp_in, tm["z_hi"])
    base = replace(r, legs=legs, t_down=math.inf, recalled=True, tag=s.tag)
    if base.spot is not None:
        return replace(base, t_down=base.t_home)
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
    return first_clear or replace(base, t_down=math.ceil(max(base.t_home, t_c) / START_DT_S) * START_DT_S)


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
    _early_until: float = -math.inf          # the final round's launch, less a swap (logged; 07 D226: no longer a cap)

    @classmethod
    def from_scenario(cls, sc) -> "Planner | None":
        p = "policy."
        if not bool(sc.opt(p + "residual", False)):
            return None
        return cls(t_search=float(sc.get("sites.timing.window_s")[1]), t_end=sc.num("mission.duration_s"),
                   max_parts=int(sc.num(p + "residual_max_drones")), lead_s=sc.num(p + "bridge_order_lead_s"),
                   slack_s=sc.num(p + "bridge_takeoff_slack_s"), refresh_s=sc.num(p + "plan_refresh_s"),
                   rep=Report.from_scenario(sc))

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
        # an order flown and down, or one its drone never took by the launch, leaves the books
        for k, r in list(self.routes.items()):
            f = next((x for x in g.fleet.values() if x.sysid == r.sysid), None)
            if t > r.t_land:
                del self.routes[k]
                self.done.add(k)
            elif f is not None and f.tel is not None and f.tel.get("conv_excursion") == k:
                self._seen.add(k)
            elif k not in self._seen and f is not None and f.tel is not None and \
                    ((t >= r.t0 and f.tel.get("on_ground")) or (t < r.t0 and not f.tel.get("on_ground"))):
                # never taken: on its pad at the launch, or flying (its own turn) before it; the part is planned again
                g.events.append({"t": t, "ev": "excursion_dropped", "drone": f.name, "part": k,
                                 "why": "on its pad at the launch" if t >= r.t0 else "airborne before the launch"})
                del self.routes[k]
                g._bridge_busy.pop(r.sysid, None)
        if self._early and self._area is not None and s.successor is None and t < self._t_begin:
            if t - self._tried >= self.refresh_s:                 # 07 D223: an earlier round
                self._tried = t
                self._order_early(g, s, t)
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
                r2 = recall(s, r, t, view.owner, slack_s=self.slack_s)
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
                full = s.inp.t_max_s - s.inp.landing_reserve_s - tail
                full *= 1.0 - self.rep.rv_reserve      # 07 D229: battery kept for rendezvous (0 when they are off)
                # as many pieces as cover every lane: they fly on drones idle on their pads (spares, and the line's
                # drones between turns), one at a time per drone, and 07 D213 keeps the last free spare for a bridge;
                # `residual_max_drones` (B12's limit on its after-the-last-site sweep) does not bound them
                self._early = split(s, pat, pad, self.slack_s, max(full, 0.0), len(pads), rep=self.rep,
                                    climb_s_per_m=climb_s_per_m(g))
                self._early_until = launch - s.swap
                g.events.append({"t": t, "ev": "residual_early", "parts": len(self._early),
                                 "lanes_flown": sum(len(seg) for part in self._early for seg in part),
                                 "until": round(self._early_until, 1)})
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

    def _order_early(self, g, s, t: float) -> None:
        """07 D223: order the earlier pieces. 07 D226: each piece flies again as soon as its last flight is down (it
        was: the next round waited for every piece of this one), and a piece may land as late as the mission's end (it
        was: by the final round's launch, so on 1 km no second round fitted and the area beside the line was searched
        once, at about 60-1300 s, while sites appear until 1800 s)."""
        if len(self._piece_round) != len(self._early):
            self._piece_round = [1] * len(self._early)
        parts = []
        for i, piece in enumerate(self._early):
            if EARLY_KEY * self._piece_round[i] + i in self.done:
                self._piece_round[i] += 1
            parts.append((EARLY_KEY * self._piece_round[i] + i, piece))
        self._order(g, s, t, parts=parts, search_from=t, land_cap=self._end())

    def _order(self, g, s, t: float, parts=None, search_from: float | None = None, land_cap: float = math.inf) -> None:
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
                    or t < g._bridge_busy.get(x, -math.inf):
                continue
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
            if x in spares and not free - {x}:
                continue                                 # 07 D213: the last free spare stays for a bridge
            cands.append(x)
            nxts[x] = _next_turn(s, view, x, t, self._end())
        # 07 D213: drones with no turn left first, then spares, then drones that land before their next turn
        cands.sort(key=lambda x: (nxts[x] is not None, x in spares, x))
        final_any = any(k < EARLY_KEY for k in list(self.routes) + list(self.done))
        if parts is None and cands and not final_any and self._sizing is not None:
            # the pieces were sized for a launch when the last site appears; the apron may allow one only later (the
            # line lands a drone every period until it unwinds): size them for the first launch it allows
            pat, pad, tail, launch, budget = self._sizing
            t_l = earliest_launch(s, cands[0], max(t + self.lead_s, launch), view.owner, self._others(g), spares,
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
        for k, chunk in (parts if parts is not None else enumerate(self._parts)):
            if k in self.routes or k in self.done:
                continue
            for x in list(cands):
                if x in spares and not free - {x}:
                    continue                             # 07 D213: another piece this cycle took the other spare
                nxt = nxts[x]
                land_by = min(self._end(), land_cap)
                if nxt is not None:
                    land_by = min(land_by, s.takeoff_at(nxt) - s.landing_budget - s.swap)
                _w0 = time.perf_counter()
                r = plan(s, k, chunk, x, t + self.lead_s, view.owner, self._others(g), spares, self.slack_s,
                         search_from=self._search() if search_from is None else search_from, land_by=land_by, sep_m=sep,
                         taken=taken, rep=self.rep,
                         # 07 D223: an earlier piece takes a launch before the next planning cycle or waits for it (a
                         # search to the landing deadline cost minutes of wall time per cycle, twin). While the line
                         # rotates no spare's take-off is clear (any later turn may move to any spare's pad, 07 D99, and
                         # every pad is within R_SAFE + buffer of another), so in practice the pieces go before the fill
                         launch_by=math.inf if parts is None else t + self.lead_s + self.refresh_s,
                         climb_s_per_m=climb_s_per_m(g))
                if r is None:
                    continue
                if nxt is not None and s.takeoff_at(nxt) < r.ready_s(s):
                    continue
                self.routes[k] = r
                g._bridge_busy[x] = r.ready_s(s)
                cands.remove(x)
                free.discard(x)
                if r.spot is not None:                   # the next piece ordered this cycle lands elsewhere: the
                    taken.append(tuple(r.spot))          # route check does not see a drone already down on its spot
                g.events.append({"t": t, "ev": "excursion_ordered", "drone": by_sysid[x].name, **r.as_dict(),
                                 **({"plan_wall_s": round(time.perf_counter() - _w0, 3)} if self.rep.rv_gap_s > 0 else {})})
                break
            else:
                g.events.append({"t": t, "ev": "excursion_none", "part": k, "candidates": len(cands)})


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
    r2 = recall(new, r, t_c, ag._roster_view().owner)
    ag.events.append({"t": t, "ev": "excursion_recalled", "drone": ag.name, "part": r.part, "dropped": r2 is None,
                      **({} if r2 is None else {"t_land": round(r2.t_land, 2)})})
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
