"""Conveyor line: geometry and sizing (docs/00 §4, 07 D60-D63, D68-D70, brief B02). Pure functions.

One ordered chain of slots runs from the GCS to the far side of the search area:

    slot 1            the gate relay: fixed, at most one radio spacing from the GCS mast, clear of every pad
    slots 2 .. L      the arm: relays between the gate and the near end of the search line
    slots L+1 .. N    the search line: across the area, footprints touching, sweeping back and forth

Every slot position is a function of (slot number, mission time, live parameters, manifest
geometry) and of nothing else, so a drone that knows its slot number knows where to be with no
message from anyone. Rotation, repair and re-spacing are all "move one slot outward" (00 §4); this
module says where the slots are, how a drone gets from one slot to the next, and how many slots the
fleet, the battery and the apron can sustain.

Frame. The line lies along the area axis that points away from the GCS ("u": 0 at the near edge,
growing away from the GCS); it sweeps along the other axis ("w"). For the organisers' world (S1,
S2) u is east and w is north, but nothing here assumes that.

The arm (07 D68). Its ends move apart and together as the line sweeps (by a factor of 2.4 to 3.9 in
the organisers' world) and neighbours must stay between R_SAFE + buffer and the radio spacing, so
it cannot simply stretch. It is one smooth curve of constant length: a straight leg, a bend, a
middle leg, an equal bend the other way, a straight leg. The bends open and close together, so the
curve leaves the gate and arrives at the line in the same direction, and is nearly straight at the
longest reach and folded like a Z at the shortest. Relays sit at equal distances along the curve.
Because the chain is one curve with no sharp corner, a rotation step is every drone sliding along
it to the next slot at the same moment, and two drones never pass each other. (The first version
folded at one sharp elbow: it could not fold at all with an odd number of hops, and where it could,
two drones in a step passed within 13 to 15 m of each other at the elbow.)

The split chain (07 D133, brief B02 F6). Where the line cannot cover the width (at R_COMM 50 the battery and the
apron hold the chain to about 16 drones, 7 of them relays), `design` also tries one chain of slots one hop apart
along gate -> arm -> line in which the arm is only as long as it must be to reach the line's start at the current
sweep position (times 1 + a small slack, and at least a fixed minimum, folded in the same Z where the reach is
shorter): the relays the arm does not need there extend the line. The line's length then changes with the sweep, it
slides along itself as the arm grows and shrinks, and the sweep slows (`Chain.sweep_mps`) so a slide keeps its speed
and is no longer than today's line's. It is used only where it covers more of the area (`covered_fraction` is then
an area share, row by row); the same checks apply.

A step, as `design` checks it:
  1. the drone in the last slot climbs straight up to the return layer; nobody else moves;
  2. every other drone slides one slot outward along the chain, all at the same fraction of the way
     (`slot_point(ch, w, slot + f)`), while the line keeps sweeping.
`design` checks every pair of drones at rest and during phase 2 over a whole sweep, the hop
lengths, the distance to every pad, the geofence and the speed the slots themselves move at, and
reports a configuration it cannot hold instead of returning one that breaks a rule (S32).
NOT covered here, and owed by the code that flies it (brief B02): the entry of the new drone from
its pad to slot 1 (it must stay R_SAFE + buffer from the drone leaving the gate, yet be in radio
range of it before that drone passes R_COMM from the mast), and phase 1 finishing before phase 2.

The apron (07 D62, D69). Take-offs end at step times. A returning drone starts its descent
`landing_start_s` after the step at which it left the line: on arrival if the landing then ends
before the next take-off must begin, otherwise at the next step time (it holds over its pad on the
return layer). With one landing and one take-off after the other the period must be at least
landing + take-off ("sequential"). A take-off may overlap a landing ("overlap", period at least the
longer of the two) only if the lander's pad is R_SAFE + buffer clear of the whole departure track
of the launching pad, at every step, which needs a launch order (`launch_order`) and is rarely
possible on a compact apron.

Nothing here is a result: sizes come out of the stated inputs. Units: metres, seconds.
"""

from __future__ import annotations

import functools
import math
from dataclasses import asdict, dataclass, field, replace

import numpy as np

# Resolutions and shape choices of this algorithm (not world values, docs/04). Everything about the
# world, the fleet, the vehicle and the evaluators' parameters arrives in ChainInputs.
SWEEP_SAMPLES = 97                      # sweep positions checked by `design`
STEP_SAMPLES = 16                       # a step is checked at f = 0, 1/16, ..., 1
ARM_SLACK = (0.04, 0.08, 0.15, 0.25)    # arm length beyond the longest reach, as a fraction of it, tried in turn
ARM_RADIUS = (0.55, 0.7, 0.9)           # bend radius as a fraction of R_SAFE + buffer, tried in turn
ARM_FOLD_MARGIN = 0.97                  # the arm can fold down to this fraction of the shortest reach
GATE_FRACTIONS = (1.0, 0.85, 0.7)       # gate distance from the mast as a fraction of the radio spacing, tried in turn
ORDER_SEARCH_NODES = 20000              # give up looking for a launch order after this many tries
MEAN_WAIT_FACTOR = 2.0 / 3.0            # mean wait for a uniformly placed site under a back-and-forth sweep, in pass times
TOL_M = 1e-6
FRACTION_SCALE = 10 ** 3                # B15-9: a spacing fraction for a higher range is rounded down to 3 decimals
ENTRY_GRID_M = 2.0                      # grid on which `entry_point` looks for the entrant's waiting point
ENTRY_MARGIN_M = 1.0                    # extra clearance of that point beyond R_SAFE + buffer (grid resolution)
ENTRY_LEAD_DT_S = 0.25                  # grid on which `entry_lead` tries how early the entrant may leave it
SLIDE_MARGIN = 1.1                      # a sliding drone plans to use at most v_max / this
SLIDE_PEAK = 1.5                        # peak / mean rate of the smoothstep a slide follows (3 f^2 - 2 f^3)
SLIDE_ACCEL_PEAK = 6.0                  # peak acceleration of that smoothstep, in units of distance / duration^2


@dataclass(frozen=True)
class ChainInputs:
    extent: tuple[float, float, float, float]      # xmin, xmax, ymin, ymax (manifest)
    gcs_xy: tuple[float, float]                    # manifest
    pads_xy: tuple[tuple[float, float], ...]       # spawn pads of the fleet (manifest)
    r_comm_m: float                                # live (S22)
    r_safe_m: float                                # live (S22)
    t_max_s: float                                 # live (S20, S22)
    fleet: int
    spacing_fraction: float                        # policy.relay_spacing_fraction
    buffer_m: float                                # policy.separation_buffer_m
    lane_overlap: float                            # policy.lane_overlap
    footprint_across_m: float                      # camera footprint at the search height, across track
    footprint_along_m: float                       # ... along track
    search_agl_m: float                            # policy.search_agl_m
    search_speed_mps: float                        # policy.search_speed_mps
    v_max_mps: float                               # vehicle.v_max_mps
    climb_max_mps: float                           # vehicle.climb_max_mps
    swap_s: float                                  # vehicle.battery_swap_s
    landing_budget_s: float                        # apron.landing_budget_s (07 D62)
    takeoff_cycle_s: float                         # apron.takeoff_cycle_s (07 D62)
    landing_reserve_s: float                       # policy.landing_reserve_s
    a_max_mps2: float = math.inf                   # vehicle.a_max_mps2: legs flown on the clock speed up and slow down at it
    arm_to_air_s: float = 0.0                      # vehicle.takeoff.arm_to_air_s: launch command -> velocity control (07 D106)
    takeoff_handoff_m: float = 0.0                 # vehicle.takeoff.handoff_m: the autopilot's own climb ends here
    descent_mps: float = math.inf                  # vehicle.descent_max_mps: a lander leaves the return layer at it (07 D128)
    # policy.relay_spacing_fallback: the wider spacings (fractions of R_COMM, narrowest first) `fit_spacing` may take
    # when no line flies at `spacing_fraction` (07 D199, D200), carried so a live change (`design_fit`) uses the same
    # rule as the start (B11 merge, 07 D210). (): no fallback
    spacing_fallback: tuple[float, ...] = ()
    # policy.relay_spacing_fraction_step: the step of the finer spacings `design_start` tries, narrowest first, up to
    # the widest fallback, for a line built for a higher R_COMM than the live one (07 D209, D210). None: not tried
    spacing_step: float | None = None
    # The sweep band (branch forest-1km, 07 D222): the stretch of the sweep axis (w) the line sweeps, a strip of the area
    # centred on the GCS, chosen by `fit_band` only when no line flies over the whole area (the organisers' 1 km forest,
    # uavsim d7e9ca8: the arm would fold x6-10 as the line swept 1 km). None: the whole area, as before. The geofence
    # (`fence`) and the area outside the band (`residual.uncovered`) stay the whole mission extent
    sweep_band: tuple[float, float] | None = None
    # The pivot line (brief B14, `pivot.py`): the shape `fit_pivot` chose, as (gate index into GATE_FRACTIONS, pivot
    # index into pivot.PIVOT_STEMS, spacing index into pivot.SPACINGS, sweep half-angle as a fraction of the widest).
    # `design` then builds the longest such ray that passes every check and sizes. None: today's straight line
    pivot: tuple | None = None

    @property
    def min_sep_m(self) -> float:
        return self.r_safe_m + self.buffer_m

    @property
    def hop_m(self) -> float:
        return self.spacing_fraction * self.r_comm_m

    @property
    def return_agl_m(self) -> float:
        """The return layer: one separation above the search layer (07 D61)."""
        return self.search_agl_m + self.min_sep_m

    @property
    def fence(self) -> tuple[float, float, float, float]:
        """The box every slot must stay inside: the search area and the apron with one separation
        around the pads. It lies inside `Airspace.fence_box` (07 D18), which adds the hold rings."""
        x0, x1, y0, y1 = self.extent
        pts = list(self.pads_xy) + [self.gcs_xy]
        m = self.min_sep_m
        return (min(x0, min(p[0] for p in pts) - m), max(x1, max(p[0] for p in pts) + m),
                min(y0, min(p[1] for p in pts) - m), max(y1, max(p[1] for p in pts) + m))


@dataclass(frozen=True)
class Chain:
    feasible: bool
    reason: str                    # why not, or what limits the line: "", "fleet", "apron", "step", "battery", ...
    axis: int = 0                  # 0: the line lies along x; 1: along y
    sign: float = 1.0              # +1 if u grows with the axis coordinate
    u_near: float = 0.0            # axis coordinate of the area edge nearest the GCS
    w_lo: float = 0.0              # sweep limits (centre of the footprint)
    w_hi: float = 0.0
    w_start: float = 0.0
    gate_xy: tuple[float, float] = (0.0, 0.0)
    n_link: int = 0                # gate + arm relays
    n_search: int = 0
    n_search_full: int = 0         # search slots a full-width line needs
    search_u: tuple[float, ...] = field(default_factory=tuple)   # distance of each search slot from the near edge
    arm_hops: int = 0              # hops between the gate and the first search slot
    arm_hop_m: float = 0.0         # distance between neighbours along the arm (their straight-line distance is no more)
    arm_len_m: float = 0.0         # length of the arm curve (0 with fewer than two hops: a straight segment)
    arm_mid_m: float = 0.0         # length of its middle leg
    arm_radius_m: float = 0.0      # radius of its two bends
    arm_side: float = 1.0          # which side of the gate-to-line segment the first bend turns to
    period_s: float = 0.0          # rotation period: one launch and one landing per period
    landing_start_s: float = 0.0   # a returning drone starts its descent this long after the step at which it left
    sortie_s: float = 0.0          # planned airborne time of every drone, take-off command to on the ground
    apron_mode: str = ""           # "sequential": landing then take-off; "overlap": at the same time on far-apart pads
    launch_order: tuple[int, ...] = field(default_factory=tuple)   # overlap only: pad index (into pads_xy) per step, cyclic
    overlap_lag: int = 0           # overlap only: the launch at step j overlaps the landing of the drone that launched at j - lag
    overlap_pads: int = 0          # pads that could take part in an overlapping rotation at all
    fleet_needed: int = 0
    covered_fraction: float = 0.0  # share of the area width under the search footprints
    pass_s: float = 0.0
    mean_wait_s: float = 0.0
    time_home_s: float = 0.0       # longest flight from the last slot to above a pad, climb included
    takeoff_s: float = 0.0         # launch command -> at the waiting point (`takeoff_time`): launches are this long before a step
    apron_hold_s: float = 0.0      # how long from the launch command a take-off keeps the apron (`takeoff_apron_s`)
    min_pair_m: float = 0.0        # closest two slots over a whole sweep
    min_pair_step_m: float = 0.0   # closest two drones during a step, over a whole sweep
    max_hop_m: float = 0.0         # longest hop in the chain over a whole sweep, at rest and during a step
    min_pad_m: float = 0.0         # closest a slot or a stepping drone comes to a pad (horizontal)
    max_slot_speed_mps: float = 0.0   # fastest any slot moves as the line sweeps
    # The split chain (07 D133, 08 I25): slot q sits (q - 1) x split_hop_m along one curve gate -> arm -> line; the arm
    # is as long as the reach from the gate to the line's start (`u_join`), at least `arm_min_m` (the Z-fold where the
    # reach is shorter), and the slots beyond it are the line. Relays the arm does not need at a sweep position search.
    # `n_link` / `n_search` are then the split at the sweep's ends (the most relays), `search_u` the line there.
    split: bool = False
    split_hop_m: float = 0.0
    arm_min_m: float = 0.0
    u_join: float = 0.0
    arm_slack: float = 0.0         # split: the arm is at least this fraction longer than its reach (it never runs
    #                                straight, so its first relay keeps to one side of the gate, as today's Z does)
    sweep_mps: float = 0.0         # the line's sweep speed; 0: policy.search_speed_mps (a split chain may need it slower)
    # The pivot line (brief B14, `pivot.py`): gate -> fixed stem -> a ray turning about `pivot_xy`, its tip on a circle of
    # `pivot_ray_m` cut by `pivot_box` (rounded with exponent `pivot_p`), +- `pivot_theta` about `pivot_dir`; w is the
    # tip's path length from the centre direction. `pivot_c`: each slot's distance from the gate along the chain.
    # `n_link` counts the gate and the stem (pivot included), `n_search` the ray
    pivot: bool = False
    pivot_xy: tuple[float, float] = (0.0, 0.0)
    pivot_dir: float = 0.0
    pivot_ray_m: float = 0.0
    pivot_box: tuple[float, ...] = ()
    pivot_theta: float = 0.0
    pivot_p: float = 0.0
    pivot_stem_m: float = 0.0
    pivot_fix_m: float = 0.0       # the first this many metres of the ray never shorten (they stay clear of the apron)
    pivot_c: tuple[float, ...] = field(default_factory=tuple)

    @property
    def n_slots(self) -> int:
        return self.n_link + self.n_search

    def as_dict(self) -> dict:
        d = asdict(self)
        d["n_slots"] = self.n_slots
        return d


