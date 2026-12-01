"""Brief B04 step 2 (a): a spare bridges the hole a lost drone leaves in the chain, one separation above its slot.

A drone lost on the line leaves its slot empty, and the hole rides outward one slot per step (07 D97): every drone
outboard of it has no route to the mast until it leaves the far end, 695-1320 s at R_COMM 50. Nothing on the line can
fill it (a move along the chain only moves the hole, and a drone moving into the silent drone's slot is unsafe if the
silent drone is still there: rule 3). Neighbours are one hop apart, so the two either side of the hole are two hops
apart, out of radio range at 50 (80 m).

A spare from the pads flies the lost drone's own scheduled point, but at least one separation (`R_SAFE + buffer`) above
the search layer: if the silent drone is in fact still there (its radio failed, or the link to it is cut), the spare is
straight above it, one separation away; if it fell or landed, it is below. From there both neighbours are in radio
range (at 50: hop 40 m, one separation up 25 m, 47.2 m), so the chain routes again. It searches nothing (the camera
decodes nothing from that height): the slot stays empty for 07 D121's recovery, which this does not change.

Layers. The spare cruises at two separations above the search layer (`z`): one above the return layer, where every
returning drone flies, so nothing scheduled comes near it there. Over the hole it relays from the highest of
two and one separation(s) up from which both neighbours stay within `reach_fraction` x R_COMM (`z_relay`; at 100
the cruise layer itself, at 50 the return layer's height); a returning drone that would pass within one separation
of it there is let through by a window spent up at the cruise layer (`high`).

Safety, from the shared schedule alone (as `land_out`, 07 D142): a route is taken only if, sampled every
`CHECK_DT_S`, it stays at least one separation from every scheduled drone and every other bridge's route, the lost
drone's own schedule included. On the apron (pads 6 m apart, one take-off and one landing a period) it is checked as
anywhere in the column over its pad from the ground to the highest it could be: from the launch command up to the
cruise layer (the autopilot's take-off has an uncertain start), and from the start of its descent for a whole landing
budget. It waits at the cruise layer over its pad before leaving and after coming back, so it needs only a short
window on the apron each way. Nothing else moves for it: the line keeps its schedule, so a lost or wrong order costs a
bridge, never separation. The GCS plans it and names the spare in its plan (`gcs.py`); the spare flies it only if the
order reaches it before the launch.

It leaves when the hole reaches the last slot (nobody is outboard any more), or earlier if the battery says so."""
from __future__ import annotations

import math
from dataclasses import dataclass

from . import conveyor as cv
from . import formation as fm

CHECK_DT_S = 0.5           # sampling of the separation check (a numerical step, not a world value)
START_DT_S = 1.0           # launch and descent times tried this far apart
REACH_DT_S = 2.0           # sampling of the reach check (a usefulness check, not a separation check)
LEAVE_TRIES = 4            # earlier leaving times tried (half a period apart) when no landing is clear


@dataclass(frozen=True)
class Route:
    entry: int                       # the lost drone's step: the bridge flies its scheduled point
    sysid: int                       # the spare
    pad: tuple[float, float]
    t0: float                        # launch command
    t_top: float                     # at the cruise layer over its pad by now at the latest
    z: float                         # cruise layer, height above its pad
    t_go: float                      # leaves its pad's column for the hole
    t_join: float                    # over the lost drone's point from here
    t_leave: float                   # leaves for home
    join_xy: tuple[float, float]
    leave_xy: tuple[float, float]
    home_s: float                    # transit home at the cruise layer
    t_desc: float                    # descent starts (it waits over its pad until then)
    descent_s: float
    land_hold_s: float               # the apron is taken this long from t_desc (a landing budget, scaled)
    z_relay: float = 0.0             # the relay layer over the hole (0: z)
    high: tuple[tuple[float, float], ...] = ()   # windows over the hole spent up at z (other traffic passes)
    layer_s: float = 0.0             # time to change between the two layers
    spot: tuple[float, float] | None = None   # 07 D175: it lands here on open ground instead of on its pad
    rejoin: bool = False             # 07 D195: the owner flies its own missed entry: on that entry's schedule from
                                     # `t_join + layer_s` (down from the cruise layer onto its slot) to its landing
    refill: bool = False             # D259: a spare flies a switched-off drone's entry as a rejoin (`plan_refill`)

    @property
    def t_land(self) -> float:
        return self.t_desc + self.land_hold_s

    def ready_s(self, s: "cv.Schedule") -> float:
        """When its drone is on its pad and charged again. A rejoin lands on the entry's own schedule, inside the
        landing budget from `t_desc` (`Schedule.ready_at`); a bridge's `t_land` is a budget from higher up, and one
        more budget is kept after it."""
        if self.rejoin:
            return self.t_land + s.swap
        return self.t_land + s.landing_budget + s.swap

    def as_dict(self) -> dict:
        return {"entry": self.entry, "sysid": self.sysid, "t0": round(self.t0, 2), "t_join": round(self.t_join, 2),
                "t_leave": round(self.t_leave, 2), "t_land": round(self.t_land, 2), "z": round(self.z, 2),
                "z_relay": round(self.z_relay or self.z, 2), "high": [[round(a, 1), round(b, 1)] for a, b in self.high],
                **({"rejoin": True} if self.rejoin else {}), **({"refill": True} if self.refill else {})}


def _lerp(a, b, k):
    return a[0] + k * (b[0] - a[0]), a[1] + k * (b[1] - a[1])


