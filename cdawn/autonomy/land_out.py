"""Brief B04 step 4, attempt 2 (07 D142): where a drone the line gives up after a T_MAX_BATTERY drop lands.

After a live drop the unwind (07 D130) gives up the drones whose planned sortie passes the new limit: before this they
held their slots and ran flat, which the organisers rule out (problem statement: no UAV without charge). Landing
straight down from the slot hit a tree in 8 of 46 descents over the forest in the twin (07 D141). Here each such drone
lands on open ground instead: the part of the geofence outside the search area (where `forest.canopy_prior_outside_m`
already tells every agent there is no canopy), or straight down if it already stands over that ground.

Every drone computes the same plan at the drop from the shared schedule alone (no message, so none can be lost, and
nothing a drone alone knows, such as its battery). A route is taken only if, sampled every `CHECK_DT_S`, it stays at
least `R_SAFE + buffer` from every other airborne drone's scheduled point and from the routes already planned, and lands
inside the new limit; otherwise the drone keeps its schedule (07 D130), so no plan can be worse for separation than
today. A route starts at a pause step (nobody slides or launches): climb at the slot point to the return layer as a
leaver does, fly straight to the spot, descend. Drones are planned oldest first (they have the least time)."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import conveyor as cv
from . import geofence
from . import formation as fm

CHECK_DT_S = 0.5          # sampling of the separation check (a numerical step, not a world value)
START_STEPS = 3           # pause steps tried as the start of a route, from the effect step on


@dataclass(frozen=True)
class Route:
    entry: int
    t0: float                       # start (the start of a pause step)
    pad: tuple[float, float]        # its pad: during the climb it follows its own scheduled point (with the line)
    climb_s: float                  # 0: no climb (straight down from the search layer)
    start_xy: tuple[float, float]   # where the transit begins (the slot point at the end of the climb)
    spot: tuple[float, float]
    transit_s: float
    z_from: float                   # height above ground the descent starts from
    descent_s: float

    @property
    def t_land(self) -> float:
        return self.t0 + self.climb_s + self.transit_s + self.descent_s


def route_pos(s: "cv.Schedule", r: Route, t: float) -> tuple[float, float, float] | None:
    """(x, y, height above ground) on the route at t; None once down."""
    inp = s.inp
    a = inp.a_max_mps2
    tau = t - r.t0
    if tau < r.climb_s:
        x, y, _ = s.where(t, r.entry, r.pad).pos
        return x, y, s.zs + fm.leg_pos(s.zr - s.zs, inp.climb_max_mps, a, max(tau, 0.0))
    tau -= r.climb_s
    if tau < r.transit_s:
        d = math.dist(r.start_xy, r.spot)
        k = fm.leg_pos(d, inp.v_max_mps, a, tau) / d if d > 0 else 1.0
        return (r.start_xy[0] + k * (r.spot[0] - r.start_xy[0]), r.start_xy[1] + k * (r.spot[1] - r.start_xy[1]),
                r.z_from)
    tau -= r.transit_s
    if tau < r.descent_s:
        return r.spot[0], r.spot[1], r.z_from - fm.leg_pos(r.z_from, s.descent, a, tau)
    return None


def candidate_spots(s: "cv.Schedule") -> list[tuple[float, float]]:
    """Points one separation apart inside the line's fence, at least one separation outside the search area, and at
    least one separation from every pad, the GCS, the gate and the waiting point. Empty when the fence leaves no
    such ground (then nothing is planned)."""
    inp = s.inp
    m = inp.min_sep_m
    fx0, fx1, fy0, fy1 = inp.fence
    x0, x1, y0, y1 = inp.extent
    keep_off = list(inp.pads_xy) + [inp.gcs_xy, s.ch.gate_xy, s.tm.entry_xy]
    fence = geofence.of_schedule(s)
    out = []
    for x in np.arange(fx0 + m, fx1 - m + 1e-6, m):
        for y in np.arange(fy0 + m, fy1 - m + 1e-6, m):
            outside = x < x0 - m or x > x1 + m or y < y0 - m or y > y1 + m
            # 07 D263: on the organisers' geofence's open ground (the corridor), `policy.geofence_margin_m` inside it
            if outside and (fence is None or fence.in_main(x, y)) and all(math.dist((x, y), p) >= 2 * m for p in keep_off):
                out.append((float(x), float(y)))
    return out


def reachable(s: "cv.Schedule", frm, spots) -> list[tuple[float, float]]:
    """07 D263: the `spots` a straight leg from `frm` (x, y) reaches inside the organisers' geofence, the margin inside
    it. Open-ground spots lie in its convex part (forest and corridor), so only a leg from over the apron can leave it,
    across the apron's front corner; such spots are left out (no detour is planned: the leg flown is the leg checked)."""
    fence = geofence.of_schedule(s)
    if fence is None:
        return list(spots)
    # the margin where the leg starts inside it (a pad); from a point nearer the edge (a lane's end on the forest's edge)
    # the leg need only stay inside: a recall there lost its reserve spot and landed past its limit (test_residual_waves)
    inset = fence.margin if fence.contains(frm[0], frm[1], fence.margin) else 0.0
    return [q for q in spots if fence.segment_inside(frm, q, inset)]


