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
    out = []
    for x in np.arange(fx0 + m, fx1 - m + 1e-6, m):
        for y in np.arange(fy0 + m, fy1 - m + 1e-6, m):
            outside = x < x0 - m or x > x1 + m or y < y0 - m or y > y1 + m
            if outside and all(math.dist((x, y), p) >= 2 * m for p in keep_off):
                out.append((float(x), float(y)))
    return out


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
    t_first = math.ceil((t_c + CHECK_DT_S) / CHECK_DT_S) * CHECK_DT_S
    starts = [t_first] + [s.clock.step_time(k) for k in range(J, J + 4 * n + 4) if s.is_pause(k)][:START_STEPS]
    spots = candidate_spots(s)
    m = inp.min_sep_m
    a = inp.a_max_mps2
    others = [e for e in range(lo, J + 2 * n + 2) if e not in given_up and s.launches_on(e)]   # every drone that flies
    pads = {e: owner(e) for e in set(others) | set(given_up)}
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
            for spot in sorted(spots, key=lambda p: math.dist(start, p)):
                tt = fm.leg_time(math.dist(start, spot), inp.v_max_mps, a)
                cands.append(Route(g, t0, pad, climb_s, start, spot, tt, s.zr, fm.leg_time(s.zr, s.descent, a)))
            # in the limit if it can be; a drone already past it (a tolerated sortie) takes the earliest landing
            cands.sort(key=lambda r: (r.t_land > deadline, r.t_land))
            found = next((r for r in cands if clear(r, g)), None)
            if found is not None:
                break
        if found is not None:
            planned[g] = found
    return planned