def z_over(s: "cv.Schedule", r: Route, t: float) -> float:
    """Height over the hole at t: the relay layer, except up at the cruise layer at the join, at the leave and in
    the windows `high` (a smooth leg of `layer_s` between the two, ending at the window's edges)."""
    lo = r.z_relay or r.z
    if lo >= r.z - 1e-9:
        return r.z
    dz = r.z - lo
    a = s.inp.a_max_mps2
    best = lo
    for w0, w1 in ((-math.inf, r.t_join), *r.high, (r.t_leave, math.inf)):
        if w0 <= t <= w1:
            return r.z
        if w1 < t < w1 + r.layer_s:                      # coming down after the window
            best = max(best, r.z - fm.leg_pos(dz, s.inp.climb_max_mps, a, t - w1))
        elif w0 - r.layer_s < t < w0:                    # going up before it
            best = max(best, lo + fm.leg_pos(dz, s.inp.climb_max_mps, a, t - (w0 - r.layer_s)))
    return best


def leg_inside(s: "cv.Schedule", a, b) -> bool:
    """07 D266: does the straight leg a -> b (x, y) stay inside the organisers' geofence, as `land_out.reachable` asks of
    a climb point (07 D263): the margin inside when it starts that far inside (a pad), else just inside? Without a fence
    (the frontier fallback, a schedule built without one) every leg is. A bridge's way out and way home are straight
    legs at its cruise layer; one that cuts the apron's side is slid along the edge by the safety layer, off the route
    the check passed (twin, fail2 R_COMM 100 seed 1: a refill slid into a line drone coming home on the same layer)."""
    from . import geofence
    f = geofence.of_schedule(s)
    if f is None:
        return True
    return f.segment_inside(a, b, f.margin if f.contains(a[0], a[1], f.margin) else 0.0)


def route_pos(s: "cv.Schedule", r: Route, t: float, lost_pad=None) -> tuple[float, float, float] | None:
    """(x, y, height) the route flies at t; None before the launch and once down. On the apron (before `t_top`,
    after `t_desc`) this is the planned climb or descent; the check takes the whole column there (`band`)."""
    inp = s.inp
    a = inp.a_max_mps2
    if t < r.t0 or t > r.t_land:
        return None
    if t < r.t_go:
        if t < r.t0 + inp.arm_to_air_s:
            return r.pad[0], r.pad[1], 0.0
        z = inp.takeoff_handoff_m + fm.leg_pos(r.z - inp.takeoff_handoff_m, inp.climb_max_mps, a,
                                               t - r.t0 - inp.arm_to_air_s)
        return r.pad[0], r.pad[1], min(r.z, z)
    if t < r.t_join:
        d = math.dist(r.pad, r.join_xy)
        k = fm.leg_pos(d, inp.v_max_mps, a, t - r.t_go) / d if d > 0 else 1.0
        x, y = _lerp(r.pad, r.join_xy, k)
        return x, y, r.z
    if r.rejoin and t >= r.t_join + r.layer_s:          # 07 D195: on its own entry's schedule from here
        return s.where(t, r.entry, r.pad).pos
    if t < r.t_leave:
        x, y, _ = s.where(t, r.entry, lost_pad or r.pad).pos
        return x, y, z_over(s, r, t)
    tau = t - r.t_leave
    dest = r.spot or r.pad
    if tau < r.home_s:
        d = math.dist(r.leave_xy, dest)
        k = fm.leg_pos(d, inp.v_max_mps, a, tau) / d if d > 0 else 1.0
        x, y = _lerp(r.leave_xy, dest, k)
        return x, y, r.z
    if t < r.t_desc:
        return dest[0], dest[1], r.z
    return dest[0], dest[1], max(0.0, r.z - fm.leg_pos(r.z, s.descent, a, t - r.t_desc))


def band(s: "cv.Schedule", r: Route, t: float) -> tuple[float, float] | None:
    """On the apron: the heights over its pad it may be at, at t (it can lift at the launch command at the
    earliest and must be up by `t_top`; it is somewhere above the ground until a landing budget after `t_desc`)."""
    inp = s.inp
    if r.t0 <= t < r.t_top:
        return 0.0, min(r.z, inp.takeoff_handoff_m + inp.climb_max_mps * (t - r.t0))
    if r.t_desc <= t <= r.t_land and r.spot is None:    # on open ground (07 D175) it is checked as a point
        return 0.0, max(inp.takeoff_handoff_m, route_pos(s, r, t)[2])
    return None


def _seg_dist(p, pad, z_hi, z_lo: float = 0.0) -> float:
    """Distance from p to the vertical segment over `pad` from z_lo to z_hi."""
    dz = 0.0 if z_lo <= p[2] <= z_hi else (p[2] - z_hi if p[2] > z_hi else z_lo - p[2])
    return math.hypot(math.dist(p[:2], pad), dz)


def _col_dist(pad1, b1, pad2, b2) -> float:
    """Distance between two vertical segments (pad, (lo, hi))."""
    gap = max(0.0, b2[0] - b1[1], b1[0] - b2[1])
    return math.hypot(math.dist(pad1, pad2), gap)