# ------------------------------------------------------------------ frame helpers
def _frame(inp: ChainInputs) -> tuple[int, float, float, float, float, float, float]:
    """axis, sign, u_near, width, gap (GCS to the near edge along u), w_min, w_max."""
    x0, x1, y0, y1 = inp.extent
    gx, gy = inp.gcs_xy
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    axis = 0 if abs(cx - gx) >= abs(cy - gy) else 1
    lo, hi, g = (x0, x1, gx) if axis == 0 else (y0, y1, gy)
    sign = 1.0 if (lo + hi) / 2.0 >= g else -1.0
    u_near = lo if sign > 0 else hi
    gap = max(sign * (u_near - g), 0.0)
    w_min, w_max = (y0, y1) if axis == 0 else (x0, x1)
    return axis, sign, u_near, hi - lo, gap, w_min, w_max


def _sweep_limits(inp: ChainInputs, w_min: float, w_max: float) -> tuple[float, float]:
    """The sweep axis's limits the line works in: the area's, cut to `inp.sweep_band` when there is one."""
    if inp.sweep_band is None:
        return w_min, w_max
    return max(w_min, inp.sweep_band[0]), min(w_max, inp.sweep_band[1])


def _band_share(inp: ChainInputs) -> float:
    """Share of the area's sweep span inside the sweep band (1 with no band)."""
    _a, _s, _u, _width, _gap, w_min, w_max = _frame(inp)
    lo, hi = _sweep_limits(inp, w_min, w_max)
    return 1.0 if w_max <= w_min else max(hi - lo, 0.0) / (w_max - w_min)


def _xy(ch: Chain, u: float, w: float) -> tuple[float, float]:
    """World (x, y) of the point `u` metres beyond the near edge at sweep coordinate `w`."""
    a = ch.u_near + ch.sign * u
    return (a, w) if ch.axis == 0 else (w, a)


def sweep_speed(ch: Chain, inp: ChainInputs) -> float:
    """The line's sweep speed: the chain's own (a split chain may sweep slower so that a slide has speed left, 07
    D133), else `policy.search_speed_mps`."""
    return ch.sweep_mps if ch.sweep_mps > 0.0 else inp.search_speed_mps


def sweep_accel(ch: Chain, inp: ChainInputs) -> float:
    """The sweep's acceleration at its turns and its start (B02 step 6(b), 07 D120): the fastest at which no
    slot needs more than the vehicle's `a_max / SLIDE_MARGIN`. A slot moves `max_slot_speed_mps /
    search_speed_mps` times as fast as the line, so the line may change speed at `a_max x search speed /
    (SLIDE_MARGIN x max_slot_speed)`. Infinite (the old instant turn) for a chain without a slot speed."""
    v = sweep_speed(ch, inp)
    if ch.max_slot_speed_mps <= 0.0 or v <= 0.0:
        return math.inf
    return inp.a_max_mps2 * v / (SLIDE_MARGIN * ch.max_slot_speed_mps)


def sweep_pass_s(ch: Chain, inp: ChainInputs) -> float:
    """One pass of the line from edge to edge, with its turns (`sweep_w`)."""
    span, v = ch.w_hi - ch.w_lo, sweep_speed(ch, inp)
    if v <= 0.0:
        return math.inf
    a = sweep_accel(ch, inp)
    if not math.isfinite(a):
        return span / v
    if v * v / a > span:                               # it never reaches the search speed
        return 2.0 * math.sqrt(span / a)
    return span / v + v / a


def sweep_w(ch: Chain, inp: ChainInputs, t: float, offset_m: float = 0.0) -> tuple[float, float]:
    """Sweep coordinate of the line and its rate, `t` seconds after the sweep starts from rest at `w_start`.

    Between the limits at the search speed; at each limit the line slows to rest and comes back at
    `sweep_accel` (B02 step 6(b), 07 D120: the instant reversal of the triangle wave flipped every slot's
    velocity at once and left the drones up to 28.9-33.0 m off their slots for about 12 s, twin), and it
    starts from rest the same way. The limits, so the coverage, are as before; a pass takes `sweep_pass_s`.
    A pure function of time. `offset_m` shifts the phase by that distance at the search speed (a turn toward
    an emergency region is a new offset, chosen by the caller and shared in beacons)."""
    span = ch.w_hi - ch.w_lo
    if span <= 0.0:
        return ch.w_lo, 0.0
    v = sweep_speed(ch, inp)
    a = sweep_accel(ch, inp)
    if not math.isfinite(a) or v <= 0.0:              # the triangle wave (hand-built chains)
        s = (ch.w_start - ch.w_lo + v * t + offset_m) % (2.0 * span)
        return (ch.w_lo + s, v) if s <= span else (ch.w_lo + 2.0 * span - s, -v)
    x, r = _sweep_from(ch, inp, ch.w_start - ch.w_lo, t, offset_m)
    return ch.w_lo + x, r


def sweep_room_m(ch: Chain, inp: ChainInputs) -> float:
    """The distance the line needs to reach the search speed from rest (and to stop from it): `sweep_w` starts a
    pass from rest only this far from the far limit, else it joins the pass."""
    v, a = sweep_speed(ch, inp), sweep_accel(ch, inp)
    if not math.isfinite(a) or v <= 0.0:
        return 0.0
    v = min(v, math.sqrt(a * max(ch.w_hi - ch.w_lo, 0.0)))
    return v * v / (2.0 * a)


def _sweep_from(ch: Chain, inp: ChainInputs, x0: float, t: float, offset_m: float = 0.0) -> tuple[float, float]:
    """`sweep_w` from rest at `x0` beyond `w_lo`, heading toward `w_hi`, in coordinates relative to `w_lo` (brief B04
    step 5: a turn toward an emergency region restarts the line from rest in either direction)."""
    span = ch.w_hi - ch.w_lo
    v = sweep_speed(ch, inp)
    a = sweep_accel(ch, inp)
    if v * v / a > span:                              # too short a span to reach the search speed
        v = math.sqrt(a * span)
    tr, dr = v / a, v * v / (2.0 * a)                 # time and distance to reach the search speed from rest
    th = 2.0 * tr + (span - 2.0 * dr) / v             # one pass, rest to rest

    def leg(tau: float) -> tuple[float, float]:       # rest at 0 -> rest at span
        if tau < tr:
            return a * tau * tau / 2.0, a * tau
        if tau > th - tr:
            u = th - tau
            return span - a * u * u / 2.0, a * u
        return dr + v * (tau - tr), v

    x0 = min(max(x0, 0.0), span)
    if x0 + 2.0 * dr <= span:                         # start from rest, then join the pass at the search speed
        if t < tr:
            return x0 + a * t * t / 2.0, a * t
        tau = tr + x0 / v + (t - tr)
    else:                                             # too near the far limit to start from rest: join the pass
        lo, hi = 0.0, th
        for _ in range(60):
            mid = (lo + hi) / 2.0
            lo, hi = (mid, hi) if leg(mid)[0] < x0 else (lo, mid)
        tau = lo + t
    tau = (tau + offset_m / v) % (2.0 * th)
    if tau <= th:
        return leg(tau)
    x, r = leg(tau - th)
    return span - x, -r


# ------------------------------------------------------------------ the arm
def _arm_end(lam: float, b: float, rho: float, alpha: float) -> tuple[float, float]:
    """End of the arm curve in its own frame (start at the origin heading along +x), for bend angle
    `alpha`: legs of (lam - b) / 2 - rho * alpha, two bends of radius rho, a middle leg b."""
    return (lam - b - 2.0 * rho * alpha + 2.0 * rho * math.sin(alpha) + b * math.cos(alpha),
            2.0 * rho * (1.0 - math.cos(alpha)) + b * math.sin(alpha))


def _arm_alpha(lam: float, b: float, rho: float, d: float) -> float:
    """Bend angle at which the arm's ends are `d` apart (the reach falls as the bends close)."""
    lo, hi = 0.0, math.pi
    for _ in range(48):
        mid = (lo + hi) / 2.0
        if math.hypot(*_arm_end(lam, b, rho, mid)) > d:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def _arm_local(lam: float, b: float, rho: float, alpha: float, s: float) -> tuple[float, float]:
    """Point at distance `s` along the arm curve, in its own frame."""
    a = (lam - b) / 2.0 - rho * alpha
    arc = rho * alpha
    if s <= a:
        return s, 0.0
    s -= a
    sa, ca = math.sin(alpha), math.cos(alpha)
    if s <= arc:
        th = s / rho
        return a + rho * math.sin(th), rho * (1.0 - math.cos(th))
    s -= arc
    p1x, p1y = a + rho * sa, rho * (1.0 - ca)
    if s <= b:
        return p1x + s * ca, p1y + s * sa
    s -= b
    p2x, p2y = p1x + b * ca, p1y + b * sa
    if s <= arc:
        th = s / rho
        return p2x + rho * sa - rho * math.sin(alpha - th), p2y - rho * ca + rho * math.cos(alpha - th)
    s -= arc
    return p2x + rho * sa + s, p2y + rho * (1.0 - ca)


def _join_u(ch: Chain) -> float:
    """Where the arm meets the line (u): the first search slot, or a split chain's `u_join`."""
    return ch.u_join if ch.split else ch.search_u[0]


def _arm_world(ch: Chain, w: float):
    """A function arc length -> world (x, y) for the arm with the line at sweep coordinate `w`, and the arm's
    length there (a split chain's arm is as long as its reach, at least `arm_min_m`)."""
    gx, gy = ch.gate_xy
    fx, fy = _xy(ch, _join_u(ch), w)
    dx, dy = fx - gx, fy - gy
    if not ch.split and ch.arm_hops < 2:                    # one hop: the straight segment gate -> line
        length = math.hypot(dx, dy)
        return (lambda s: (gx + dx * s / length, gy + dy * s / length) if length > 0.0 else (gx, gy)), length
    lam = max(ch.arm_min_m, math.hypot(dx, dy) * (1.0 + ch.arm_slack)) if ch.split else ch.arm_len_m
    b, rho = ch.arm_mid_m, ch.arm_radius_m
    alpha = _arm_alpha(lam, b, rho, math.hypot(dx, dy))
    ex, ey = _arm_end(lam, b, rho, alpha)
    psi = math.atan2(dy, dx) - math.atan2(ch.arm_side * ey, ex)
    c, s_ = math.cos(psi), math.sin(psi)

    def point(s: float) -> tuple[float, float]:
        lx, ly = _arm_local(lam, b, rho, alpha, s)
        ly *= ch.arm_side
        return gx + c * lx - s_ * ly, gy + s_ * lx + c * ly
    return point, lam


def _points(ch: Chain, w: float, qs) -> list[tuple[float, float]]:
    """(x, y) at each slot coordinate in `qs` (1 = slot 1; a whole number is a slot, a fraction is
    that far along the chain toward the next slot), for the line at sweep coordinate `w`."""
    arm = None
    out = []
    if ch.pivot:
        from . import pivot as pv
        pts = pv.points(ch, np.array([float(w)]), pv.chain_dist(ch, np.asarray(list(qs), float)))[0]
        return [(float(x), float(y)) for x, y in pts]
    if ch.split:
        point, lam = _arm_world(ch, w)
        for q in qs:
            s = (q - 1.0) * ch.split_hop_m
            out.append(point(s) if s < lam - TOL_M else _xy(ch, ch.u_join + s - lam, w))   # as `is_link`
        return out
    for q in qs:
        if ch.n_link >= 1 and q < ch.n_link + 1:
            if arm is None:
                arm = _arm_world(ch, w)
            point, length = arm
            out.append(point((q - 1.0) / ch.arm_hops * length))
        else:
            k = q - ch.n_link - 1.0                         # position along the search line, in slots
            i = min(max(int(math.floor(k)), 0), len(ch.search_u) - 1)
            j = min(i + 1, len(ch.search_u) - 1)
            u = ch.search_u[i] + (k - i) * (ch.search_u[j] - ch.search_u[i])
            out.append(_xy(ch, u, w))
    return out


def slot_point(ch: Chain, w: float, q: float) -> tuple[float, float]:
    """(x, y) at slot coordinate `q` (1 .. n_slots) for the line at sweep coordinate `w`. A drone
    stepping from slot i to slot i + 1 is at `q = i + f` when it is the fraction f of the way."""
    return _points(ch, w, [q])[0]


def is_link(ch: Chain, w: float, q: float) -> bool:
    """Whether slot coordinate `q` is a relay on the arm (not a search slot) with the line at `w`."""
    if ch.split:
        return (q - 1.0) * ch.split_hop_m < _arm_world(ch, w)[1] - TOL_M
    return q < ch.n_link + 1 - 1e-9


def slots_at(ch: Chain, w: float) -> list[tuple[float, float]]:
    """(x, y) of every slot, slot 1 first, for the line at sweep coordinate `w`."""
    if not ch.feasible:
        return []
    return _points(ch, w, range(1, ch.n_slots + 1))


def step_points(ch: Chain, w: float, f: float) -> list[tuple[float, float]]:
    """(x, y) of the drones from slots 1 .. n_slots - 1 when each is the fraction `f` of the way to
    the next slot (phase 2 of a step; the drone from the last slot is on the return layer by then)."""
    if not ch.feasible:
        return []
    return _points(ch, w, [i + f for i in range(1, ch.n_slots)])