def climb_points(s: "cv.Schedule", pad) -> list[tuple[float, float]]:
    """The open-ground spots a drone reaches straight from over its pad inside the geofence (07 D263)."""
    pad = (float(pad[0]), float(pad[1]))
    return s.derived(("land_out.climb_points", repr(pad)), lambda: reachable(s, pad, candidate_spots(s)))


def _outside(s: "cv.Schedule", xy) -> bool:
    x0, x1, y0, y1 = s.inp.extent
    m = s.inp.min_sep_m
    return xy[0] < x0 - m or xy[0] > x1 + m or xy[1] < y0 - m or xy[1] > y1 + m


def plan(s: "cv.Schedule", J: int, owner, t_c: float, airborne_lo: int | None = None) -> dict[int, Route]:
    """Routes for the given-up drones of schedule `s` (built by `with_tmax` at the drop `t_c`, effect step J).
    `owner(e)` gives the pad of the drone flying entry e (or None if unknown). Returns {entry: Route} for the drones a
    clear route was found for; the others keep their schedules. A route starts at the drop (climbing with the line,
    on its own scheduled point, as the step under way goes on) or at one of the next pause steps."""
    inp = s.inp
    n = s.ch.n_slots
    lo = max(1, J - 4 * n - 4) if airborne_lo is None else airborne_lo
    airborne = [e for e in range(lo, J) if s.launches_on(e) and s.exit_step(e) >= J]
    given_up = sorted(e for e in airborne if s.overruns(e))
    if not given_up:
        return {}
    others = [e for e in range(lo, J + 2 * n + 2) if e not in given_up and s.launches_on(e)]   # every drone that flies
    pads = {e: owner(e) for e in set(others) | set(given_up)}
    # 07 D181 (B05 review F2): every given-up drone plans the same routes from the same schedule object; computed once
    # per schedule, effect step, drop time and pads (each drone's own roster gives the pads, so they are in the key)
    key = ("land_out.plan", J, repr(t_c), lo, repr(sorted(pads.items())))
    return dict(s.derived(key, lambda: _plan(s, J, t_c, given_up, others, pads)))