class _Traffic:
    """Every scheduled drone at the check's sample times, cached; each entry from every pad it may fly from (its
    owner now, and the spares a later hand-over may give it to). On the apron a scheduled drone is a column over its
    pad, from the ground to its scheduled height: from its launch command until the autopilot's take-off is planned
    to be over (plus the slack), and from its descent for the line's whole landing budget (the autopilot holds it
    over the pad near the ground for seconds after the planned descent ends: a spare launched beside such a lander
    passed it at 12.0 m in the first batch, `fail1_t900` at 100). Items: ("p", xyz) or ("c", pad, hi)."""

    def __init__(self, s: "cv.Schedule", pads: dict[int, list], slack_s: float, cut: dict | None = None):
        self.s, self.pads, self.slack = s, pads, slack_s
        self.cut = cut or {}                             # D259: entry -> no longer traffic from this time on
        self._c: dict[int, list] = {}
        # (entry, pad) -> earliest time seen back on its pad after its take-off. `Schedule.where` keeps a drone on its
        # pad from its touchdown on (every later branch is passed and its descent height only falls), so from then
        # the setpoint is known without computing it (07 D178: it was most of a bridge search's time)
        self._down: dict[tuple, float] = {}

    def at(self, k: int) -> list:
        if k not in self._c:
            s = self.s
            t = k * CHECK_DT_S
            hand = s.inp.takeoff_handoff_m
            out = []
            shared = getattr(s, "_t", None)              # 07 D232: the memo's, across the checks of one cycle
            for e, pl in self.pads.items():
                t_to = s.takeoff_at(e)
                if t < t_to - 1e-9 or t >= self.cut.get(e, math.inf):
                    continue
                ds = s.descent_start(e)
                for pad in pl:
                    if shared is not None:
                        key = (k, e, pad[0], pad[1], self.slack)
                        if key in shared:
                            if shared[key] is not None:
                                out.append(shared[key])
                            continue
                        n0 = len(out)
                    down = self._down.get((e, pad))
                    if down is not None and t >= down:
                        sp = cv.Setpoint(cv.PAD, (pad[0], pad[1], 0.0))
                    else:
                        sp = s.where(t, e, pad)
                        if sp.phase == cv.PAD and t >= t_to and (down is None or t < down):
                            self._down[(e, pad)] = t
                    if t_to <= t <= t_to + s.inp.arm_to_air_s + self.slack or ds <= t <= ds + s.landing_budget:
                        out.append(("c", pad, max(hand, sp.pos[2])))
                    elif sp.phase != cv.PAD and sp.pos[2] > 1.0:
                        out.append(("p", sp.pos))
                    if shared is not None:
                        shared[key] = out[n0] if len(out) > n0 else None
            self._c[k] = out
        return self._c[k]


def layers(s: "cv.Schedule") -> list[float]:
    m = s.inp.min_sep_m
    return [s.zs + 2.0 * m, s.zs + m]


def _reach_ok(s: "cv.Schedule", e: int, z: float, t1: float, t2: float, pads, reach_m: float) -> bool:
    """Both chain neighbours of entry e (the drones that entered one step later and one step earlier) within
    reach of height z over its point over [t1, t2], whenever they are on station."""
    lost_pad = pads.get(e)
    t = t1
    while t <= t2:
        if s.slot_q(t, e) is None:                      # a future entry: not on station yet
            t += REACH_DT_S
            continue
        x, y, _ = s.where(t, e, lost_pad).pos
        for nb in (e - 1, e + 1):
            pad = pads.get(nb)
            if pad is None:
                continue
            sp = s.where(t, nb, pad)
            if sp.phase != cv.STATION:                  # entering or leaving: not a neighbour on the chain yet
                continue
            if math.dist((x, y, z), sp.pos) > reach_m:
                return False
        t += REACH_DT_S
    return True


def low_s(r: Route) -> float:
    """Time over the hole on the relay layer (where it relays): the follow less the windows up and the layer legs."""
    if not r.z_relay or r.z_relay >= r.z - 1e-9:
        return max(0.0, r.t_leave - r.t_join)
    tot = r.t_leave - r.t_join - 2.0 * r.layer_s
    for w0, w1 in r.high:
        tot -= (min(w1, r.t_leave) - max(w0, r.t_join)) + 2.0 * r.layer_s
    return max(0.0, tot)


class _Memo:
    """The schedule `s` with `where` memoised for one search (07 D178). A search asks where the lost entry is at the
    same sample times once for every launch time and leave it tries (its follow and its relay-layer conflicts were
    most of a search's time after the landing loop was split). `where` is a pure function of the clock and `s` does
    not change during a search, so every answer is the one `s` gives. Everything else is `s`'s own."""

    __slots__ = ("_s", "_w", "_t", "_r", "_wi")

    # 07 D232: phases `Schedule.where` returns without reading `pad`, from the entrant's step time on: waiting at the
    # entry point, entering, on station, climbing out (every branch before them tests only `t` and `e`)
    PAD_FREE = (cv.WAIT, cv.ENTER, cv.STATION, cv.CLIMB)

    def __init__(self, s: "cv.Schedule"):
        self._s, self._w, self._wi = s, {}, {}
        # 07 D232: shared by every check that holds this memo (one planning cycle): a scheduled drone's traffic item
        # at a sample, by (k, entry, pad, slack), and an excursion's item at a time, by (route, t). Both pure functions
        # of `s` and their key; the route is kept with its item so its id cannot be reused while the memo lives
        self._t, self._r = {}, {}

    def route_item(self, r, t: float):
        key = (id(r), t)
        got = self._r.get(key)
        if got is None or got[0] is not r:
            got = self._r[key] = (r, r.item_at(self, t))
        return got[1]

    def where(self, t: float, e: int, pad) -> "cv.Setpoint":
        key = (t, e, pad[0], pad[1])
        sp = self._w.get(key)
        if sp is None:
            sp = self._wi.get((t, e))                    # 07 D232: the same answer from any pad
            if sp is None:
                sp = self._s.where(t, e, pad)
                if sp.phase in self.PAD_FREE and t >= self._s.clock.step_time(e):
                    self._wi[(t, e)] = sp
            self._w[key] = sp
        return sp

    def __getattr__(self, name):
        return getattr(self._s, name)