def slot_state(ch: Chain, inp: ChainInputs, slot: float, t: float, offset_m: float = 0.0,
               dt: float = 0.5) -> tuple[tuple[float, float], tuple[float, float]]:
    """Position and velocity (x, y) at slot coordinate `slot` (1-based; a fraction is a drone part
    of the way through a step) at mission time `t`. All chain slots are on the search layer
    (`inp.search_agl_m`); velocity is a central difference of the position."""
    def pos(tt: float) -> tuple[float, float]:
        return slot_point(ch, sweep_w(ch, inp, tt, offset_m)[0], slot)
    p, p0, p1 = pos(t), pos(t - dt), pos(t + dt)
    return p, ((p1[0] - p0[0]) / (2.0 * dt), (p1[1] - p0[1]) / (2.0 * dt))


# ------------------------------------------------------------------ geometry checks
def _sweep_samples(ch: Chain) -> list[float]:
    return [ch.w_lo + (ch.w_hi - ch.w_lo) * i / (SWEEP_SAMPLES - 1) for i in range(SWEEP_SAMPLES)]


def _line_grid(ch: Chain, ws: np.ndarray, u: np.ndarray) -> np.ndarray:
    """(len(ws), ..., 2): world points `u` metres beyond the near edge, for each sweep coordinate."""
    along = np.broadcast_to(ch.u_near + ch.sign * u, (len(ws),) + u.shape)
    across = np.broadcast_to(ws.reshape((-1,) + (1,) * u.ndim), along.shape)
    return np.stack((along, across) if ch.axis == 0 else (across, along), axis=-1)