def _plan(s: "cv.Schedule", J: int, t_c: float, given_up: list[int], others: list[int], pads: dict) -> dict[int, Route]:
    inp = s.inp
    n = s.ch.n_slots
    t_first = math.ceil((t_c + CHECK_DT_S) / CHECK_DT_S) * CHECK_DT_S
    starts = [t_first] + [s.clock.step_time(k) for k in range(J, J + 4 * n + 4) if s.is_pause(k)][:START_STEPS]
    spots = candidate_spots(s)
    m = inp.min_sep_m
    a = inp.a_max_mps2
    limit = inp.t_max_s - inp.landing_reserve_s
    climb_s = fm.leg_time(s.zr - s.zs, inp.climb_max_mps, a)
    planned: dict[int, Route] = {}
    sched_cache: dict[tuple[int, int], tuple] = {}

    def sched_at(e: int, k: int):
        key = (e, k)
        if key not in sched_cache:
            pad = pads.get(e)
            if pad is None:
                sched_cache[key] = None
            else:
                sp = s.where(k * CHECK_DT_S, e, pad)
                sched_cache[key] = None if sp.phase == cv.PAD or sp.pos[2] <= 1.0 else sp.pos
        return sched_cache[key]

    def clear(r: Route, g: int) -> bool:
        k0, k1 = int(math.ceil(r.t0 / CHECK_DT_S)), int(math.floor(r.t_land / CHECK_DT_S))
        for k in range(k0, k1 + 1):
            t = k * CHECK_DT_S
            p = route_pos(s, r, t)
            if p is None or p[2] <= 1.0:
                continue
            for e in others + [x for x in given_up if x != g and x not in planned]:
                q = sched_at(e, k)
                if q is not None and math.dist(p, q) < m:
                    return False
            for e2, r2 in planned.items():
                q = route_pos(s, r2, t)
                if q is not None and q[2] > 1.0 and math.dist(p, q) < m:
                    return False
        return True

    for g in given_up:
        pad = pads.get(g)
        if pad is None:
            continue
        deadline = s.takeoff_at(g) + limit
        found = None
        for t0 in starts:
            sp = s.where(t0, g, pad)
            if sp.phase != cv.STATION:
                continue
            here = sp.pos[:2]
            cands = []
            if _outside(s, here):                    # already over open ground: straight down
                cands.append(Route(g, t0, pad, 0.0, here, here, 0.0, s.zs, fm.leg_time(s.zs, s.descent, a)))
            start = tuple(s.where(t0 + climb_s, g, pad).pos[:2])
            for spot in sorted(reachable(s, start, spots), key=lambda p: math.dist(start, p)):
                tt = fm.leg_time(math.dist(start, spot), inp.v_max_mps, a)
                cands.append(Route(g, t0, pad, climb_s, start, spot, tt, s.zr, fm.leg_time(s.zr, s.descent, a)))
            # in the limit if it can be; a drone already past it (a tolerated sortie) takes the earliest landing
            cands.sort(key=lambda r: (r.t_land > deadline, r.t_land))
            # 07 D175: a drone landed on a spot stays there, below the check's 1 m: no second route lands within
            # one separation of it (two given-up drones were sent to one spot, 20 s apart, in a twin dry run)
            taken = [q.spot for q in planned.values()]
            found = next((r for r in cands if all(math.dist(r.spot, w) >= m - 1e-6 for w in taken)
                          and clear(r, g)), None)
            if found is not None:
                break
        if found is not None:
            planned[g] = found
    return planned