class _Check:
    """The separation check of a bridge route against the schedule `s` (every scheduled drone, from every pad it may
    fly from) and `others_routes`, by `CHECK_DT_S` samples: `plan`'s own, shared with `recall` (07 D175)."""

    def __init__(self, s: "cv.Schedule", e: int, sysid: int, t_order: float, owner, others_routes=(), spares=(),
                 takeoff_slack_s: float = 3.0, memo: "_Memo | None" = None, gone_from: float | None = None):
        # 07 D232: a caller planning many routes against the same `s` in one cycle may share one memo between them
        assert memo is None or memo._s is s, "a memo of another schedule"
        self.s, self.others = (memo if memo is not None else _Memo(s)), tuple(others_routes)
        self.m = s.inp.min_sep_m
        self.pad = s.pads[sysid]
        n = s.ch.n_slots
        lo = max(1, e - 2 * n - 4)
        spare_pads = [s.pads[x] for x in spares if x != sysid and x in s.pads]
        pads, own = {}, {}
        for j in range(lo, e + 3 * n + 4):
            if not s.launches_on(j):
                continue
            o = owner(j)
            p0 = s.pads.get(o) if o is not None else None
            own[j] = p0
            if j == e and o == sysid:
                continue                                 # 07 D195: its own missed entry is the route itself
            # a hand-over moves only a turn whose take-off is at least T_eff after it is made (07 D99): earlier turns
            # fly from their owner's pad; later ones may fly from any spare's
            movable = s.t_eff is not None and s.takeoff_at(j) >= t_order + s.t_eff - 1e-9
            pads[j] = ([p0] if p0 is not None else []) + ([p for p in spare_pads if p != p0] if movable else [])
        self.own = own
        # D259: entry e's own schedule is traffic only until `gone_from` (a switched-off drone leaves it on its landing
        # route then, which is in `others_routes`); from then on its slot is free for a refill
        cut = {} if gone_from is None else {e: gone_from}
        self.traffic = _Traffic(self.s, pads, takeoff_slack_s, cut)     # 07 D232: through the memo (was `s` itself)
        self.lost_pad = own.get(e) or self.pad

    def hits(self, p, k, col=None) -> bool:
        """Is p (or the column `col` = (lo, hi) over its pad) within one separation of any traffic at sample k?"""
        s, m, pad = self.s, self.m, self.pad
        for it in self.traffic.at(k):
            if it[0] == "p":
                q = it[1]
                d = _seg_dist(q, pad, col[1], max(col[0], 1.0)) if col else math.dist(p, q)
            elif col:
                d = _col_dist(pad, (max(col[0], 1.0), col[1]), it[1], (1.0, it[2]))
            else:
                d = _seg_dist(p, it[1], it[2], 1.0)
            if d < m - 1e-6:
                return True
        t = k * CHECK_DT_S
        for r2 in self.others:
            if hasattr(r2, "dist_to"):                   # B12 (07 D212): an excursion (residual.Excursion)
                if r2.dist_to(s, t, p, col, pad) < m - 1e-6:
                    return True
                continue
            if not isinstance(r2, Route):                # a switched-off drone's landing (land_out.Route, 07 D145)
                from .land_out import route_pos as lo_pos
                q = lo_pos(s, r2, t) if t >= r2.t0 else None
                if q is not None and q[2] > 1.0:
                    d = _seg_dist(q, pad, col[1], max(col[0], 1.0)) if col else math.dist(p, q)
                    if d < m - 1e-6:
                        return True
                continue
            q = route_pos(s, r2, t, None)
            b2 = band(s, r2, t)
            if b2 is None and (q is None or q[2] <= 1.0):
                continue                                 # D259: on the apron the whole column counts, as for the
                # schedule's own drones (`_Traffic`): the autopilot holds a lander near the ground after its planned
                # descent ends. Twin, R_COMM 50 fail1 seed 26: an outer-search piece launched 6 m beside a refill still
                # 1.2 m up over its pad (planned height under 1 m, so skipped) and passed it at 6.0 m
            if col and b2:
                d = _col_dist(pad, (max(col[0], 1.0), col[1]), r2.pad, (max(b2[0], 1.0), b2[1]))
            elif col:
                d = _seg_dist(q, pad, col[1], max(col[0], 1.0))
            elif b2:
                d = _seg_dist(p, r2.pad, b2[1], max(b2[0], 1.0))
            else:
                d = math.dist(p, q)
            if d < m - 1e-6:
                return True
        return False

    def clear_span(self, r: Route, t1: float, t2: float) -> bool:
        s = self.s
        for k in range(int(math.ceil(t1 / CHECK_DT_S)), int(math.floor(t2 / CHECK_DT_S)) + 1):
            t = k * CHECK_DT_S
            b = band(s, r, t)
            if b is not None:
                if self.hits(None, k, b):
                    return False
                continue
            p = route_pos(s, r, t, self.lost_pad)
            if p is not None and p[2] > 1.0 and self.hits(p, k):
                return False
        return True