def _arm_lengths(ch: Chain, ws: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(gate -> line start for each sweep coordinate (W, 2); the arm's length there (W,))."""
    d = _line_grid(ch, ws, np.array(_join_u(ch))) - np.array(ch.gate_xy)
    dist = np.linalg.norm(d, axis=-1)
    lam = np.maximum(ch.arm_min_m, dist * (1.0 + ch.arm_slack)) if ch.split else np.full_like(dist, ch.arm_len_m)
    return d, lam


def _arm_grid(ch: Chain, ws: np.ndarray, t: np.ndarray | None, arc: np.ndarray | None = None) -> np.ndarray:
    """(len(ws), T, 2): the arm point at each fraction `t` (T,) of its length, or at each arc length `arc` (W, T),
    for each sweep coordinate. The same curve as `_arm_world`, for arrays (tests hold the two together)."""
    gate = np.array(ch.gate_xy)
    d, lam_w = _arm_lengths(ch, ws)
    dist = np.linalg.norm(d, axis=-1)
    if not ch.split and ch.arm_hops < 2:
        return gate + d[:, None, :] * t[None, :, None]
    b, rho = ch.arm_mid_m, ch.arm_radius_m
    lam = lam_w[:, None]                                                  # (W, 1)

    def end(al, lm):
        return (lm - b - 2.0 * rho * al + 2.0 * rho * np.sin(al) + b * np.cos(al),
                2.0 * rho * (1.0 - np.cos(al)) + b * np.sin(al))
    lo, hi = np.zeros_like(dist), np.full_like(dist, math.pi)
    for _ in range(48):
        mid = (lo + hi) / 2.0
        far = np.hypot(*end(mid, lam_w)) > dist
        lo, hi = np.where(far, mid, lo), np.where(far, hi, mid)
    al = ((lo + hi) / 2.0)[:, None]                                       # (W, 1)
    ex, ey = end(al[:, 0], lam_w)
    psi = (np.arctan2(d[:, 1], d[:, 0]) - np.arctan2(ch.arm_side * ey, ex))[:, None]
    sa, ca = np.sin(al), np.cos(al)
    a, arc_b = (lam - b) / 2.0 - rho * al, rho * al
    s = arc if arc is not None else t[None, :] * lam
    s1 = s - a
    s2 = s1 - arc_b
    s3 = s2 - b
    s4 = s3 - arc_b
    with np.errstate(divide="ignore", invalid="ignore"):
        th1 = np.clip(np.where(rho > 0.0, s1 / rho, 0.0), 0.0, al)
        th2 = np.clip(np.where(rho > 0.0, s3 / rho, 0.0), 0.0, al)
    p1x, p1y = a + rho * sa, rho * (1.0 - ca)
    p2x, p2y = p1x + b * ca, p1y + b * sa
    lx = np.where(s <= a, s, np.where(s1 <= arc_b, a + rho * np.sin(th1), np.where(
        s2 <= b, p1x + s2 * ca, np.where(s3 <= arc_b, p2x + rho * sa - rho * np.sin(al - th2), p2x + rho * sa + s4))))
    ly = ch.arm_side * np.where(s <= a, 0.0, np.where(s1 <= arc_b, rho * (1.0 - np.cos(th1)), np.where(
        s2 <= b, p1y + s2 * sa, np.where(s3 <= arc_b, p2y - rho * ca + rho * np.cos(al - th2), p2y + rho * (1.0 - ca)))))
    c, s_ = np.cos(psi), np.sin(psi)
    return np.stack((gate[0] + c * lx - s_ * ly, gate[1] + s_ * lx + c * ly), axis=-1)


def _grid(ch: Chain, ws: np.ndarray, fracs: np.ndarray) -> np.ndarray:
    """(len(ws), len(fracs), n_slots, 2): where the drone from each slot is at each fraction of a
    step, for each sweep coordinate. The drone from the last slot does not move along the chain."""
    if ch.pivot:
        from . import pivot as pv
        return pv.grid(ch, ws, fracs)
    if ch.split:
        return _split_grid(ch, ws, fracs)
    w_n, f_n, n_s = len(ws), len(fracs), len(ch.search_u)
    u = np.array(ch.search_u)
    du = np.append(np.diff(u), 0.0)
    line = _line_grid(ch, ws, u[None, :] + fracs[:, None] * du[None, :])   # (W, F, n_s, 2)
    if ch.n_link < 1:
        return line
    t = ((np.arange(ch.n_link)[None, :] + fracs[:, None]) / ch.arm_hops).reshape(-1)
    arm = _arm_grid(ch, ws, t).reshape(w_n, f_n, ch.n_link, 2)
    return np.concatenate((arm, line), axis=2)


def _split_grid(ch: Chain, ws: np.ndarray, fracs: np.ndarray) -> np.ndarray:
    """`_grid` for a split chain: the drone from slot i at arc (i - 1 + f) x split_hop_m, on the arm where that is
    no longer than the arm, else on the line that far beyond its start."""
    n, w_n, f_n = ch.n_slots, len(ws), len(fracs)
    moving = (np.arange(n) < n - 1).astype(float)                         # the last drone does not move along
    arc = (np.arange(n)[None, :] + fracs[:, None] * moving[None, :]) * ch.split_hop_m       # (F, n)
    arc_w = np.broadcast_to(arc[None], (w_n, f_n, n))
    _d, lam = _arm_lengths(ch, ws)
    arm = _arm_grid(ch, ws, None, arc_w.reshape(w_n, -1)).reshape(w_n, f_n, n, 2)
    u = ch.u_join + arc_w - lam[:, None, None]
    along = ch.u_near + ch.sign * u
    across = np.broadcast_to(ws[:, None, None], along.shape)
    line = np.stack((along, across) if ch.axis == 0 else (across, along), axis=-1)
    return np.where((arc_w < lam[:, None, None] - TOL_M)[..., None], arm, line)


def _min_pair(pts: np.ndarray) -> float:
    """Smallest distance between two different points in each row of a (rows, n, 2) array."""
    if pts.size == 0 or pts.shape[1] < 2:
        return math.inf
    d = np.linalg.norm(pts[:, :, None, :] - pts[:, None, :, :], axis=-1)
    d[:, np.arange(pts.shape[1]), np.arange(pts.shape[1])] = np.inf
    return float(d.min())


def _check(ch: Chain, inp: ChainInputs) -> Chain | str:
    """`ch` with its measured clearances, or the rule it breaks somewhere in a sweep."""
    hop, sep = inp.hop_m, inp.min_sep_m
    ws = np.array(_sweep_samples(ch))
    n = ch.n_slots
    grid = _grid(ch, ws, np.arange(STEP_SAMPLES) / STEP_SAMPLES)          # f = 0 is the chain at rest
    rest = grid[:, 0]                                                     # (W, n, 2)
    move = grid[:, 1:, :n - 1].reshape(-1, n - 1, 2)                      # the last drone is on the return layer
    if ch.split:                                                          # the arm must reach the line everywhere
        _d, lam = _arm_lengths(ch, ws)
        reach = _arm_grid(ch, ws, None, lam[:, None])[:, 0] - _line_grid(ch, ws, np.array(ch.u_join))
        if float(np.abs(reach).max()) > 1e-3:
            return "the arm cannot fold short enough"
    elif ch.arm_hops >= 2:
        reach = _arm_grid(ch, ws, np.array([1.0]))[:, 0] - _line_grid(ch, ws, np.array(ch.search_u[0]))
        if float(np.abs(reach).max()) > 1e-3:
            return "the arm cannot fold short enough"
    min_pair, min_step = _min_pair(rest), _min_pair(move)
    if min(min_pair, min_step) < sep - TOL_M:
        return f"two drones come within {min(min_pair, min_step):.1f} m, below R_SAFE + buffer"
    max_hop = float(np.linalg.norm(rest[:, 0, :] - np.array(inp.gcs_xy), axis=-1).max())
    for arr in (rest, move):
        if arr.size and arr.shape[1] > 1:
            max_hop = max(max_hop, float(np.linalg.norm(arr[:, 1:, :] - arr[:, :-1, :], axis=-1).max()))
    if max_hop > hop + TOL_M:
        return f"a hop reaches {max_hop:.1f} m, above the radio spacing"
    every = np.concatenate([rest.reshape(-1, 2), move.reshape(-1, 2)])
    min_pad = math.inf
    if inp.pads_xy:
        pads = np.array(inp.pads_xy)
        min_pad = float(np.linalg.norm(every[:, None, :] - pads[None, :, :], axis=-1).min())
        if min_pad < sep - TOL_M:
            return f"a slot comes within {min_pad:.1f} m of a pad, below R_SAFE + buffer"
    x0, x1, y0, y1 = inp.fence
    if (every[:, 0].min() < x0 - TOL_M or every[:, 0].max() > x1 + TOL_M
            or every[:, 1].min() < y0 - TOL_M or every[:, 1].max() > y1 + TOL_M):
        return "a slot leaves the geofence"
    speed = 0.0
    if len(ws) > 1 and ws[1] > ws[0]:
        speed = float(np.linalg.norm(rest[1:] - rest[:-1], axis=-1).max()) / float(ws[1] - ws[0]) * sweep_speed(ch, inp)
    if speed > inp.v_max_mps + TOL_M:
        return f"a slot would have to move at {speed:.1f} m/s, above the vehicle's top speed"
    return replace(ch, min_pair_m=min_pair if math.isfinite(min_pair) else 0.0,
                   min_pair_step_m=min_step if math.isfinite(min_step) else 0.0, max_hop_m=max_hop,
                   min_pad_m=min_pad if math.isfinite(min_pad) else 0.0, max_slot_speed_mps=speed)


def _geometry(inp: ChainInputs, n_search: int, n_full: int, spacing: float, edge: float) -> Chain | str:
    """The chain for `n_search` search slots, with the simplest gate and arm that pass every check."""
    axis, sign, u_near, _width, _gap, w_min, w_max = _frame(inp)
    w_min, w_max = _sweep_limits(inp, w_min, w_max)
    hop, sep = inp.hop_m, inp.min_sep_m
    half_along = inp.footprint_along_m / 2.0
    w_lo, w_hi = w_min + half_along, w_max - half_along
    if w_hi < w_lo:
        w_lo = w_hi = (w_min + w_max) / 2.0
    gw = inp.gcs_xy[1] if axis == 0 else inp.gcs_xy[0]
    w_start = min(max(gw, w_lo), w_hi)
    search_u = tuple(edge + k * spacing for k in range(n_search))
    base = Chain(feasible=True, reason="", axis=axis, sign=sign, u_near=u_near, w_lo=w_lo, w_hi=w_hi,
                 w_start=w_start, n_search=n_search, n_search_full=n_full, search_u=search_u)
    ws = _sweep_samples(base)
    firsts = [_xy(base, search_u[0], w) for w in ws]
    if max(math.dist(inp.gcs_xy, p) for p in firsts) <= hop:          # the line itself is in range of the mast
        return _check(replace(base, gate_xy=inp.gcs_xy), inp)
    candidates = []                                                   # (hops, order tried, chain)
    reason = "gate relay cannot stand R_SAFE + buffer clear of the pads within the radio spacing"
    for gi, gf in enumerate(GATE_FRACTIONS):
        ga = ((inp.gcs_xy[0] + sign * gf * hop, inp.gcs_xy[1]) if axis == 0
              else (inp.gcs_xy[0], inp.gcs_xy[1] + sign * gf * hop))
        if inp.pads_xy and min(math.dist(ga, p) for p in inp.pads_xy) < sep:
            continue
        d_arm = [math.dist(ga, p) for p in firsts]
        d_min, d_max = min(d_arm), max(d_arm)
        if d_max <= hop:
            if d_min >= sep:
                candidates.append((1, (gi, 0, 0), replace(base, gate_xy=ga, n_link=1, arm_hops=1, arm_hop_m=d_max)))
            else:
                reason = "the first search slot comes closer to the gate relay than R_SAFE + buffer"
            continue
        for si, slack in enumerate(ARM_SLACK):
            for ri, rf in enumerate(ARM_RADIUS):
                lam, rho = d_max * (1.0 + slack), rf * sep
                fold = ARM_FOLD_MARGIN * d_min
                if fold <= 4.0 * rho:                                 # the folded arm is 4 radii wide
                    reason = "the arm cannot fold short enough"
                    continue
                b = max((lam - 2.0 * math.pi * rho - math.sqrt(fold * fold - 16.0 * rho * rho)) / 2.0, 0.0)
                if (lam - b) / 2.0 - math.pi * rho < 0.0:
                    reason = "the arm cannot fold short enough"
                    continue
                for extra in (0, 1):
                    m = max(math.ceil(lam / hop - TOL_M), 2) + extra
                    if lam / m < sep:
                        continue
                    candidates.append((m, (gi, si, ri, extra), replace(
                        base, gate_xy=ga, n_link=m, arm_hops=m, arm_hop_m=lam / m, arm_len_m=lam, arm_mid_m=b,
                        arm_radius_m=rho)))
    for _m, _order, cand in sorted(candidates, key=lambda c: (c[0], c[1])):   # fewest relays first
        best = None
        for side in ((1.0,) if cand.arm_hops < 2 else (1.0, -1.0)):
            got = _check(replace(cand, arm_side=side), inp)
            if isinstance(got, str):
                reason = got
            elif best is None or got.min_pair_step_m > best.min_pair_step_m:
                best = got
        if best is not None:
            return best
    return reason


# ------------------------------------------------------------------ the apron
def _seg_dist(p, a, b) -> float:
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dx, dy = bx - ax, by - ay
    den = dx * dx + dy * dy
    t = 0.0 if den <= 0.0 else min(max(((p[0] - ax) * dx + (p[1] - ay) * dy) / den, 0.0), 1.0)
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def departure_track(ch: Chain, inp: ChainInputs, pad: int, w: float | None = None) -> list[tuple[float, float]]:
    """Horizontal track of a take-off from pad `pad` (index into `pads_xy`), flown at the search
    height after a vertical climb: straight out along the chain's axis until R_SAFE + buffer beyond
    the last pad, then to slot 1. Leaving parallel keeps every departure on its own pad's line
    while it is still over the apron."""
    sep = inp.min_sep_m
    ax = ch.axis
    p = inp.pads_xy[pad]
    entry = ch.gate_xy if ch.n_link >= 1 else _xy(ch, ch.search_u[0], ch.w_start if w is None else w)
    clear = max(ch.sign * q[ax] for q in inp.pads_xy) + sep
    u = max(ch.sign * p[ax], min(clear, ch.sign * entry[ax]))
    mid = (ch.sign * u, p[1]) if ax == 0 else (p[0], ch.sign * u)
    return [(p[0], p[1]), mid, (entry[0], entry[1])]


def leg_time(d: float, v: float, a: float) -> float:
    """Time to fly a straight leg of length d from rest to rest, at most speed v, accelerating and
    braking at a (a trapezoid, or a triangle on a short leg). a = inf: constant speed."""
    if d <= 0.0:
        return 0.0
    if not math.isfinite(a):
        return d / v
    if d >= v * v / a:
        return d / v + v / a
    return 2.0 * math.sqrt(d / a)


def leg_pos(d: float, v: float, a: float, tau: float) -> float:
    """Distance covered on that leg `tau` seconds after it began (clamped to [0, d])."""
    if d <= 0.0 or tau <= 0.0:
        return 0.0
    total = leg_time(d, v, a)
    if tau >= total:
        return d
    if not math.isfinite(a):
        return v * tau
    vp = min(v, math.sqrt(a * d))                 # peak speed
    ta = vp / a
    if tau <= ta:
        return 0.5 * a * tau * tau
    da = 0.5 * a * ta * ta
    if tau <= total - ta:
        return da + vp * (tau - ta)
    r = total - tau
    return d - 0.5 * a * r * r


def leg_time_to(d: float, v: float, a: float, s: float) -> float:
    """Seconds after a leg of `d` metres began (at rest, `leg_pos`) until `s` metres of it are covered."""
    s = min(max(s, 0.0), d)
    if d <= 0.0 or s <= 0.0:
        return 0.0
    if not math.isfinite(a):
        return s / v
    vp = min(v, math.sqrt(a * d))
    ta = vp / a
    da = 0.5 * a * ta * ta
    if s <= da:
        return math.sqrt(2.0 * s / a)
    total = leg_time(d, v, a)
    if s <= d - da:
        return ta + (s - da) / vp
    return total - math.sqrt(max(2.0 * (d - s) / a, 0.0))


def smoothstep(x: float) -> float:
    """0 -> 1 with zero rate at both ends (a slide starts and ends at rest relative to the chain)."""
    x = min(max(x, 0.0), 1.0)
    return x * x * (3.0 - 2.0 * x)


@dataclass(frozen=True)
class StepTiming:
    """How long each part of a step takes, flown on the clock (brief B02 step 2, 07 D92). A step at time
    T: phase 1 [T, T + climb_s] the last-slot drone climbs to the return layer; phase 2 [T + climb_s,
    T + climb_s + slide_s] every other drone slides one slot outward; the entrant, waiting at `entry_xy`
    on the search layer since T, leaves for slot 1 `enter_lead_s` before phase 2 ends (07 D115: as early
    as it can keep clear of every sliding drone, so that it is in the mast's range before the gate drone
    leaves it) and is there `enter_s` after it left.
    Every straight leg starts and ends at rest, at `vehicle.a_max_mps2` (`leg_time`); a slide follows a
    smoothstep in the slot coordinate, so no velocity the airframe is asked for jumps.
    Its take-off (climb at its pad, then pad -> `entry_xy` on the search layer) takes `takeoff_s` and
    ends at T. `step_s` is the shortest step period that keeps one rotation step's movements apart from
    the next one's (the next entrant leaves its pad's column only after this one is at the gate): the
    rotation period is never shorter (07 D110).
    The fill (07 D116). Nobody leaves during the first `n_slots` steps, so a fill step has no phase 1,
    and the sweep is held at `Chain.w_start` until the chain is whole (`Schedule.sweep_t0`), so its slots
    stand still and a slide may use the vehicle's whole speed: `fill_slide_s`, the entrant leaving
    `fill_lead_s` before it ends. `fill_period_s` is the shortest fill step: one slide must end before the
    next begins, the next entrant leaves its pad's column only after this one is at the gate, and a
    take-off holds the apron `takeoff_apron_s`; the chain fills at that rate, then rotates at
    `Chain.period_s`."""
    ok: bool
    reason: str = ""
    climb_s: float = 0.0
    slide_s: float = 0.0
    enter_s: float = 0.0
    takeoff_s: float = 0.0
    fill_period_s: float = 0.0
    entry_xy: tuple[float, float] = (0.0, 0.0)
    max_slide_speed_mps: float = 0.0     # fastest a sliding drone has to move, sweep included
    enter_lead_s: float = 0.0            # the smallest of `enter_lead_w` (the lead at the worst sweep position)
    enter_lead_w: tuple[float, ...] = ()  # the entrant may leave `entry_xy` this long before phase 2 ends, per
    #                                      sweep position of `_sweep_samples` (`entry_lead`, 07 D115)
    step_s: float = 0.0                  # shortest rotation step (the floor of the rotation period, 07 D110)
    fill_slide_s: float = 0.0            # a fill step's slide, the sweep held (07 D116)
    fill_lead_s: float = 0.0             # the entrant leaves `entry_xy` this long before a fill slide ends


def _clear_of(pts: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Distance from every point in `pts` (P, 2) to the segments a -> b, for many a (A, 2) and one b."""
    d = b[None, :] - a                                                     # (A, 2)
    den = np.maximum((d * d).sum(-1), 1e-12)
    rel = pts[None, :, :] - a[:, None, :]                                  # (A, P, 2)
    tt = np.clip((rel * d[:, None, :]).sum(-1) / den[:, None], 0.0, 1.0)
    return np.linalg.norm(rel - tt[..., None] * d[:, None, :], axis=-1)    # (A, P)


def entry_point(ch: Chain, inp: ChainInputs) -> tuple[float, float] | None:
    """`_entry_point`, remembered per geometry: it depends on where the slots are, not on the sweep speed or the
    sizing, and `design` asks for it once per speed it tries (07 D133)."""
    if not ch.feasible:
        return None
    return _entry_point_cached(_geometry_key(ch), replace(inp, t_max_s=0.0, fleet=0, swap_s=0.0, landing_budget_s=0.0,
                                                           takeoff_cycle_s=0.0, landing_reserve_s=0.0))


_SIZING_FIELDS = dict(reason="", sweep_mps=0.0, max_slot_speed_mps=0.0, period_s=0.0, landing_start_s=0.0,
                      sortie_s=0.0, apron_mode="", launch_order=(), overlap_lag=0, overlap_pads=0, fleet_needed=0,
                      covered_fraction=0.0, pass_s=0.0, mean_wait_s=0.0, time_home_s=0.0, takeoff_s=0.0,
                      apron_hold_s=0.0)


def _geometry_key(ch: Chain) -> Chain:
    return replace(ch, **_SIZING_FIELDS)


@functools.lru_cache(maxsize=256)
def _entry_point_cached(ch: Chain, inp: ChainInputs) -> tuple[float, float] | None:
    return _entry_point(ch, inp)


def _entry_point(ch: Chain, inp: ChainInputs) -> tuple[float, float] | None:
    """Where the entrant waits on the search layer while the gate drone slides away (brief B02, "What
    the module does not cover": entry). The point nearest the gate, on a grid of ENTRY_GRID_M, that
    is at least R_SAFE + buffer + ENTRY_MARGIN_M (horizontally) from every pad, from every slot at
    rest and every drone during a step over a whole sweep, and whose straight paths to it from every
    pad and on from it to the gate stay that clear of every slot the entrant can meet on them (all
    slots on the way in, slots 2 .. n on the way to the gate) and, on the way to the gate, of every pad
    (a landing may be under way). None if there is no such point inside the fence.

    07 D181 (B05 review F2): the same answer as `_entry_point_reference`, faster. Each comparison is the same norm
    against the same threshold; only points that cannot decide it are left out (more than `ENTRY_PRUNE_M` beyond the
    clearance in x or y: `_Cells`, `_box`). The search for a set of slot points is remembered by their exact bytes:
    lines of different lengths often put the same points near the gate."""
    if not ch.feasible or ch.n_link < 1:
        return None
    sep = inp.min_sep_m + ENTRY_MARGIN_M
    ws = np.array(_sweep_samples(ch))
    grid = _grid(ch, ws, np.arange(STEP_SAMPLES) / STEP_SAMPLES)
    every_all = np.concatenate([grid[:, 0].reshape(-1, 2), grid[:, 1:, :ch.n_slots - 1].reshape(-1, 2)])
    beyond_all = grid[:, 0, 1:].reshape(-1, 2)                             # slots 2 .. n at rest
    pads = np.array(inp.pads_xy) if inp.pads_xy else np.zeros((0, 2))
    gate = np.array(ch.gate_xy)
    key = []
    for reach in (inp.hop_m, 2.0 * inp.hop_m):                            # look near the gate first
        near = reach + sep + (max(float(np.linalg.norm(pads - gate, axis=-1).max()), 0.0) if len(pads) else 0.0)
        every = every_all[np.linalg.norm(every_all - gate, axis=-1) <= near]   # nothing farther can meet a path here
        beyond = beyond_all[np.linalg.norm(beyond_all - gate, axis=-1) <= near]
        key.append((reach, every.tobytes(), beyond.tobytes()))
    return _entry_search(tuple(key), pads.tobytes(), gate.tobytes(), sep, tuple(inp.fence))


ENTRY_PRUNE_M = 1.0        # points this far beyond the clearance are left out of a comparison (speed only)


@functools.lru_cache(maxsize=64)
def _entry_search(key, pads_b: bytes, gate_b: bytes, sep: float, fence) -> tuple[float, float] | None:
    pads = np.frombuffer(pads_b).reshape(-1, 2)
    gate = np.frombuffer(gate_b)
    x0, x1, y0, y1 = fence
    r = sep + ENTRY_PRUNE_M
    for reach, every_b, beyond_b in key:
        every = np.frombuffer(every_b).reshape(-1, 2)
        beyond = np.frombuffer(beyond_b).reshape(-1, 2)
        xs = np.arange(max(x0, gate[0] - reach), min(x1, gate[0] + reach) + 1e-9, ENTRY_GRID_M)
        ys = np.arange(max(y0, gate[1] - reach), min(y1, gate[1] + reach) + 1e-9, ENTRY_GRID_M)
        cand = np.stack(np.meshgrid(xs, ys), axis=-1).reshape(-1, 2)
        cand = cand[np.argsort(np.linalg.norm(cand - gate, axis=-1))]
        cells = _Cells(every, np.array([x0, y0]), r) if len(every) else None
        for c0 in range(0, len(cand), ENTRY_CHUNK):          # nearest first: the first that passes is the answer
            ch_c = cand[c0:c0 + ENTRY_CHUNK]
            ok = np.ones(len(ch_c), bool)
            if len(pads):
                ok &= np.linalg.norm(ch_c[:, None, :] - pads[None, :, :], axis=-1).min(-1) >= sep
            if cells is not None:
                ok &= cells.clear(ch_c, sep)
            for i in np.flatnonzero(ok):
                p = ch_c[i]
                if len(pads) and _clear_of(pads, p[None, :], gate).min() < sep:
                    continue
                b = _box(beyond, np.minimum(p, gate), np.maximum(p, gate), r)
                if len(b) and _clear_of(b, p[None, :], gate).min() < sep:
                    continue
                if len(pads):
                    e = _box(every, np.minimum(pads.min(0), p), np.maximum(pads.max(0), p), r)
                    if len(e) and _clear_of(e, pads, p).min() < sep:
                        continue
                return float(p[0]), float(p[1])
    return None


def _box(pts: np.ndarray, lo, hi, r: float) -> np.ndarray:
    """The points of `pts` inside the box [lo - r, hi + r]: any point outside it is more than r away, in x or y, from
    everything inside [lo, hi] (a segment from lo to hi lies inside it)."""
    m = (pts[:, 0] >= lo[0] - r) & (pts[:, 0] <= hi[0] + r) & (pts[:, 1] >= lo[1] - r) & (pts[:, 1] <= hi[1] + r)
    return pts[m]


class _Cells:
    """Points by square cells of side r: every point nearer than r to a candidate is in the candidate's own cell or
    one of the 8 around it."""

    def __init__(self, pts: np.ndarray, o: np.ndarray, r: float):
        self.o, self.r = o, r
        k = np.floor((pts - o) / r).astype(np.int64)
        order = np.lexsort((k[:, 1], k[:, 0]))
        self.sorted = pts[order]
        keys, start, count = np.unique(k[order], axis=0, return_index=True, return_counts=True)
        self.span = {(int(a), int(b)): (int(s0), int(s0 + c)) for (a, b), s0, c in zip(keys, start, count)}

    def clear(self, cand: np.ndarray, sep: float) -> np.ndarray:
        """For each candidate: the same `norm(...).min() >= sep` as against every point, over the points that can
        be nearer than r (True where none can)."""
        ok = np.ones(len(cand), bool)
        kc = np.floor((cand - self.o) / self.r).astype(np.int64)
        keys, inv = np.unique(kc, axis=0, return_inverse=True)
        inv = inv.reshape(-1)
        for g, (cx, cy) in enumerate(keys):
            parts = [self.sorted[a:b] for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                     for a, b in [self.span.get((int(cx) + dx, int(cy) + dy), (0, 0))] if b > a]
            if not parts:
                continue
            ii = np.flatnonzero(inv == g)
            p = np.concatenate(parts)
            ok[ii] = np.linalg.norm(cand[ii][:, None, :] - p[None, :, :], axis=-1).min(-1) >= sep
        return ok


def _entry_point_reference(ch: Chain, inp: ChainInputs) -> tuple[float, float] | None:
    """`_entry_point` as it was before 07 D181, kept to check the fast search against (tests/test_formation_memo.py).
    Where the entrant waits on the search layer while the gate drone slides away (brief B02, "What
    the module does not cover": entry). The point nearest the gate, on a grid of ENTRY_GRID_M, that
    is at least R_SAFE + buffer + ENTRY_MARGIN_M (horizontally) from every pad, from every slot at
    rest and every drone during a step over a whole sweep, and whose straight paths to it from every
    pad and on from it to the gate stay that clear of every slot the entrant can meet on them (all
    slots on the way in, slots 2 .. n on the way to the gate) and, on the way to the gate, of every pad
    (a landing may be under way). None if there is no such point inside the fence."""
    if not ch.feasible or ch.n_link < 1:
        return None
    sep = inp.min_sep_m + ENTRY_MARGIN_M
    ws = np.array(_sweep_samples(ch))
    grid = _grid(ch, ws, np.arange(STEP_SAMPLES) / STEP_SAMPLES)
    every_all = np.concatenate([grid[:, 0].reshape(-1, 2), grid[:, 1:, :ch.n_slots - 1].reshape(-1, 2)])
    beyond_all = grid[:, 0, 1:].reshape(-1, 2)                             # slots 2 .. n at rest
    pads = np.array(inp.pads_xy) if inp.pads_xy else np.zeros((0, 2))
    gate = np.array(ch.gate_xy)
    x0, x1, y0, y1 = inp.fence
    for reach in (inp.hop_m, 2.0 * inp.hop_m):                            # look near the gate first
        xs = np.arange(max(x0, gate[0] - reach), min(x1, gate[0] + reach) + 1e-9, ENTRY_GRID_M)
        ys = np.arange(max(y0, gate[1] - reach), min(y1, gate[1] + reach) + 1e-9, ENTRY_GRID_M)
        cand = np.stack(np.meshgrid(xs, ys), axis=-1).reshape(-1, 2)
        cand = cand[np.argsort(np.linalg.norm(cand - gate, axis=-1))]
        near = reach + sep + (max(float(np.linalg.norm(pads - gate, axis=-1).max()), 0.0) if len(pads) else 0.0)
        every = every_all[np.linalg.norm(every_all - gate, axis=-1) <= near]   # nothing farther can meet a path here
        beyond = beyond_all[np.linalg.norm(beyond_all - gate, axis=-1) <= near]
        for c0 in range(0, len(cand), ENTRY_CHUNK):          # nearest first: the first that passes is the answer
            ch_c = cand[c0:c0 + ENTRY_CHUNK]
            ok = np.ones(len(ch_c), bool)
            if len(pads):
                ok &= np.linalg.norm(ch_c[:, None, :] - pads[None, :, :], axis=-1).min(-1) >= sep
            ok &= np.linalg.norm(ch_c[:, None, :] - every[None, :, :], axis=-1).min(-1) >= sep
            for i in np.flatnonzero(ok):
                p = ch_c[i]
                if len(pads) and _clear_of(pads, p[None, :], gate).min() < sep:
                    continue
                if _clear_of(beyond, p[None, :], gate).min() < sep:
                    continue
                if len(pads) and _clear_of(every, pads, p).min() < sep:
                    continue
                return float(p[0]), float(p[1])
    return None


def takeoff_vertical_s(inp: ChainInputs) -> float:
    """The vertical part of a take-off, over the drone's own pad: the autopilot's arming and its own
    climb to `takeoff_handoff_m` (`arm_to_air_s`, measured in `uavsim`: 07 D106; 0 where the scenario
    has no `vehicle.takeoff`), then our climb on to the search layer."""
    z = max(inp.search_agl_m - inp.takeoff_handoff_m, 0.0)
    return inp.arm_to_air_s + leg_time(z, inp.climb_max_mps, inp.a_max_mps2)


def takeoff_apron_s(inp: ChainInputs, w: tuple[float, float] | None = None) -> float:
    """How long a take-off keeps the apron busy, from the launch command: the measured cycle
    (`apron.takeoff_cycle_s`), or, if longer, our own profile's time until the drone is, for good,
    `R_SAFE + buffer` (horizontally) clear of every pad on its way out to the waiting point `w` (07
    D62: "a take-off counts as finished when the drone is R_SAFE + buffer clear of the apron"), for
    the slowest pad. Without `w`: one separation straight out from its own pad."""
    vert, sep = takeoff_vertical_s(inp), inp.min_sep_m
    v, a = inp.v_max_mps, inp.a_max_mps2
    pads = inp.pads_xy or (inp.gcs_xy,)
    if w is None:
        return max(inp.takeoff_cycle_s, vert + leg_time(sep, v, a))
    pa = np.array(pads, float)
    worst = 0.0
    for p in pads:
        d = math.dist(p, w)
        total = leg_time(d, v, a)
        ts = np.append(np.arange(0.0, total, APRON_CLEAR_DT_S), total)
        k = np.array([leg_pos(d, v, a, t) / d if d > 0 else 1.0 for t in ts])
        pts = np.array(p)[None, :] + k[:, None] * (np.array(w) - np.array(p))[None, :]
        near = np.linalg.norm(pts[:, None, :] - pa[None, :, :], axis=-1).min(-1) < sep - TOL_M
        worst = max(worst, float(ts[np.flatnonzero(near)[-1] + 1]) if near.any() else 0.0)
    return max(inp.takeoff_cycle_s, vert + worst)


ENTRY_CHUNK = 256          # candidate waiting points tested at once (speed only: the answer is the same)
APRON_CLEAR_DT_S = 0.1     # sampling of the out leg when finding where a take-off is clear of the apron


def takeoff_time(ch: Chain, inp: ChainInputs, w: tuple[float, float] | None = None) -> float:
    """Launch command -> at rest at the waiting point (`entry_point`), for the farthest pad: the
    vertical part, then the out leg on the search layer, and never shorter than the apron's hold on
    the take-off. The schedule launches this long before the step, so a drone arrives at the waiting
    point on its planned leg, able to stop there, and does not chase a setpoint the autopilot's own
    take-off left behind (B08 review F1: 6.6-8.5 m/s at the waiting point, up to 7.5 m past it)."""
    w = w if w is not None else entry_point(ch, inp)
    if w is None:
        return takeoff_apron_s(inp)
    pads = inp.pads_xy or (inp.gcs_xy,)
    out = max(leg_time(math.dist(p, w), inp.v_max_mps, inp.a_max_mps2) for p in pads)
    return max(takeoff_apron_s(inp, w), takeoff_vertical_s(inp) + out)


def step_timing(ch: Chain, inp: ChainInputs) -> StepTiming:
    """The durations of a step flown on the clock, and the fill period (see `StepTiming`). The slide
    is slow enough that slot motion plus slide never exceeds the vehicle's top speed, with
    SLIDE_MARGIN to spare; nothing here changes `design`'s geometry. Memoised as `design` is (07 D181):
    a pure function of its two arguments, keyed on their `repr`."""
    return _step_timing_memo(repr(ch), repr(inp), ch, inp)


@functools.lru_cache(maxsize=256)
def _step_timing_memo(kc: str, ki: str, ch: Chain, inp: ChainInputs) -> StepTiming:
    return _step_timing(ch, inp)


def _step_timing(ch: Chain, inp: ChainInputs) -> StepTiming:
    if not ch.feasible:
        return StepTiming(False, ch.reason)
    w = entry_point(ch, inp)
    if w is None:
        return StepTiming(False, "no point near the gate where an entrant can wait clear of pads and slots")
    a = inp.a_max_mps2
    climb = leg_time(inp.min_sep_m, inp.climb_max_mps, a)
    ws = np.array(_sweep_samples(ch))
    f = np.arange(STEP_SAMPLES + 1) / STEP_SAMPLES
    g = _grid(ch, ws, f)[:, :, :ch.n_slots - 1]                            # (W, F, n - 1, 2)
    per_slot = float(np.linalg.norm(np.diff(g, axis=1), axis=-1).max()) * STEP_SAMPLES   # metres per slot of q
    spare = inp.v_max_mps / SLIDE_MARGIN - ch.max_slot_speed_mps
    if spare <= 0.0:
        return StepTiming(False, "the slots alone move at the vehicle's top speed: no speed left to slide")
    slide = SLIDE_PEAK * per_slot / spare
    takeoff = takeoff_time(ch, inp, w)
    enter = leg_time(math.dist(w, ch.gate_xy), inp.v_max_mps, a)
    # the next entrant may arm and climb over its pad while this one flies to the gate (every pad is
    # clear of that leg, `entry_point`); it starts out horizontally only once this one is at the gate
    up = takeoff_vertical_s(inp)
    step = climb + slide + enter + takeoff - up
    speed = ch.max_slot_speed_mps + SLIDE_PEAK * per_slot / slide
    if step > ch.period_s + TOL_M:
        return StepTiming(False, f"a step needs {step:.1f} s, longer than the rotation period {ch.period_s:.1f} s",
                          climb, slide, enter, takeoff, step, w, speed, step_s=step)
    lead_w = entry_lead(ch, inp, w, slide)
    # the fill, the sweep held at w_start (07 D116): the slots stand still, so a slide may use v_max / SLIDE_MARGIN
    g0 = _grid(ch, np.array([ch.w_start]), f)[:, :, :ch.n_slots - 1]
    per0 = float(np.linalg.norm(np.diff(g0, axis=1), axis=-1).max()) * STEP_SAMPLES
    # a smoothstep over d metres in T s peaks at 1.5 d / T m/s and 6 d / T^2 m/s^2: both within the
    # vehicle's limits with SLIDE_MARGIN to spare (at the rotation's slide the second never binds)
    f_slide = max(SLIDE_PEAK * per0 * SLIDE_MARGIN / inp.v_max_mps,
                  math.sqrt(SLIDE_ACCEL_PEAK * per0 * SLIDE_MARGIN / inp.a_max_mps2) if math.isfinite(inp.a_max_mps2) else 0.0,
                  2.0 * ENTRY_LEAD_DT_S)
    f_lead = entry_lead(ch, inp, w, f_slide, (ch.w_start,))[0]
    fill = max(f_slide, f_slide - f_lead + enter + takeoff - up, takeoff_apron_s(inp, w))
    return StepTiming(True, "", climb, slide, enter, takeoff, fill, w, speed, min(lead_w), lead_w,
                      step, f_slide, f_lead)


def entry_lead(ch: Chain, inp: ChainInputs, w: tuple[float, float], slide: float,
               sweep: tuple[float, ...] | None = None) -> tuple[float, ...]:
    """How long before phase 2 ends the entrant may leave its waiting point `w` for the gate (07 D115),
    for each sweep position of `_sweep_samples`.

    The gate drone takes the chain's only link to the mast with it when it slides to slot 2; if the
    entrant waits for the slide to end, the chain has no route to the mast from the moment the gate
    drone passes R_COMM from the mast until the entrant is back in range (about 19 s of every step at
    R_COMM 50, `eval_results/b02_worker5_20261117/mast_gap.py`). So the entrant follows the gate drone
    in: for a line held at sweep position w_i, the largest lead, on a grid of ENTRY_LEAD_DT_S, such
    that at every instant of the overlap the entrant (on its straight leg w -> gate, then at the gate)
    is R_SAFE + buffer + ENTRY_MARGIN_M (horizontally) from every drone sliding and from the last-slot
    drone; every smaller lead must pass too. A step uses the smallest lead over the sweep positions
    its phase 2 passes through (`Schedule.enter_start`), so the line's motion during the slide is
    covered. `sweep`: other sweep positions (the fill's held line, 07 D116). A function of the stated
    inputs only: every drone computes the same leads."""
    ws = np.array(_sweep_samples(ch) if sweep is None else sweep)
    sep = inp.min_sep_m + ENTRY_MARGIN_M
    d = math.dist(w, ch.gate_xy)
    v, a = inp.v_max_mps, inp.a_max_mps2
    taus = np.arange(0.0, slide + 1e-9, ENTRY_LEAD_DT_S)                   # time since phase 2 began
    if len(taus) < 2 or d <= 0.0:
        return tuple(0.0 for _ in ws)
    fr = np.array([smoothstep(x / slide) for x in taus])
    g = _grid(ch, ws, fr)                                                  # (W, T, n, 2)
    moving = g[:, :, :ch.n_slots - 1]                                      # the drones sliding
    last = g[:, 0, ch.n_slots - 1]                                         # the last-slot drone (it climbs where it is)
    p0, p1 = np.array(w), np.array(ch.gate_xy)
    frac = np.array([leg_pos(d, v, a, x) / d for x in taus])               # along the leg, by time since it left
    path = p0[None, :] + frac[:, None] * (p1 - p0)[None, :]                # (T, 2)
    lead = np.zeros(len(ws))
    alive = np.ones(len(ws), bool)
    for k in range(1, len(taus)):                                          # a lead of k grid steps
        start = len(taus) - 1 - k                                          # index of the instant it leaves
        e = path[:k + 1]                                                   # where it is at taus[start:]
        dm = np.linalg.norm(moving[:, start:] - e[None, :, None, :], axis=-1).min(axis=(1, 2))
        dl = np.linalg.norm(last[:, None, :] - e[None, :, :], axis=-1).min(axis=1)
        alive &= np.minimum(dm, dl) >= sep
        if not alive.any():
            break
        lead[alive] = taus[k]
    return tuple(float(x) for x in lead)


def overlap_matrix(ch: Chain, inp: ChainInputs) -> list[list[bool]]:
    """m[a][b]: a take-off from pad a may be in progress while a drone lands on pad b, because b is
    R_SAFE + buffer (horizontally) from the whole departure track of a. The lander's approach is on
    the return layer, one separation above anything a take-off reaches, so only its descent counts."""
    sep = inp.min_sep_m
    n = len(inp.pads_xy)
    ws = (None,) if ch.n_link >= 1 else (ch.w_lo, ch.w_start, ch.w_hi)
    tracks = [[departure_track(ch, inp, a, w) for w in ws] for a in range(n)]
    return [[a != b and all(min(_seg_dist(inp.pads_xy[b], t[i], t[i + 1]) for i in range(len(t) - 1)) >= sep
                            for t in tracks[a]) for b in range(n)] for a in range(n)]


def _overlap_core(m: list[list[bool]]) -> list[int]:
    """Pads that could be in an overlapping rotation at all: each must be able to take off during
    some other member's landing and to land during some other member's take-off."""
    keep = set(range(len(m)))
    while True:
        drop = {a for a in keep if not any(m[a][b] for b in keep) or not any(m[b][a] for b in keep)}
        if not drop:
            return sorted(keep)
        keep -= drop


def _launch_order(m: list[list[bool]], pads: list[int], size: int, lag: int) -> tuple[int, ...] | None:
    """A cyclic launch order of `size` pads in which the pad launching at step j may overlap the
    landing of the pad that launched `lag` steps earlier, for every j; None if none is found."""
    if size < 2 or len(pads) < size or lag % size == 0:
        return None
    order: list[int | None] = [None] * size
    seq = []                                    # positions in the order they are filled: j, j - lag, j - 2 lag, ...
    seen = set()
    for start in range(size):
        j = start
        while j not in seen:
            seen.add(j)
            seq.append(j)
            j = (j - lag) % size
    used: set[int] = set()
    budget = [ORDER_SEARCH_NODES]

    def fill(i: int) -> bool:
        if i == size:
            return True
        budget[0] -= 1
        if budget[0] < 0:
            return False
        j = seq[i]
        before, after = order[(j + lag) % size], order[(j - lag) % size]   # launches during j's landing; lands during j's launch
        for p in pads:
            if p in used or (before is not None and not m[before][p]) or (after is not None and not m[p][after]):
                continue
            order[j] = p
            used.add(p)
            if fill(i + 1):
                return True
            used.discard(p)
            order[j] = None
        return False

    return tuple(order) if fill(0) else None      # type: ignore[arg-type]


def _period(n_slots: int, budget_s: float, t_home: float, landing: float, takeoff: float,
            overlap: bool, p_floor: float = 0.0, apron: tuple[float, float] | None = None) -> tuple[float, float] | None:
    """Longest rotation period (and the landing start it implies) that fits `n_slots` periods on
    station into the battery, with the apron working one period at a time: a landing starts on
    arrival if it then ends before the next take-off must begin (or, when they may overlap, before
    the next step), otherwise it waits for the next step time. No period below `p_floor` (the time a
    step takes, `step_timing`).
    `apron` (07 D128): (the earliest a leaver comes within R_SAFE + buffer of any pad, after the step at
    which it left; the time a lander takes to descend R_SAFE + buffer from the return layer). The next
    leaver, one period later, must not reach the apron before this lander is that far below the return
    layer: start - reach + clear <= period. A lander holding over its pad on the return layer met the
    next one arriving over the next pad, 6 m away: 11.43 m at R_COMM 80 (gate item 2's `rotations`)."""
    busy = landing if overlap else landing + takeoff          # a landing must start this long before a step
    p_min = max(max(landing, takeoff) if overlap else landing + takeoff, p_floor)
    top = (budget_s - t_home) / n_slots                       # no waiting at all
    if top <= 0.0:
        return None

    def apron_ok(p: float, start: float) -> bool:
        return apron is None or start - apron[0] + apron[1] <= p + TOL_M

    best: tuple[float, float] | None = None
    j = 0
    while j <= n_slots:                                       # land on arrival, j whole periods after leaving
        lo = (t_home + busy) / (j + 1)
        hi = math.inf if j == 0 else t_home / j
        p = min(hi, top)
        if p >= max(lo, p_min) - TOL_M and apron_ok(p, t_home) and (best is None or p > best[0]):
            best = (p, t_home)
        if hi < p_min:
            break
        j += 1
    for n in range(1, n_slots + 2):                           # wait for step n after leaving
        p = budget_s / (n_slots + n)
        if p < p_min - TOL_M:
            break
        if n * p >= t_home and apron_ok(p, n * p):            # the first n that is late enough and keeps the apron
            if best is None or p > best[0]:
                best = (p, n * p)
            break
    return best


def _apron_reach(inp: "ChainInputs", g: "Chain") -> tuple[float, float]:
    """`_period`'s `apron` (07 D128), from the step at which a drone leaves the last slot: it climbs to the return
    layer there, then flies straight to its own pad; the earliest, over the sweep and every pad, that it comes
    within R_SAFE + buffer (horizontally) of any pad. And the time a lander takes to descend R_SAFE + buffer from
    the return layer at `descent_mps`."""
    sep = inp.min_sep_m
    pads = np.array(inp.pads_xy or (inp.gcs_xy,), float)
    climb = leg_time(sep, inp.climb_max_mps, inp.a_max_mps2)
    reach = math.inf
    for w in _sweep_samples(g):
        a = np.array(_points(g, w, [g.n_slots])[0], float)
        for b in pads:
            d = float(np.linalg.norm(b - a))
            if d <= 0.0:
                return climb, 0.0
            u = (b - a) / d
            rel = pads - a
            proj = rel @ u
            perp2 = np.maximum((rel * rel).sum(-1) - proj * proj, 0.0)
            hit = perp2 <= sep * sep
            if not hit.any():
                continue
            s = float(np.clip(proj[hit] - np.sqrt(sep * sep - perp2[hit]), 0.0, d).min())
            reach = min(reach, leg_time_to(d, inp.v_max_mps, inp.a_max_mps2, s))
    clear = leg_time_to(inp.return_agl_m, inp.descent_mps, inp.a_max_mps2, sep) if math.isfinite(inp.descent_mps) else 0.0
    return climb + (0.0 if not math.isfinite(reach) else reach), clear


def _sizing(inp: ChainInputs, g: Chain) -> dict | str:
    """Rotation period, apron mode and fleet for chain `g`, or what stops it: battery, apron, fleet."""
    sep = inp.min_sep_m
    n = g.n_slots
    pads = inp.pads_xy or (inp.gcs_xy,)
    ends = _sweep_samples(g) if (g.split or g.pivot) else (g.w_lo, g.w_hi)  # a split or pivot line is longest mid-sweep
    lasts = [_points(g, w, [g.n_slots])[0] for w in ends]
    far = max(math.dist(p, a) for p in pads for a in lasts)
    t_home = leg_time(far, inp.v_max_mps, inp.a_max_mps2) + leg_time(sep, inp.climb_max_mps, inp.a_max_mps2)
    # The apron is busy for `takeoff_apron_s` from each launch; a launch is `takeoff_time` before its step.
    # Where the take-off is longer than its hold on the apron (lead > 0) the apron frees up `lead` before
    # the step: measured from that moment (the step shifted earlier by `lead`, the arrival home later by
    # it), the apron works exactly as `_period` assumes. The lead costs battery, not apron time.
    # The rotation period is never shorter than a step (`step_timing`): before 2026-11-17 `design` could
    # return lines its own step timing rejected (B08 review finding (a); brief B02 step 1).
    lo_hold = max(inp.takeoff_cycle_s, takeoff_vertical_s(inp))       # no take-off is shorter (cheap check first)
    if not any(_period(n, inp.t_max_s - lo_hold - inp.landing_budget_s - inp.landing_reserve_s, t_home,
                       inp.landing_budget_s, lo_hold, ov) for ov in (False, True)):
        return "battery: no time on station after take-off, flight home and landing" \
            if inp.t_max_s - lo_hold - inp.landing_budget_s - inp.landing_reserve_s - t_home <= 0.0 else "apron"
    tm = step_timing(g, inp)
    if not tm.step_s:
        return tm.reason
    landing, takeoff = inp.landing_budget_s, takeoff_apron_s(inp, tm.entry_xy)
    t_to = tm.takeoff_s
    lead = t_to - takeoff
    budget = inp.t_max_s - takeoff - landing - inp.landing_reserve_s
    if budget - t_home <= 0.0:
        return "battery: no time on station after take-off, flight home and landing"
    reach, clear = _apron_reach(inp, g)
    matrix = overlap_matrix(g, inp) if inp.pads_xy else []
    core = _overlap_core(matrix)
    def attempt(p_floor: float, land: float, hold: float, apron: tuple[float, float] | None) -> dict | str | None:
        """The sized line with these apron times and this floor on the period, "fleet", or None."""
        short_of_fleet = False
        for overlap in (False, True):
            got = _period(n, budget, t_home + lead, land, hold, overlap, p_floor, apron)
            if got is None:
                continue
            period, start = got                                    # start: from the shifted step
            need = n + math.ceil((start + land + inp.swap_s + hold) / period - TOL_M)
            order: tuple[int, ...] = ()
            lag = 0
            if need > inp.fleet:
                short_of_fleet = True
                continue
            if overlap:
                lag = n + int(math.floor(start / period + TOL_M)) + 1      # steps between a drone's entry and the
                found = None                                               # take-off that overlaps its landing
                for size in range(need, min(inp.fleet, len(core)) + 1):
                    found = _launch_order(matrix, core, size, lag)
                    if found is not None:
                        need = size
                        break
                if found is None:
                    continue
                order = found
            return dict(period_s=period, landing_start_s=start - lead, sortie_s=t_to + n * period + start - lead + land,
                        apron_mode="overlap" if overlap else "sequential", launch_order=order,
                        overlap_lag=lag if overlap else 0, overlap_pads=len(core),
                        fleet_needed=need, time_home_s=t_home, takeoff_s=t_to, apron_hold_s=hold)
        return "fleet" if short_of_fleet else None

    got = attempt(tm.step_s, landing, takeoff, (reach + lead, clear))
    if got is not None:
        return got
    # What binds (brief B02 seventh session, small item (a): this said "apron" for all three). "step": with no floor
    # on the period the line would fit, so the time a step takes binds (`step_timing`); "apron": with no floor and an
    # apron that takes no time it would fit; else the battery holds fewer periods on station.
    if attempt(0.0, landing, takeoff, (reach + lead, clear)) is not None:
        return "step"
    if attempt(0.0, 0.0, 0.0, None) is not None:
        return "apron"
    return "battery: the battery holds fewer periods on station"


def _covered(inp: ChainInputs, search_u: tuple[float, ...], width: float) -> float:
    if width <= 0.0:
        return 1.0
    half, reach, total = inp.footprint_across_m / 2.0, 0.0, 0.0
    for u in search_u:
        lo, hi = max(u - half, reach, 0.0), min(u + half, width)
        if hi > lo:
            total += hi - lo
            reach = hi
    return min(total / width, 1.0)


def design(inp: ChainInputs) -> Chain:
    """The longest conveyor line these inputs can sustain, or `feasible=False` with the reason. A line said to be
    limited by the fleet is so only if more drones would make it longer: otherwise the reason is the one the same
    question gives with no limit on the fleet (07 D130; at R_COMM 50 a fleet of 19 said `fleet` for the same line that
    fleets 20-24 said was limited by the apron).

    Memoised (07 D181, B05 review F2): a pure function of `inp`, so a repeated question gets the answer already
    computed. At a live T_MAX_BATTERY drop every drone and the GCS design the same successor line in the same step
    (`Schedule.with_tmax`), 0.5-0.8 s each. The key is `repr(inp)` (every field with its type: 50 and 50.0 are
    different keys) and the `_design` in use (`tools/uavsim_conveyor_check.flown_schedule` swaps it)."""
    return _design_memo(_design, repr(inp), inp)


def design_fit(inp: ChainInputs) -> tuple[ChainInputs, Chain]:
    """`design(inp)` if a line flies at its spacing; otherwise the line at the spacing `fit_spacing` takes from
    `inp.spacing_fallback` (07 D199, D200: of the wider spacings that fly, the one covering most). Every fallback is
    below 1 x R_COMM, so the hop stays in range, and `min_sep_m` does not change with the hop, so the separation proof
    holds; the radio margin is all that shrinks. Returns the inputs the line was designed with (fly and time it with
    those) and the line; if nothing flies, `inp` and its line. B11 (its 07 D200 on branch `b11-params`, here D208)
    stretched the hop in steps of 0.02 to the smallest that fit; merged onto `main`'s D199/D200 it uses their one
    rule instead, so a start and a live change pick the spacing the same way (07 D210)."""
    inp2 = fit_spacing(inp, inp.spacing_fallback)
    return inp2, design(inp2)


def design_start(inp: ChainInputs, r_comm_ceiling_m: float, step_m: float | None) -> tuple[ChainInputs, Chain]:
    """The line a run starts with (07 D209): `design_fit(inp)`, or, when no line flies at the live R_COMM, a line
    built for the smallest R_COMM' = R_COMM + k x `step_m` (up to the ceiling) at which one flies. That line is flown at
    the live R_COMM: its separation, apron and battery timing do not depend on R_COMM (only the hop does), so it is as
    safe as at R_COMM'; a hop longer than the live range is a broken link, and a find on the far side reaches the GCS
    when its drone comes in range (07 D194), as after a live drop with no line (07 D207). The returned inputs carry
    R_COMM' (what the line was built for); the GCS sees the live value differ and keeps the line (D207).
    At R_COMM' the spacing is the narrowest that flies on the grid `spacing_fraction` + j x `spacing_step` up to the
    widest of `spacing_fallback` (B11's stretched hop, its D200 = D208), not `fit_spacing`'s widest coverage (07 D210):
    a metre of hop above the live range is a link that cannot close. R_COMM 40: built for 45 m at 0.88, hops 39.6 m,
    all inside 40 m; `fit_spacing`'s list would give 0.9 there, hops 40.5 m, no link closing. At the live R_COMM every
    fallback hop is inside the range, so there `fit_spacing`'s rule stands. If nothing flies, `design_fit(inp)`.
    The choice of inputs is kept once per process and on disk (B14 review F3: minutes on the 1 km mirror; see
    `fit_partial`); the line is then designed from the chosen inputs as before."""
    got = _cached_choice("start", inp, (r_comm_ceiling_m, step_m), lambda: _design_start_search(inp, r_comm_ceiling_m, step_m))
    return got, design(got)


def _design_start_search(inp: ChainInputs, r_comm_ceiling_m: float, step_m: float | None) -> ChainInputs:
    inp2, ch = design_fit(inp)
    if (ch.feasible and step_timing(ch, inp2).ok) or not step_m or step_m <= 0.0:
        return inp2
    fracs = [inp.spacing_fraction]
    top, d = max(inp.spacing_fallback, default=inp.spacing_fraction), inp.spacing_step
    if d and d > 0.0:
        j = 1
        while inp.spacing_fraction + j * d <= top + 1e-9:
            fracs.append(round(inp.spacing_fraction + j * d, 9))
            j += 1
    k = 1
    while inp.r_comm_m + k * step_m <= r_comm_ceiling_m + 1e-9:
        for f in fracs:
            cand = replace(inp, r_comm_m=inp.r_comm_m + k * step_m, spacing_fraction=f)
            if flies(cand):                              # a line Schedule.build accepts (design and step timing)
                return cand
        k += 1
    # 07 D222: no line over the whole area at any range: the line sweeps the band centred on the mast that covers most,
    # at the live R_COMM (one rule for every area: chosen from the numbers, never from the area's size). Brief B14: or
    # the pivot line (`fit_pivot`), whichever of the two covers more of the area
    best = fit_partial(inp2)
    if flies(best):
        return best
    # B15-9: none at the live range: the one built for the smallest higher range (as D209 for a whole-area line) whose hop
    # still closes at the live range (R_COMM 40 on 1 km refused every line and the start raised)
    k = 1
    while inp.r_comm_m + k * step_m <= r_comm_ceiling_m + 1e-9:
        r = inp.r_comm_m + k * step_m
        f = min(top, math.floor(inp.r_comm_m / r * FRACTION_SCALE) / FRACTION_SCALE)
        if f < inp.spacing_fraction - 1e-9:
            break                                        # every hop of a line for a range this long is too long
        best = fit_partial(replace(inp, r_comm_m=r, spacing_fraction=f, spacing_fallback=()))
        if flies(best):
            return best
        k += 1
    return inp2


def fit_partial(inp: ChainInputs) -> ChainInputs:
    """Where no line flies over the whole area (`fit_band`'s condition): of the sweep band (07 D222) and the pivot line
    (brief B14, `fit_pivot`), the inputs of the one whose line covers the larger share of the area, the band on a tie;
    `inp` itself if neither flies or a whole-area line does.

    The search takes minutes on the 1 km mirror (B14 review F3: 570 s at R_COMM 50 on the development Mac), so its
    answer is kept once per process and on disk (`_choice_cache_path`), keyed by the inputs and by this module's and
    `pivot.py`'s source: the same inputs with the same code give the same choice, read back in milliseconds."""
    return _cached_choice("partial", inp, (), lambda: _fit_partial_search(inp))


_choice_memo: dict[str, ChainInputs] = {}
CHOICE_FIELDS = ("r_comm_m", "spacing_fraction", "sweep_band", "pivot")   # what `design_start` / `fit_partial` change


def _cached_choice(kind: str, inp: ChainInputs, extra: tuple, search) -> ChainInputs:
    """`search()`'s inputs, once per process and on disk, keyed by `kind`, `inp`, `extra` and the designer's source."""
    key = _choice_key(inp, (kind,) + tuple(extra))
    got = _choice_memo.get(key)
    if got is None:
        got = _choice_read(key, inp)
    if got is None:
        got = search()
        _choice_write(key, inp, got)
    _choice_memo[key] = got
    return got


def _choice_key(inp: ChainInputs, extra: tuple = ()) -> str:
    import hashlib
    from pathlib import Path
    h = hashlib.sha256(repr((inp, extra)).encode())
    for f in (Path(__file__), Path(__file__).with_name("pivot.py")):
        h.update(f.read_bytes())
    return h.hexdigest()


def _choice_cache_path(key: str):
    """`$CDAWN_DESIGN_CACHE/<key>.json`, else `runs/design_cache/` at the repository root (gitignored)."""
    import os
    from pathlib import Path
    root = os.environ.get("CDAWN_DESIGN_CACHE") or str(Path(__file__).resolve().parents[2] / "runs" / "design_cache")
    return Path(root) / f"{key}.json"


def _tuplify(v):
    return tuple(_tuplify(x) for x in v) if isinstance(v, list) else v


def _choice_read(key: str, inp: ChainInputs) -> ChainInputs | None:
    import json
    try:
        d = json.loads(_choice_cache_path(key).read_text())
        if d.get("inputs") != repr(inp):
            return None
        return inp if d["same"] else replace(inp, **{k: _tuplify(v) for k, v in d["fields"].items()})
    except Exception:                                   # no cache, unreadable or stale: search
        return None


def _choice_write(key: str, inp: ChainInputs, got: ChainInputs) -> None:
    import json
    try:
        path = _choice_cache_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        fields = {k: getattr(got, k) for k in CHOICE_FIELDS}
        if replace(inp, **fields) != got:                # a change outside CHOICE_FIELDS: do not cache it
            return
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"inputs": repr(inp), "same": got is inp, "fields": fields}))
        tmp.replace(path)
    except Exception:                                   # read-only or full disk: the search still answered
        pass


def _fit_partial_search(inp: ChainInputs) -> ChainInputs:
    banded = fit_band(inp)
    if banded is inp and flies(inp):
        return inp
    piv = fit_pivot(inp)
    if piv is inp:
        return banded
    if banded is inp:
        return piv
    return piv if design(piv).covered_fraction > design(banded).covered_fraction + TOL_M else banded


def fit_pivot(inp: ChainInputs) -> ChainInputs:
    """Brief B14: `inp` with the pivot shape (`ChainInputs.pivot`) and relay spacing (its own or one of
    `spacing_fallback`) whose line covers the largest share of the area, the narrowest spacing on a tie, as 07 D200
    picks a spacing; `inp` if a line flies over the whole area or no pivot line flies. See `pivot.fit`."""
    if flies(inp):
        return inp
    return _fit_pivot_memo(repr(inp), inp)


@functools.lru_cache(maxsize=32)
def _fit_pivot_memo(key: str, inp: ChainInputs) -> ChainInputs:
    """`fit_pivot`'s search, once per inputs (as `design`, 07 D181): the twin and the GCS each build the start schedule,
    and the search takes minutes on the 1 km mirror."""
    from . import pivot as pv
    return pv.fit(inp)


@functools.lru_cache(maxsize=64)
def _design_memo(impl, key: str, inp: ChainInputs) -> Chain:
    ch = impl(inp)
    if ch.reason != "fleet":
        return ch
    free = impl(replace(inp, fleet=FLEET_UNBOUNDED))
    if free.feasible == ch.feasible and (not ch.feasible or free.n_slots == ch.n_slots):
        return replace(ch, reason=free.reason)
    return ch


FLEET_UNBOUNDED = 10 ** 6   # "no limit on the fleet", for `design`'s label only


def _design(inp: ChainInputs) -> Chain:
    """Today's line (`_design_classic`), or a split chain (07 D133) where one covers more of the area. With a sweep band
    (07 D222) `covered_fraction` is scaled by the band's share of the sweep span, so it stays a share of the area."""
    if inp.pivot is not None:
        from . import pivot as pv
        return pv.design_for(inp)
    ch = classic = _design_classic(inp)
    if classic.feasible and classic.covered_fraction < 1.0 - SPLIT_GAIN_MIN:
        sp = _design_split(inp, classic)
        if sp is not None and sp.covered_fraction >= classic.covered_fraction + SPLIT_GAIN_MIN:
            ch = sp
    if inp.sweep_band is not None and ch.feasible:
        ch = replace(ch, covered_fraction=ch.covered_fraction * _band_share(inp))
    return ch


SPLIT_SWEEP_FRACTIONS = (1.0, 0.9, 0.8, 0.75, 0.7, 0.65, 0.6, 0.55, 0.5)   # sweep speeds a split chain tries, as
#                                                     fractions of policy.search_speed_mps (fastest first; algorithm choice)
SPLIT_FEWER = 3         # a split chain may have up to this many slots fewer than today's line (search effort)
SPLIT_SHAPES = 6        # `_geometry_split` stops once this many shapes pass `_check` (search effort)
SPLIT_TRIES = 2         # split shapes (best first) sized per chain length before a shorter one is tried (search effort)
SPLIT_GAIN_MIN = 0.01   # a split chain is used only if it covers at least this much more of the area (algorithm choice)


def _covered_split(inp: ChainInputs, ch: Chain, width: float) -> float:
    """Share of the area under a split line's footprints: the line's length changes with the sweep coordinate, so
    each row is the width share of the line there (`_covered`), averaged over the sweep. Only the line's slots count
    (an arm relay over the forest's edge sees it too; left out, so the figure is not optimistic)."""
    if width <= 0.0:
        return 1.0
    rows = []
    for w in _sweep_samples(ch):
        lam = _arm_world(ch, w)[1]
        us = tuple(ch.u_join + i * ch.split_hop_m - lam for i in range(ch.n_slots) if i * ch.split_hop_m > lam + TOL_M)
        rows.append(_covered(inp, us, width))
    return float(np.mean(rows)) if rows else 0.0


def _geometry_split(inp: ChainInputs, n: int, n_full: int, spacing: float, edge: float) -> list[Chain] | str:
    """Split chains of `n` slots `spacing` apart (07 D133) that pass every check of `_check`, best first: the gate as
    in `_geometry`; the arm as long as the reach from the gate to the line's start times (1 + slack), and at least
    `arm_min_m` = the chain's length less the line's full length (folded in `_geometry`'s Z where the reach is
    shorter). The reason if there is none, or if the arm would never be longer than that minimum (then it is today's
    chain, which `_geometry` builds)."""
    axis, sign, u_near, width, _gap, w_min, w_max = _frame(inp)
    w_min, w_max = _sweep_limits(inp, w_min, w_max)
    hop, sep = inp.hop_m, inp.min_sep_m
    half_along = inp.footprint_along_m / 2.0
    w_lo, w_hi = w_min + half_along, w_max - half_along
    if w_hi < w_lo:
        w_lo = w_hi = (w_min + w_max) / 2.0
    gw = inp.gcs_xy[1] if axis == 0 else inp.gcs_xy[0]
    base = Chain(feasible=True, reason="", axis=axis, sign=sign, u_near=u_near, w_lo=w_lo, w_hi=w_hi,
                 w_start=min(max(gw, w_lo), w_hi), n_search_full=n_full, split=True, split_hop_m=spacing, u_join=edge)
    joins = [_xy(base, edge, w) for w in _sweep_samples(base)]
    a_min = (n - 1) * spacing - (max(width - edge, edge) - edge)
    reason = "a split chain is no longer than the line it would replace"
    out: list[tuple[tuple, Chain]] = []
    for gi, gf in enumerate(GATE_FRACTIONS):
        ga = ((inp.gcs_xy[0] + sign * gf * hop, inp.gcs_xy[1]) if axis == 0
              else (inp.gcs_xy[0], inp.gcs_xy[1] + sign * gf * hop))
        if inp.pads_xy and min(math.dist(ga, p) for p in inp.pads_xy) < sep:
            continue
        reach = [math.dist(ga, p) for p in joins]
        d_min, d_max = min(reach), max(reach)
        if d_max <= hop:
            continue
        for si, slack in enumerate(ARM_SLACK):
            longest = d_max * (1.0 + slack)
            if a_min >= longest - TOL_M:
                continue
            shapes = []
            for ri, rf in enumerate(ARM_RADIUS):
                rho, fold = rf * sep, ARM_FOLD_MARGIN * d_min
                if fold <= 4.0 * rho:
                    continue
                lam_min = max(a_min, d_min * (1.0 + slack))            # the shortest the arm ever is
                b = max((lam_min - 2.0 * math.pi * rho - math.sqrt(fold * fold - 16.0 * rho * rho)) / 2.0, 0.0)
                if (lam_min - b) / 2.0 - math.pi * rho >= 0.0:
                    shapes.append((ri, b, rho))
            if not shapes:
                reason = "the arm cannot fold short enough"
            n_link = sum(1 for i in range(n) if i * spacing < longest - TOL_M)
            search_u = tuple(edge + i * spacing - longest for i in range(n) if i * spacing >= longest - TOL_M)
            if not search_u:                                          # every row of the sweep gets searched
                reason = "a split chain would leave the sweep's ends unsearched"
                continue
            for ri, b, rho in shapes:
                cand = replace(base, gate_xy=ga, n_link=n_link, n_search=n - n_link, search_u=search_u,
                               arm_hops=n_link, arm_hop_m=spacing, arm_len_m=longest, arm_mid_m=b, arm_radius_m=rho,
                               arm_min_m=max(a_min, 0.0), arm_slack=slack)
                for side in (1.0, -1.0):
                    got = _check(replace(cand, arm_side=side), inp)
                    if isinstance(got, str):
                        reason = got
                    else:
                        out.append(((gi, si, ri, -got.min_pair_step_m), got))
                if len(out) >= SPLIT_SHAPES:
                    return [c for _k, c in sorted(out, key=lambda kc: kc[0])]
    if not out:
        return reason
    return [c for _k, c in sorted(out, key=lambda kc: kc[0])]


def _design_split(inp: ChainInputs, classic: Chain) -> Chain | None:
    """The longest split chain (07 D133) the battery, the apron and the fleet sustain, at the fastest sweep in
    SPLIT_SWEEP_FRACTIONS that leaves a step no longer than the period; None if there is none. `_design` uses it
    only if it covers more of the area than `classic` (it may have fewer slots: its far end flies farther home)."""
    _axis, _sign, _u_near, width, _gap, _w_min, _w_max = _frame(inp)
    lane = inp.footprint_across_m * (1.0 - inp.lane_overlap)
    spacing, edge = min(inp.hop_m, lane), lane / 2.0
    if spacing < inp.min_sep_m or inp.search_speed_mps <= 0.0:
        return None
    # The hand-over at the gate: the entrant can follow the gate drone in only so early (`entry_lead`), so the chain's
    # route to the mast breaks for part of every slide, and longer the longer the slide (07 D133: 7.2 s a step at a
    # 36 s slide against 4.4 s for today's line at R_COMM 50, from the schedule). A split chain sweeps no faster than
    # leaves its slide no longer than today's line's: the hand-over is then no worse than today.
    tm_classic = step_timing(classic, inp)
    slide_max = tm_classic.slide_s if tm_classic.ok else math.inf
    # No longer than today's line: a split chain's far end flies farther home on the same apron, so a length the
    # battery or the apron refused today's line is refused this one too (`_sizing`). At most SPLIT_FEWER shorter.
    for n in range(classic.n_slots, max(classic.n_slots - SPLIT_FEWER, 1), -1):
        cands = _geometry_split(inp, n, classic.n_search_full, spacing, edge)
        if isinstance(cands, str):
            continue
        v0, tried = inp.search_speed_mps, 0
        for g in cands:
            if tried >= SPLIT_TRIES:
                break
            if entry_point(g, inp) is None:                           # no waiting point: no speed helps
                continue
            tried += 1
            # The slowest sweep gives the shortest step. If even that chain cannot be sized, no speed can size it
            # (battery, apron, fleet). Otherwise its period stands for every faster sweep whose step still fits in
            # it, and the step is `step_timing`'s sum with the slide at the speed the sweep leaves over.
            slow = min(SPLIT_SWEEP_FRACTIONS)
            g_slow = replace(g, sweep_mps=v0 * slow, max_slot_speed_mps=g.max_slot_speed_mps * slow)
            size = _sizing(inp, g_slow)
            if isinstance(size, str):
                break                                                 # another shape of this length neither
            tm = step_timing(g_slow, inp)
            per_slot = tm.slide_s * (inp.v_max_mps / SLIDE_MARGIN - g_slow.max_slot_speed_mps) / SLIDE_PEAK
            fixed = tm.step_s - tm.slide_s
            for fr in sorted(SPLIT_SWEEP_FRACTIONS, reverse=True):
                spare = inp.v_max_mps / SLIDE_MARGIN - g.max_slot_speed_mps * fr
                if spare <= 0.0 or fixed + SLIDE_PEAK * per_slot / spare > size["period_s"] + TOL_M:
                    continue
                if SLIDE_PEAK * per_slot / spare > slide_max + TOL_M:
                    continue
                gv = replace(g, sweep_mps=v0 * fr, max_slot_speed_mps=g.max_slot_speed_mps * fr)
                got = _sizing(inp, gv)
                if isinstance(got, str):
                    continue
                pass_s = sweep_pass_s(gv, inp)
                cov = _covered_split(inp, gv, width)
                return replace(gv, reason="" if cov >= 1.0 - TOL_M else classic.reason, covered_fraction=cov,
                               pass_s=pass_s, mean_wait_s=MEAN_WAIT_FACTOR * pass_s, **got)
    return None


def _design_classic(inp: ChainInputs) -> Chain:
    _axis, _sign, _u_near, width, _gap, _w_min, _w_max = _frame(inp)
    hop, sep = inp.hop_m, inp.min_sep_m
    lane = inp.footprint_across_m * (1.0 - inp.lane_overlap)
    edge = lane / 2.0
    if min(hop, lane) < sep:
        return Chain(False, "slot spacing would be below R_SAFE + buffer (radio range or footprint too small)")
    span = max(width - 2.0 * edge, 0.0)
    n_full = math.ceil(span / min(hop, lane)) + 1
    spacing_full = span / (n_full - 1) if n_full > 1 else 0.0
    if n_full > 1 and spacing_full < sep:                             # a narrow area: fewer, wider-spaced slots
        n_full = max(int(span // sep) + 1, 1)
        spacing_full = span / (n_full - 1) if n_full > 1 else 0.0
    last_reason = "no line fits"
    shapes: dict[bool, Chain | str] = {}                              # the arm does not depend on the line's length
    for n in range(n_full, 0, -1):
        full = n == n_full
        if full not in shapes:
            shapes[full] = _geometry(inp, n, n_full, spacing_full if full else min(hop, lane), edge)
        g = shapes[full]
        if isinstance(g, str):
            last_reason = g
            continue
        g = replace(g, n_search=n, search_u=g.search_u[:n])
        size = _sizing(inp, g)
        if isinstance(size, str):
            last_reason = size
            continue
        pass_s = sweep_pass_s(g, inp)
        return replace(g, reason="" if full else last_reason, covered_fraction=_covered(inp, g.search_u, width),
                       pass_s=pass_s, mean_wait_s=MEAN_WAIT_FACTOR * pass_s, **size)
    return Chain(False, last_reason, n_search_full=n_full)


def flies(inp: ChainInputs) -> bool:
    """A line exists for `inp` and its steps can be flown on the clock (what `conveyor.Schedule` needs)."""
    ch = design(inp)
    return ch.feasible and step_timing(ch, inp).ok


def fit_spacing(inp: ChainInputs, wider: tuple[float, ...]) -> ChainInputs:
    """07 D199, D200: `inp` itself if a line flies at its relay spacing; otherwise `inp` at a spacing in `wider`
    (`policy.relay_spacing_fallback`, fractions of R_COMM, narrowest first) at which one does (below); `inp` if none does.
    At R_COMM 50 the scenario's 0.8 (hops of 40 m) refuses R_SAFE 21 m and up at the start of a run: with R_SAFE +
    buffer at 26 m no point near the gate, which stands 31.1 m from the nearest pad, lets an entrant wait and fly to the
    gate 27 m clear of every pad and slot (`_entry_point`), and from 23 m no arm shape keeps its relays apart
    (`_check`). A wider hop moves the gate out from the apron and spreads the arm. It spends position slack on each hop,
    never separation: R_SAFE + `buffer_m` stays the planning distance, and the link still closes at R_COMM (M5).
    Of the spacings in `wider` that fly, the one whose line covers the largest share of the width (`covered_fraction`),
    the narrowest on a tie (07 D200). At R_COMM 50 the widest covers most (0.936 of the width at 0.95 against 0.884 at
    0.9 and 0.912 at 0.85, R_SAFE 21-25 m) and, the gate standing farther from the pads, the entrant reaches it sooner
    after the gate drone slides out, so the line is cut from the mast less of each step (schedule alone, twin: route to
    the mast 0.927 -> 0.948 at 21 m, 0.899 -> 0.936 at 23 m); at R_COMM 75 and 30 m it covers least (0.902 against
    0.962), so the first that flies is not always the best."""
    if not wider or flies(inp):
        return inp
    best = None
    for f in wider:
        if f <= inp.spacing_fraction + TOL_M:
            continue
        cand = replace(inp, spacing_fraction=float(f))
        if flies(cand):
            cov = design(cand).covered_fraction
            if best is None or cov > best[0] + TOL_M:
                best = (cov, cand)
    return inp if best is None else best[1]


SWEEP_BAND_FRACTIONS = (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)   # sweep band widths `fit_band` tries, as fractions of the
#                                                    area's sweep span (a search grid, not a world value; 07 D222)


def fit_band(inp: ChainInputs, fractions: tuple[float, ...] = SWEEP_BAND_FRACTIONS) -> ChainInputs:
    """Branch forest-1km (07 D222): `inp` itself if a line flies over the whole area or `fractions` is empty; otherwise
    `inp` with the sweep band, of the bands of `fractions` x the area's sweep span centred on the GCS's sweep coordinate
    (moved inside the area where it would stick out), in which a line flies at a spacing `fit_spacing` takes, the one
    whose line covers the largest share of the area (`covered_fraction`, scaled by the band), the narrowest on a tie,
    as 07 D200 picks a spacing. `inp` if none flies.

    Why (eval_results/km1000_20261123/why_refused.txt, analyser): over the organisers' 1 km forest the arm must reach
    the line's near end from about 50-110 m (in front of the gate) to about 480-490 m (at the sweep's ends), x4.3-10.3.
    At R_COMM 100 the folding arm's relays then move faster than the vehicle can fly; at R_COMM 50 two relays of the
    folded arm come within 19.1-20.4 m (below R_SAFE + buffer) or, at 0.95, no entrant waiting point exists. A band
    centred on the mast keeps the reach ratio of the 500 m world. The band moves nothing the line flies in a world
    where the whole area flies (500 m: `fractions` is never reached)."""
    if not fractions or flies(inp):
        return inp
    _a, _s, _u, _width, _gap, w_min, w_max = _frame(inp)
    gw = inp.gcs_xy[1] if _a == 0 else inp.gcs_xy[0]
    span = w_max - w_min
    best = None
    for f in sorted(float(x) for x in fractions):
        if not 0.0 < f < 1.0:
            continue
        half = f * span / 2.0
        lo = min(max(gw - half, w_min), w_max - 2.0 * half)
        cand = fit_spacing(replace(inp, sweep_band=(lo, lo + 2.0 * half)), inp.spacing_fallback)
        if flies(cand):
            cov = design(cand).covered_fraction
            if best is None or cov > best[0] + TOL_M:
                best = (cov, cand)
    return inp if best is None else best[1]


def spacing_fallback(sc) -> tuple[float, ...]:
    """`policy.relay_spacing_fallback` (07 D199): the wider relay spacings tried, narrowest first; () when absent."""
    return tuple(float(f) for f in (sc.opt("policy.relay_spacing_fallback", None) or ()))


def _why_not(inp: ChainInputs) -> str:
    """The check that refuses `inp`: `design`'s reason, else the step timing's; "" if a line flies."""
    ch = design(inp)
    if not ch.feasible:
        return ch.reason
    tm = step_timing(ch, inp)
    return "" if tm.ok else (ch.reason or tm.reason)


def refusal(inp: ChainInputs, wider: tuple[float, ...]) -> str:
    """Why no line flies for `inp` as `fit_spacing` left it (07 D200): with no wider spacing to try, the check
    that refuses it; otherwise that every spacing from its own to the widest of `wider` was tried, and the check that
    refused the widest. At R_COMM 50 and R_SAFE 27 m the 0.8 attempt fails `_geometry` and the 0.95 attempt `_check`:
    naming only the first told the evaluator to look at the gate relay when the arm was what could not be built."""
    tried = [float(f) for f in wider if f > inp.spacing_fraction + TOL_M]
    if not tried or flies(inp):
        return _why_not(inp)
    last = replace(inp, spacing_fraction=tried[-1])
    return (f"no relay spacing from {inp.spacing_fraction:g} to {tried[-1]:g} x R_COMM flies; "
            f"at {tried[-1]:g}: {_why_not(last) or 'no reason given'}")


def inputs_from_scenario(sc, manifest, r_comm_m: float, r_safe_m: float, t_max_s: float,
                         fleet: int | None = None) -> ChainInputs:
    """Build the inputs from the scenario, the manifest and the live parameters (docs/04). The relay spacing is
    `policy.relay_spacing_fraction`, or, when no line flies at it, the spacing of `policy.relay_spacing_fallback` whose
    line flies and covers most (`fit_spacing`, 07 D199, D200)."""
    from ..config.geometry import CameraModel
    cam = CameraModel.from_fov(int(sc.get("sensors.rgb.width_px")), int(sc.get("sensors.rgb.height_px")),
                               sc.num("sensors.rgb.hfov_rad"))
    agl = sc.num("policy.search_agl_m")
    across, along = cam.footprint_m(agl)
    pads = tuple((v.spawn_enu[0], v.spawn_enu[1]) for v in manifest.vehicles)
    tk = sc.opt("vehicle.takeoff", None) or {}                # absent: the autopilot climbs on our first setpoint
    wider = spacing_fallback(sc)
    return fit_spacing(ChainInputs(
        extent=tuple(manifest.extent_enu), gcs_xy=tuple(manifest.gcs_pose_enu[:2]), pads_xy=pads,
        r_comm_m=r_comm_m, r_safe_m=r_safe_m, t_max_s=t_max_s,
        fleet=len(manifest.vehicles) if fleet is None else fleet,
        spacing_fraction=sc.num("policy.relay_spacing_fraction"), buffer_m=sc.num("policy.separation_buffer_m"),
        lane_overlap=sc.num("policy.lane_overlap"), footprint_across_m=across, footprint_along_m=along,
        search_agl_m=agl, search_speed_mps=sc.num("policy.search_speed_mps"),
        v_max_mps=sc.num("vehicle.v_max_mps"), climb_max_mps=sc.num("vehicle.climb_max_mps"),
        swap_s=sc.num("vehicle.battery_swap_s"), landing_budget_s=sc.num("apron.landing_budget_s"),
        takeoff_cycle_s=sc.num("apron.takeoff_cycle_s"), landing_reserve_s=sc.num("policy.landing_reserve_s"),
        a_max_mps2=sc.num("vehicle.a_max_mps2"), arm_to_air_s=float(tk.get("arm_to_air_s", 0.0)),
        takeoff_handoff_m=float(tk.get("handoff_m", 0.0)), descent_mps=sc.num("vehicle.descent_max_mps"),
        spacing_fallback=wider, spacing_step=sc.opt("policy.relay_spacing_fraction_step", None)), wider)