def plan_switch_off(s: "cv.Schedule", e: int, pad, t_off: float, owner, others=(), spares=(),
                    horizon_s: float | None = None, slack_s: float = 3.0) -> Route | None:
    """Brief B04 step 2 (b), 07 D145: the route of a drone switched off from the control panel (S25) while it flies
    entry `e` from `pad`: radio silent, it leaves the line for open ground and lands there, as a given-up drone does
    (`plan`): climb on its own scheduled point to the return layer, straight to the nearest spot, down. Straight
    down instead where it already stands over open ground. Landing in place over the forest hit trees (07 D141).
    Starts tried every second from `t_off` for `horizon_s` (default one period), on station or waiting to enter;
    a route is taken only if every `CHECK_DT_S` sample is one separation from every scheduled drone (the apron as
    columns, `bridge._Traffic`) and from the routes in `others` (bridges, other switched-off drones). None: it keeps
    its schedule, silent, and lands on its own pad at its end (07 D130's rule; always clear)."""
    from . import bridge as br
    inp = s.inp
    m = inp.min_sep_m
    a = inp.a_max_mps2
    n = s.ch.n_slots
    horizon = s.ch.period_s if horizon_s is None else horizon_s
    lo = max(1, e - 2 * n - 4)
    spare_pads = [s.pads[x] for x in spares if x in s.pads]
    pads = {}
    for j in range(lo, e + 3 * n + 4):
        if j == e or not s.launches_on(j):
            continue
        o = owner(j)
        p0 = s.pads.get(o) if o is not None else None
        movable = s.t_eff is not None and s.takeoff_at(j) >= t_off + s.t_eff - 1e-9
        pads[j] = ([p0] if p0 is not None else []) + ([p for p in spare_pads if p != p0] if movable else [])
    traffic = br._Traffic(s, pads, slack_s)
    spots = candidate_spots(s)
    limit = inp.t_max_s - inp.landing_reserve_s
    deadline = s.takeoff_at(e) + limit
    taken = br.taken_spots(others)                      # 07 D175: spots other routes land on stay taken

    def other_at(r2, t):
        if hasattr(r2, "item_at"):                       # B12 (07 D212): an excursion (residual.Excursion)
            return r2.item_at(s, t)
        if isinstance(r2, br.Route):
            b = br.band(s, r2, t)
            return ("c", r2.pad, b[1]) if b is not None else (lambda q: None if q is None or q[2] <= 1.0 else ("p", q))(
                br.route_pos(s, r2, t))
        q = route_pos(s, r2, t)
        return None if q is None or q[2] <= 1.0 else ("p", q)

    def clear(r: Route) -> bool:
        for k in range(int(math.ceil(r.t0 / CHECK_DT_S)), int(math.floor(r.t_land / CHECK_DT_S)) + 1):
            t = k * CHECK_DT_S
            p = route_pos(s, r, t)
            if p is None or p[2] <= 1.0:
                continue
            items = traffic.at(k) + [x for x in (other_at(r2, t) for r2 in others) if x is not None]
            for it in items:
                d = math.dist(p, it[1]) if it[0] == "p" else br._seg_dist(p, it[1], it[2], 1.0)
                if d < m - 1e-6:
                    return False
        return True

    t0 = math.ceil(t_off)
    while t0 <= t_off + horizon:
        sp = s.where(t0, e, pad)
        if sp.phase not in (cv.STATION, cv.WAIT, cv.ENTER):
            if sp.phase in (cv.CLIMB, cv.HOME, cv.DESCEND, cv.PAD):
                return None                              # on its way home: its schedule lands it on its pad
            t0 += 1.0
            continue
        here = tuple(sp.pos[:2])                        # on station, waiting or entering: on the search layer
        cands = []
        if _outside(s, here):
            cands.append(Route(e, t0, pad, 0.0, here, here, 0.0, s.zs, fm.leg_time(s.zs, s.descent, a)))
        climb_s = fm.leg_time(s.zr - s.zs, inp.climb_max_mps, a)
        start = tuple(s.where(t0 + climb_s, e, pad).pos[:2])
        for spot in sorted(reachable(s, start, spots), key=lambda q: math.dist(start, q))[:12]:
            tt = fm.leg_time(math.dist(start, spot), inp.v_max_mps, a)
            cands.append(Route(e, t0, pad, climb_s, start, spot, tt, s.zr, fm.leg_time(s.zr, s.descent, a)))
        cands.sort(key=lambda r: (r.t_land > deadline, r.t_land))
        for r in cands:
            if all(math.dist(r.spot, w) >= m - 1e-6 for w in taken) and clear(r):
                return r
        t0 += 1.0
    return None