def plan(s: "cv.Schedule", e: int, sysid: int, t_order: float, owner, others_routes=(), spares=(),
         reach_fraction: float = 0.95, takeoff_slack_s: float = 3.0, max_wait_s: float | None = None,
         min_cover_s: float = 0.0, land_by: float = math.inf) -> Route | None:
    """A bridge for lost entry `e`, flown by spare `sysid` from its pad (`s.pads`), launched no earlier than
    `t_order` and no later than `max_wait_s` after it (default: while the hole lasts); or None. `owner(j)` gives the sysid
    flying entry j (the roster in force); `spares` the other drones a later hand-over may give a turn to (each
    entry is checked from their pads too). `others_routes`: bridges already planned. The route is clear by
    `CHECK_DT_S` samples of all of them, lands inside `T_MAX_BATTERY - landing_reserve`, and relays over the hole
    for at least `min_cover_s`. 08 I35: it is down by `land_by` (the spare's next turn, the line's last landing); when
    the search as before finds no route down by then (a busy apron leaves the spare's pad free for a landing only for
    seconds between long gaps), it searches again with that deadline, leaving the hole early for a clear descent."""
    inp = s.inp
    m = inp.min_sep_m
    a = inp.a_max_mps2
    pad = s.pads.get(sysid)
    if pad is None:
        return None
    t_end = s.clock.step_time(s.exit_step(e) - 1)       # the hole moves into the last slot: nobody beyond it
    if t_end <= t_order:
        return None
    chk = _Check(s, e, sysid, t_order, owner, others_routes, spares, takeoff_slack_s)
    own, lost_pad, hits, clear_span = chk.own, chk.lost_pad, chk.hits, chk.clear_span
    limit = inp.t_max_s - inp.landing_reserve_s
    z_hi = s.zs + 2.0 * m
    if owner(e) == sysid:
        return _plan_rejoin(s, e, sysid, t_order, chk, z_hi, takeoff_slack_s, max_wait_s, min_cover_s)
    z_lo = next((z for z in layers(s) if _reach_ok(s, e, z, t_order, t_end, own, reach_fraction * inp.r_comm_m)),
                None)
    if z_lo is None:
        return None                                     # no layer keeps both neighbours in reach: no use
    layer_s = fm.leg_time(z_hi - z_lo, inp.climb_max_mps, a) if z_hi > z_lo + 1e-9 else 0.0
    climb_s = inp.arm_to_air_s + takeoff_slack_s + fm.leg_time(z_hi - inp.takeoff_handoff_m, inp.climb_max_mps, a)
    descent_s = fm.leg_time(z_hi, s.descent, a)
    land_hold_s = s.landing_budget + (z_hi - s.zr) / max(s.descent, 1e-6)     # the line's budget, from higher up
    max_wait = (t_end - t_order) if max_wait_s is None else max_wait_s

    low_hit: dict[int, bool] = {}                      # k -> the relay layer over the hole blocked (07 D178)

    def conflicts_low(tj: float, tl: float) -> list[float]:
        out = []
        if layer_s == 0.0:
            return out
        for k in range(int(math.ceil(tj / CHECK_DT_S)), int(math.floor(tl / CHECK_DT_S)) + 1):
            h = low_hit.get(k)
            if h is None:                               # the same point and traffic whatever the launch or leave
                x, y, _ = chk.s.where(k * CHECK_DT_S, e, lost_pad).pos
                h = low_hit[k] = hits((x, y, z_lo), k)
            if h:
                out.append(k * CHECK_DT_S)
        return out

    def windows(ts: list[float]) -> tuple[tuple[float, float], ...]:
        w: list[list[float]] = []
        for t in ts:
            if w and t - w[-1][1] <= 2.0 * layer_s + 2.0 * CHECK_DT_S:
                w[-1][1] = t
            else:
                w.append([t, t])
        return tuple((a0 - 2.0 * CHECK_DT_S, a1 + 2.0 * CHECK_DT_S) for a0, a1 in w)

    def stub(t0, t_go, tj, join_xy, tl=math.inf, lxy=(0.0, 0.0), home=0.0, t_desc=math.inf, hi=()):
        return Route(e, sysid, pad, t0, t0 + climb_s, z_hi, t_go, tj, tl, join_xy, lxy, home, t_desc, descent_s,
                     land_hold_s, z_lo, hi, layer_s)

    desc_ok: dict[float, bool] = {}                     # td -> its descent column clear (07 D178)

    def desc_clear(td: float, r: Route) -> bool:
        ok = desc_ok.get(td)
        if ok is None:
            ok = desc_ok[td] = clear_span(r, td, r.t_land)
        return ok

    out: dict[float, tuple | None] = {}                 # t0 -> (t_go, tj, join_xy): take-off and way out clear

    def way_out(t0: float):
        if t0 not in out:
            t_top = t0 + climb_s
            res = None
            if clear_span(stub(t0, t_top, math.inf, pad), t0, t_top):     # the take-off column: wait for a gap
                t_go = t_top
                tj = t_go                               # rendezvous with the moving slot point, arriving at rest
                for _ in range(8):
                    tj = t_go + fm.leg_time(math.dist(pad, s.where(tj, e, lost_pad).pos[:2]), inp.v_max_mps, a)
                if tj + 2.0 * layer_s >= t_end - min_cover_s:
                    res = "late"
                elif s.slot_q(tj, e) is not None:
                    join_xy = tuple(s.where(tj, e, lost_pad).pos[:2])
                    if leg_inside(s, pad, join_xy) and clear_span(stub(t0, t_go, tj, join_xy), t_top, tj):
                        res = (t_go, tj, join_xy)
            out[t0] = res
        return out[t0]

    def worth(r: Route) -> bool:
        """08 I35: a route of the second search relays at least as long as it flies to and from the hole. The line's
        connectivity counts every airborne drone, and on its way out and home the spare is often out of reach (a
        21 s relay for 214 s airborne lowered it: B05 gate flight `fail1` seed 4 at R_COMM 100)."""
        return low_s(r) >= (r.t_join - r.t0) + (r.t_land - r.t_leave) - 1e-6

    def early_leave(t0, t_go, tj, join_xy, deadline: float) -> Route | None:
        """08 I35: no landing on its pad is clear after leaving near the hole's end. Take the clear descents before
        `deadline`, latest first, and leave the hole the latest it can to be over its pad by that descent; the first
        route clear throughout (the same checks as the leaves above) relays longest for this launch, and is taken if
        it is `worth` flying."""
        td = math.floor((deadline - land_hold_s) / START_DT_S) * START_DT_S
        while td > tj + 2.0 * layer_s:
            if desc_clear(td, stub(t0, t_go, tj, join_xy, math.inf, join_xy, 0.0, td)):
                tl = min(t_end, td)
                while True:                             # the latest leave from which home ends by td
                    lxy = tuple(s.where(tl, e, lost_pad).pos[:2])
                    home = fm.leg_time(math.dist(lxy, pad), inp.v_max_mps, a)
                    if tl + home <= td + 1e-6 or tl <= tj:
                        break
                    tl = min(tl - CHECK_DT_S, td - home)
                if tl - tj - 2.0 * layer_s < min_cover_s or tl <= tj:
                    return None                         # every earlier descent relays less still
                if not leg_inside(s, lxy, pad):         # 07 D266: its way home inside the geofence
                    td -= START_DT_S
                    continue
                hi = windows(conflicts_low(tj, tl))
                r = stub(t0, t_go, tj, join_xy, tl, lxy, home, td, hi)
                if clear_span(r, tj, td - CHECK_DT_S) and desc_clear(td, r):
                    return r if worth(r) else None      # every earlier descent relays less still
            td -= START_DT_S
        return None

    def search(by: float, early: bool) -> Route | None:
        t0 = math.ceil(t_order / START_DT_S) * START_DT_S
        while t0 <= t_order + max_wait:
            deadline = min(t0 + limit, by)              # down by then
            w = way_out(t0)
            if w == "late":
                return None
            if w is None:
                t0 += START_DT_S
                continue
            t_go, tj, join_xy = w
            for i in range(LEAVE_TRIES):
                tl = min(t_end - i * 0.5 * s.ch.period_s, deadline - land_hold_s)
                if tl - tj - 2.0 * layer_s < min_cover_s or tl <= tj:
                    break
                lxy = tuple(s.where(tl, e, lost_pad).pos[:2])
                home = fm.leg_time(math.dist(lxy, pad), inp.v_max_mps, a)
                if not leg_inside(s, lxy, pad):         # 07 D266: its way home inside the geofence
                    continue
                hi = windows(conflicts_low(tj, tl))
                if not clear_span(stub(t0, t_go, tj, join_xy, tl, lxy, home, math.inf, hi), tj, tl + home):
                    continue
                td = math.ceil((tl + home) / START_DT_S) * START_DT_S
                # wait over its pad for a gap on the apron. The same samples as `clear_span(r, tl + home, r.t_land)`,
                # split (07 D178): before td it waits at one point, the same whatever td, so each waiting sample is
                # checked once, in order, and a blocked one ends the search for this leave (every later descent
                # waits through it too); from td the descent column depends on td alone, so each is checked once
                kw = int(math.ceil((tl + home) / CHECK_DT_S))    # waiting samples before kw are clear
                while td + land_hold_s <= deadline + 1e-6:
                    r = stub(t0, t_go, tj, join_xy, tl, lxy, home, td, hi)
                    k_td = int(math.ceil(td / CHECK_DT_S))
                    while kw < k_td and clear_span(r, kw * CHECK_DT_S, kw * CHECK_DT_S):
                        kw += 1
                    if kw < k_td:
                        break
                    if desc_clear(td, r) and (not early or worth(r)):
                        return r
                    td += START_DT_S
            if early:
                r = early_leave(t0, t_go, tj, join_xy, deadline)
                if r is not None:
                    return r
            t0 += START_DT_S
        return None

    # 08 I35: first the search as before (07 D144, D178); only if it finds no route down by `land_by`, the search
    # with that deadline and an early leave into a clear descent, for a route `worth` flying. A route the first
    # search finds is kept unchanged
    r = search(math.inf, False)
    if r is not None and r.t_land <= land_by + 1e-6:
        return r
    return search(land_by, True)


def _plan_rejoin(s: "cv.Schedule", e: int, sysid: int, t_order: float, chk: _Check, z_hi: float,
                 takeoff_slack_s: float, max_wait_s: float | None, min_cover_s: float,
                 low: bool = False) -> Route | None:
    """07 D195: the owner of entry `e`, which missed that turn (held on its pad, 07 D149), flies it late. It takes off
    and flies out at a cruise layer (checked: its take-off column, the way out), meets its slot point there and comes
    straight down onto it on the slot's own track (checked: the descent), and from then on flies
    `Schedule.where(t, e, its pad)`: the entry's own slot, exit, home leg and landing, which the schedule keeps clear of
    every other entry as it does for any drone on the line. That part is checked too (every scheduled drone, every other
    bridge and landing route): a route that fails anywhere is not flown.
    Cruise layers, lowest first: the return layer, then a bridge's cruise layer `z_hi`. The return layer is where the
    line's drones fly home, so it is clear only before the first exits or between them (the check decides); a lower
    cruise layer is a shorter climb, and the take-off column over a pad in the middle of the apron is free for only one
    short window a period (a 35 s climb to 70 m at `R_COMM` 50 used the whole window, so one late launch a period).
    It flies only while the slot has at least `min_cover_s` on station after it is down on it.
    `low` (D261, a refill): at each launch time, after those two, the search layer itself, as the line's own entrants
    fly out to the waiting point: a climb to the slot's height and straight out onto the slot. A climb to the return
    layer or above meets every drone flying home over the apron at that layer, and with the landings and take-offs of
    the pads beside it that left no launch time a period clear (twin, Q3 with both losses at R_COMM 100: the gate link's
    refill ordered at 1511 s had its first clear launch at 2184 s, after the line's end)."""
    inp = s.inp
    a = inp.a_max_mps2
    pad = s.pads[sysid]
    t_exit = s.clock.step_time(s.exit_step(e))           # the entry climbs out of the line here
    t_desc = s.descent_start(e)
    descent_s = fm.leg_time(s.zr, s.descent, a)
    limit = inp.t_max_s - inp.landing_reserve_s
    max_wait = (t_exit - t_order) if max_wait_s is None else max_wait_s
    cruise = [(z, inp.arm_to_air_s + takeoff_slack_s + fm.leg_time(z - inp.takeoff_handoff_m, inp.climb_max_mps, a),
               fm.leg_time(z - s.zs, inp.climb_max_mps, a))
              for z in sorted({s.zr, z_hi}) if z > s.zs + 1e-9]
    if low:                                              # D261: tried last, so a route found before is kept
        cruise.append((s.zs, inp.arm_to_air_s + takeoff_slack_s
                       + fm.leg_time(max(0.0, s.zs - inp.takeoff_handoff_m), inp.climb_max_mps, a), 0.0))
    t0 = math.ceil(t_order / START_DT_S) * START_DT_S
    while t0 <= t_order + max_wait:
        if t_desc + s.landing_budget > t0 + limit + 1e-6:
            return None                                  # its landing would be past its battery limit
        for z, climb_s, layer_s in cruise:
            t_top = t0 + climb_s
            r = Route(e, sysid, pad, t0, t_top, z, t_top, math.inf, t_exit, pad, pad, 0.0, t_desc, descent_s,
                      s.landing_budget, s.zs, (), layer_s, None, True)
            if not chk.clear_span(r, t0, t_top):         # the take-off column
                continue
            tj = t_top                                   # rendezvous with the moving slot point, arriving at rest
            for _ in range(8):
                tj = t_top + fm.leg_time(math.dist(pad, s.where(tj, e, pad).pos[:2]), inp.v_max_mps, a)
            if tj + layer_s + min_cover_s >= t_exit - layer_s or s.slot_q(tj, e) is None:
                continue                                 # too little of its slot left
            r = _with(r, t_join=tj, join_xy=tuple(s.where(tj, e, pad).pos[:2]))
            if not leg_inside(s, pad, r.join_xy):        # 07 D266: its way out inside the geofence
                continue
            if chk.clear_span(r, t_top, r.t_land):       # the way out, the descent onto the slot, then the schedule
                return r
        t0 += START_DT_S
    return None


def plan_refill(s: "cv.Schedule", e: int, sysid: int, t_order: float, owner, others_routes=(), spares=(),
                takeoff_slack_s: float = 3.0, gone_from: float = math.inf, min_cover_s: float = 0.0) -> Route | None:
    """D259: spare `sysid` takes over entry `e` of a drone switched off from the panel (07 D145), in its slot: the
    route of a rejoin (07 D195, `_plan_rejoin`) flown from the spare's pad, so from `t_join + layer_s` it is on entry
    e's own schedule at the search layer (slot, exit, home leg) and lands on its own pad in e's landing window. A bridge
    one separation above the slot (`plan`) cannot reach both neighbours on a line spaced at the reach fraction; a drone
    in the slot can, and it holds the slot (07 D121). Entry e's own schedule stays in the check until `gone_from`, when
    the switched-off drone leaves it on its landing route (in `others_routes`, as the GCS planned it); a drone only
    judged lost by silence may still fly that schedule, so the GCS never asks for this then. The same separation check
    as every route here (every scheduled drone from every pad it may fly from, every other route), the same battery
    limit (a later take-off than e's own on the same landing). None if no launch before e's exit is clear."""
    if owner(e) == sysid or sysid not in s.pads:
        return None
    if s.clock.step_time(s.exit_step(e)) <= t_order:
        return None
    chk = _Check(s, e, sysid, t_order, owner, others_routes, spares, takeoff_slack_s, gone_from=gone_from)
    r = _plan_rejoin(s, e, sysid, t_order, chk, s.zs + 2.0 * s.inp.min_sep_m, takeoff_slack_s, None, min_cover_s,
                     low=True)
    return None if r is None else _with(r, refill=True)


def _with(r: Route, **kw) -> Route:
    return Route(**{**{f: getattr(r, f) for f in Route.__dataclass_fields__}, **kw})


def taken_spots(routes) -> list[tuple[float, float]]:
    """07 D175: the open-ground spots the routes land on (a drone landed there stays there), and the reserve spots outer-
    search routes may come down on after a T_MAX_BATTERY drop (`residual.Excursion.reserve`, B15 merge)."""
    out = [tuple(r.spot) for r in routes if getattr(r, "spot", None) is not None]
    return out + [tuple(q) for r in routes if (q := getattr(r, "reserve", None)) is not None
                  and q != getattr(r, "spot", None)]


def recall(s: "cv.Schedule", r: Route, t_c: float, owner, others_routes=(), spares=(),
           takeoff_slack_s: float = 3.0) -> tuple[Route | None, bool]:
    """07 D175: the bridge `r` when the schedule becomes `s` at `t_c` (a T_MAX_BATTERY drop, `Schedule.with_tmax`). Its
    route was checked against the old schedule only; the new one moves the line's landings and sends the leavers home
    on the return layer, which is the relay layer at R_COMM 50. So the bridge goes home by the way its design keeps
    clear of every scheduled drone, and lands in a gap the new schedule leaves:
    - not launched by `t_c`: the order is dropped (None);
    - out to the hole or over it: it leaves now, up to the cruise layer in place (the leave's own layer change, from
      `t_c`), home at the cruise layer, and waits over its pad;
    - on its way home or waiting: the same path;
    - descending (`t_desc` <= `t_c`): unchanged (its landing is under way).
    Its descent is the first, `START_DT_S` apart, whose remaining route from `t_c` is clear by `_Check` of the new
    schedule and of the drones the drop gives up (`land_out.plan`, their spots taken), before its battery limit under the
    new T_MAX_BATTERY. If none is (the unwind lands a drone on the apron about every period, so its pad's column is
    seldom free for a whole landing), it lands on open ground as a given-up drone does (07 D142): from where it leaves,
    at the cruise layer to the nearest free spot whose route is clear and lands inside the limit (`spot`). Only if
    neither exists does it take the earliest pad descent (the second value is then False, for the log). A pure
    function of (schedule, route, time, roster), so the spare and the GCS compute the same route."""
    from . import land_out as lo
    if t_c < r.t0:
        return None, True
    if t_c >= r.t_desc:
        return r, True
    inp = s.inp
    a = inp.a_max_mps2
    m = inp.min_sep_m
    if r.rejoin:
        # 07 D195: down on its own entry's slot, it is a drone of the line: the new schedule flies that entry (its
        # unwind included) as it flies every airborne entry, if that landing is inside its battery limit from its own
        # launch. Otherwise (on its way out, coming down onto the slot, or past the limit) it goes home as a bridge
        # over the hole does, from the cruise layer, and lands from there
        td = s.descent_start(r.entry)
        if t_c >= r.t_join + r.layer_s and td + s.landing_budget <= r.t0 + inp.t_max_s - inp.landing_reserve_s + 1e-6:
            return _with(r, t_desc=td), True
        z_hi = r.z
        r = _with(r, rejoin=False, descent_s=fm.leg_time(z_hi, s.descent, a),
                  land_hold_s=s.landing_budget + (z_hi - s.zr) / max(s.descent, 1e-6))
    gone = tuple(lo.plan(s, s.changes[-1][3], lambda k: s.pads.get(owner(k)), t_c).values()) if s.changes else ()
    others = tuple(others_routes) + gone
    chk = _Check(s, r.entry, r.sysid, t_c, owner, others, spares, takeoff_slack_s)
    if t_c < r.t_leave:
        if t_c < r.t_join:                              # still on its way out at the cruise layer: turn back here
            p = route_pos(s, r, t_c, chk.lost_pad)
            tl = t_c
            lxy = (p[0], p[1]) if p is not None else r.pad
            tj = t_c
        else:                                           # over the hole: up to the cruise layer, then home
            tl = max(t_c + r.layer_s, r.t_join)
            lxy = tuple(s.where(tl, r.entry, chk.lost_pad).pos[:2])
            tj = r.t_join
        base = _with(r, t_go=min(r.t_go, tj), t_join=tj, t_leave=tl, join_xy=r.join_xy if tj == r.t_join else lxy,
                     leave_xy=lxy, home_s=fm.leg_time(math.dist(lxy, r.pad), inp.v_max_mps, a), t_desc=math.inf,
                     high=tuple(w for w in r.high if w[0] < t_c))      # windows begun stay; later ones go
    else:
        base = _with(r, t_desc=math.inf)
    arrive = base.t_leave + base.home_s
    limit = r.t0 + inp.t_max_s - inp.landing_reserve_s
    last = limit - r.land_hold_s
    soonest = math.ceil(max(arrive, t_c) / START_DT_S) * START_DT_S
    td = soonest
    first = None
    # the samples of `clear_span(cand, t_c, cand.t_land)`, split as `plan`'s landing (07 D178): those before td are
    # the same whatever td (checked once, in order; a blocked one ends the pad search), the descent from td on
    kw = int(math.ceil(t_c / CHECK_DT_S))
    while td <= last + 1e-6:
        cand = _with(base, t_desc=td)
        first = first or cand
        k_td = int(math.ceil(td / CHECK_DT_S))
        while kw < k_td and chk.clear_span(cand, kw * CHECK_DT_S, kw * CHECK_DT_S):
            kw += 1
        if kw < k_td:
            break
        if chk.clear_span(cand, td, cand.t_land):
            return cand, True
        td += START_DT_S
    # open ground (07 D142's spots): it leaves for the spot from where it would have left for home
    if base.t_leave >= t_c:
        tl, lxy = base.t_leave, base.leave_xy
    else:
        tl = t_c
        p = route_pos(s, base, t_c, chk.lost_pad)
        lxy = (p[0], p[1]) if p is not None else base.pad
    taken = taken_spots(others)
    spots = [q for q in lo.candidate_spots(s) if all(math.dist(q, w) >= m - 1e-6 for w in taken)]
    for q in sorted(lo.reachable(s, lxy, spots), key=lambda q: math.dist(lxy, q))[:12]:     # 07 D263
        home = fm.leg_time(math.dist(lxy, q), inp.v_max_mps, a)
        cand = _with(base, t_leave=tl, leave_xy=lxy, home_s=home, t_desc=tl + home, spot=q)
        if cand.t_desc + cand.descent_s > limit + 1e-6:
            continue
        if chk.clear_span(cand, t_c, cand.t_land):
            return cand, True
    if first is None:                                   # already past its limit: land as soon as it is home
        first = _with(base, t_desc=soonest)
    return first, False
