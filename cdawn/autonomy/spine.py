"""Brief B16 (branch b16-open-design, decision B16-1): the spine and the crossbar. Pure planner plus a thin driver.

Why. On the 1 km forest the conveyor line (07 D222) holds a band of 27-28 % of the area with reports inside 10 s: its
arm must fold from about 50 m to 490 m over a full sweep, and the apron's one landing and one launch per ~74 s holds the
chain to 14 slots (`eval_results/km1000_20261123/why_refused.txt`). Two facts of the world are not used by it:

  * sites stay once they appear, and the last one appears at `sites.timing.window_s[1]` (1800 s, S12), so one pass
    over a point after that time sees whatever will ever be there (a pass before it finds a site earlier);
  * a report counts inside 10 s from its *detection* (S24), so what matters is being connected when the camera sees it.

The shape. A **spine** of relays hovers still on the line from the GCS mast straight into the area (the axis that
points away from the GCS, "u"), one hop apart, at the search layer: nothing in it moves, so nothing folds and nothing
slides. A **crossbar** of searchers, one camera lane apart (no farther than a hop), hangs off the spine across it: its
root is one separation plus a buffer to the side of the spine, so the root is always in range of the nearest relay,
and the crossbar sweeps along the spine at the search speed, out to the far end of the area or as far as the last
relay reaches. Then it climbs one layer, slides across the spine to the other side, comes down and sweeps back. Every
find is made in range of the chain. With 24 drones at R_COMM 100 the spine reaches the far edge and the crossbar covers
the full width: the whole forest is under a connected camera once per cycle (analyser, below).

When. Battery (T_MAX_BATTERY) holds a drone up about half the mission and the apron lands one drone at a time, so the
whole fleet cannot hold the shape for the whole mission. This first version flies it **once, late**: every drone flies
one sortie, timed so that a full cycle of the crossbar starts when the last site appears; the crossbar may form
earlier and fly part of a cycle before (as much as the battery allows). At the end each drone lands on its own spot on
open ground beside the forest (07 D142's landing, B12's sweep drones', 07 D214's H4: "on its pad or the last spot its
own events name"), so no landing waits for the apron. (An early shift that lands and relaunches is the next step.)

Layers (heights above the ground, from the scenario): L0 the search layer (`policy.search_agl_m`); L1 = L0 + one
layer gap, where the crossbar slides across the spine; L2 = L0 + two layer gaps, where drones fly out and home. The
layer gap is R_SAFE + 2 x `policy.separation_buffer_m` (one separation plus a buffer), so a drone on one layer passing
over a drone on the layer below keeps a separation. Out and home legs run at L2 straight from the pad to above the
station and from the station to above the landing spot; launches are ordered farthest station first, so a later
launch never passes over an earlier drone still coming down.

Safety, proved on the schedule (`check`): every pair of airborne drones sampled every `CHECK_DT_S` stays at least
R_SAFE + buffer apart; every sortie ends inside T_MAX_BATTERY - `policy.landing_reserve_s`; launches are one apron
take-off cycle apart (the run's first launch one cycle more: ArduCopter's first arming, 07 D106); every point inside the
geofence. A plan that fails a check is not returned (`plan` tries the next shape). Under the schedule, as always, the
safety layer acts on what each drone hears.

Fair play (S17): the manifest (area, GCS, pads), the live parameters and the scenario only. No site position, no ground
truth. Never RTL. One logic for every area: the split between spine and crossbar is chosen from the numbers
(`_shapes`: the one whose connected union covers most), never from the area's size.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import formation as fm
from ..models.energy import RotorPowerModel

CHECK_DT_S = 0.5          # the schedule's separation check samples every this many seconds (algorithm choice)
FORM_STEP_S = 10.0        # formation times tried, this far apart (search grid, algorithm choice)
ARRIVE_MARGIN_S = 5.0     # a drone is on its station this long before it is needed (algorithm choice)
ENERGY_MARGIN_S = 15.0    # hover seconds kept beyond the landing reserve for tracking the clock (algorithm choice;
                          # the twin's first flights drew 1-3 % over the planned path's energy, eval_results/b16_20261126)


# ------------------------------------------------------------------ inputs
@dataclass(frozen=True)
class Inputs:
    extent: tuple[float, float, float, float]      # manifest mission extent (x0, x1, y0, y1)
    gcs_xy: tuple[float, float]                    # manifest GCS pose
    pads: tuple[tuple[int, tuple[float, float]], ...]   # (sysid, pad xy) for every drone of the fleet, by sysid
    fence: tuple[float, float, float, float]       # Airspace.fence_box()
    r_comm_m: float                                # live
    r_safe_m: float                                # live
    t_max_s: float                                 # live T_MAX_BATTERY, s
    buffer_m: float                                # policy.separation_buffer_m
    search_agl_m: float                            # policy.search_agl_m
    search_speed_mps: float                        # policy.search_speed_mps
    v_max_mps: float                               # vehicle.v_max_mps
    climb_mps: float                               # vehicle.climb_max_mps
    descent_mps: float                             # vehicle.descent_max_mps
    a_max_mps2: float                              # vehicle.a_max_mps2
    arm_to_air_s: float                            # vehicle.takeoff.arm_to_air_s
    handoff_m: float                               # vehicle.takeoff.handoff_m
    takeoff_cycle_s: float                         # apron.takeoff_cycle_s
    landing_reserve_s: float                       # policy.landing_reserve_s
    foot_across_m: float                           # camera footprint across track at the search layer
    foot_along_m: float                            # ... along track
    lane_overlap: float                            # policy.lane_overlap
    hop_fraction: float                            # policy.spine_hop_fraction: spine hop / R_COMM
    reach_fraction: float                          # policy.bridge_reach_fraction: a link closes within this x R_COMM
    t_last_site_s: float                           # sites.timing.window_s[1] (S12): the last site has appeared
    t_end_s: float                                 # mission.duration_s
    spares: int                                    # policy.spine_spares: drones kept on their pads
    power: object = None                           # models.energy.RotorPowerModel (the battery holds hover x T_MAX)

    @property
    def sep(self) -> float:
        return self.r_safe_m + self.buffer_m

    @property
    def layer_gap(self) -> float:
        return self.r_safe_m + 2.0 * self.buffer_m

    @property
    def lane(self) -> float:
        return self.foot_across_m * (1.0 - self.lane_overlap)

    @property
    def hop(self) -> float:
        return self.hop_fraction * self.r_comm_m

    @property
    def reach(self) -> float:
        return self.reach_fraction * self.r_comm_m


def inputs_from_scenario(sc, manifest, r_comm_m: float, r_safe_m: float, t_max_s: float, fence) -> Inputs:
    """From the scenario, the manifest and the live parameters (docs/04)."""
    from ..config.geometry import CameraModel
    cam = CameraModel.from_fov(int(sc.get("sensors.rgb.width_px")), int(sc.get("sensors.rgb.height_px")),
                               sc.num("sensors.rgb.hfov_rad"))
    agl = sc.num("policy.search_agl_m")
    across, along = cam.footprint_m(agl)
    tk = sc.opt("vehicle.takeoff", None) or {}
    pads = tuple(sorted((v.sysid, (float(v.spawn_enu[0]), float(v.spawn_enu[1]))) for v in manifest.vehicles))
    return Inputs(
        extent=tuple(float(c) for c in manifest.extent_enu), gcs_xy=tuple(float(c) for c in manifest.gcs_pose_enu[:2]),
        pads=pads, fence=tuple(float(c) for c in fence), r_comm_m=float(r_comm_m), r_safe_m=float(r_safe_m),
        t_max_s=float(t_max_s), buffer_m=sc.num("policy.separation_buffer_m"), search_agl_m=agl,
        search_speed_mps=sc.num("policy.search_speed_mps"), v_max_mps=sc.num("vehicle.v_max_mps"),
        climb_mps=sc.num("vehicle.climb_max_mps"), descent_mps=sc.num("vehicle.descent_max_mps"),
        a_max_mps2=sc.num("vehicle.a_max_mps2"), arm_to_air_s=float(tk.get("arm_to_air_s", 0.0)),
        handoff_m=float(tk.get("handoff_m", 0.0)), takeoff_cycle_s=sc.num("apron.takeoff_cycle_s"),
        landing_reserve_s=sc.num("policy.landing_reserve_s"), foot_across_m=across, foot_along_m=along,
        lane_overlap=sc.num("policy.lane_overlap"), hop_fraction=sc.num("policy.spine_hop_fraction"),
        reach_fraction=sc.num("policy.bridge_reach_fraction"),
        t_last_site_s=float(sc.get("sites.timing.window_s")[1]), t_end_s=sc.num("mission.duration_s"),
        spares=int(sc.opt("policy.spine_spares", 0) or 0), power=RotorPowerModel.from_scenario(sc))


# ------------------------------------------------------------------ frame
@dataclass(frozen=True)
class Frame:
    """u: along the axis from the GCS into the area (0 at the GCS); w: across it (the area's own coordinate)."""
    axis: int            # 0: u is along x, 1: along y
    sign: float          # +1: u grows with the coordinate
    g_u: float           # the GCS's coordinate on the u axis (world)
    w_s: float           # the spine's line (world coordinate across), the GCS's own, inside the area
    u_a: float           # the area's near edge, u
    u_b: float           # the area's far edge, u
    w_lo: float          # the area across, world
    w_hi: float

    def xy(self, u: float, w: float) -> tuple[float, float]:
        a = self.g_u + self.sign * u
        return (a, w) if self.axis == 0 else (w, a)

    def uw(self, x: float, y: float) -> tuple[float, float]:
        a, w = (x, y) if self.axis == 0 else (y, x)
        return self.sign * (a - self.g_u), w


def frame(inp: Inputs) -> Frame | None:
    """The GCS must stand outside the area on one side; None otherwise (no spine: the caller keeps its own mode)."""
    x0, x1, y0, y1 = inp.extent
    gx, gy = inp.gcs_xy
    gaps = [(x0 - gx, 0, 1.0), (gx - x1, 0, -1.0), (y0 - gy, 1, 1.0), (gy - y1, 1, -1.0)]
    gap, axis, sign = max(gaps)
    if gap <= 0.0:
        return None
    if axis == 0:
        g_u, near, far, w_lo, w_hi, w_g = gx, (x0 if sign > 0 else x1), (x1 if sign > 0 else x0), y0, y1, gy
    else:
        g_u, near, far, w_lo, w_hi, w_g = gy, (y0 if sign > 0 else y1), (y1 if sign > 0 else y0), x0, x1, gx
    return Frame(axis, sign, g_u, min(max(w_g, w_lo), w_hi), sign * (near - g_u), sign * (far - g_u), w_lo, w_hi)


# ------------------------------------------------------------------ legs and tracks
@dataclass(frozen=True)
class Leg:
    t0: float
    t1: float
    a: tuple[float, float, float]      # (x, y, height above the ground)
    b: tuple[float, float, float]
    v: float                           # speed cap, rest to rest
    kind: str = "fly"                  # fly | sweep | hold | down


def _leg_at(lg: Leg, t: float, a_max: float) -> tuple[float, float, float]:
    d = math.dist(lg.a, lg.b)
    k = fm.leg_pos(d, lg.v, a_max, t - lg.t0) / d if d > 1e-9 else 1.0
    k = min(max(k, 0.0), 1.0)
    return tuple(lg.a[i] + k * (lg.b[i] - lg.a[i]) for i in range(3))


class _Builder:
    def __init__(self, inp: Inputs, start, t: float):
        self.inp, self.cur, self.t, self.out = inp, tuple(start), t, []

    def go(self, b, v: float, kind: str = "fly") -> None:
        b = tuple(float(c) for c in b)
        d = math.dist(self.cur, b)
        if d <= 1e-9:
            return
        if math.dist(self.cur[:2], b[:2]) <= 1e-9:                       # straight up or down: the vertical limits
            v = self.inp.climb_mps if b[2] > self.cur[2] else self.inp.descent_mps
        dt = fm.leg_time(d, v, self.inp.a_max_mps2)
        self.out.append(Leg(self.t, self.t + dt, self.cur, b, v, kind))
        self.t += dt
        self.cur = b

    def hold_until(self, t: float) -> None:
        if t > self.t + 1e-9:
            self.out.append(Leg(self.t, t, self.cur, self.cur, 0.0, "hold"))
            self.t = t


@dataclass(frozen=True)
class Track:
    """One drone's sortie: the autopilot's take-off over its pad at `t_launch`, the climb to the out layer, then
    `legs` to the ground on its landing spot (the last leg ends on the ground)."""
    sysid: int
    pad: tuple[float, float]
    role: str                          # "spine k" | "bar j"
    kind: str                          # relay | sweep (the task label)
    t_launch: float
    z_out: float                       # the out layer it climbs to over its pad
    t_top: float                       # there by now
    legs: tuple[Leg, ...]
    spot: tuple[float, float]          # where it lands

    @property
    def t_land(self) -> float:
        return self.legs[-1].t1 if self.legs else self.t_top

    @property
    def t_desc(self) -> float:
        """Its last leg (the descent onto its spot) begins."""
        return self.legs[-1].t0 if self.legs else self.t_top

    def pos(self, inp: Inputs, t: float) -> tuple[float, float, float] | None:
        """(x, y, height above ground) at t; None on the ground (before the launch, after the landing)."""
        if t < self.t_launch or t > self.t_land:
            return None
        if t < self.t_top or not self.legs:
            tau = t - self.t_launch
            if tau < inp.arm_to_air_s:
                return self.pad[0], self.pad[1], inp.handoff_m * tau / max(inp.arm_to_air_s, 1e-9)
            z = inp.handoff_m + fm.leg_pos(self.z_out - inp.handoff_m, inp.climb_mps, inp.a_max_mps2,
                                           tau - inp.arm_to_air_s)
            return self.pad[0], self.pad[1], min(self.z_out, z)
        for lg in self.legs:
            if t <= lg.t1:
                return _leg_at(lg, t, inp.a_max_mps2)
        return None

    def leg_at(self, t: float) -> Leg | None:
        for lg in self.legs:
            if lg.t0 <= t <= lg.t1:
                return lg
        return None

    def as_dict(self) -> dict:
        return {"sysid": self.sysid, "role": self.role, "t_launch": round(self.t_launch, 1),
                "t_land": round(self.t_land, 1), "sortie_s": round(self.t_land - self.t_launch, 1),
                "spot": [round(c, 1) for c in self.spot]}


@dataclass
class Plan:
    inp: Inputs
    fr: Frame
    tracks: dict[int, Track]
    meta: dict = field(default_factory=dict)

    def track(self, sysid: int) -> Track | None:
        return self.tracks.get(sysid)

    def summary(self) -> dict:
        return {**self.meta, "tracks": [tr.as_dict() for tr in sorted(self.tracks.values(), key=lambda r: r.t_launch)]}


# ------------------------------------------------------------------ the shape
@dataclass(frozen=True)
class Shape:
    k: int                     # spine relays
    n: int                     # crossbar searchers
    spine_u: tuple[float, ...] # relay k at u = spine_u[k-1] on the spine's line
    c: float                   # crossbar spacing
    w_root: float              # the root's offset from the spine's line
    u_lo: float                # the crossbar sweeps u_lo .. u_hi
    u_hi: float
    cover: float               # share of the area under the connected union (analyser)


def _root_reach(inp: Inputs) -> float:
    """How far along u the root may be from a relay and stay in range (the root is `w_root` to the side)."""
    w_root = inp.sep + inp.buffer_m
    return math.sqrt(max(inp.reach ** 2 - w_root ** 2, 0.0))


def _shape(inp: Inputs, fr: Frame, k: int, n: int) -> Shape | None:
    hop, w_root = inp.hop, inp.sep + inp.buffer_m
    c = min(inp.lane, hop)
    if c < inp.sep or hop < inp.sep or n < 1 or k < 1:
        return None
    if math.hypot(hop / 2.0, w_root) > inp.reach:                 # the root out of range between two relays
        return None
    pads_uw = [fr.uw(*p) for _s, p in inp.pads]
    spine = []
    for i in range(1, k + 1):
        u = i * hop
        if u > fr.u_b:
            break
        # clear of every pad by one separation plus a buffer (launches climb there; the conveyor's gate stands 31 m off)
        if any(math.dist((u, fr.w_s), (pu, pw)) < inp.sep + inp.buffer_m for pu, pw in pads_uw):
            return None
        spine.append(u)
    if len(spine) < k:
        return None                                               # a relay beyond the area's far edge is wasted
    reach = _root_reach(inp)
    u_lo = fr.u_a + inp.foot_along_m / 2.0
    u_hi = min(fr.u_b - inp.foot_along_m / 2.0, spine[-1] + reach)
    if u_hi <= u_lo:                                              # the crossbar never in range of the area
        return None
    side_n, side_s = fr.w_hi - fr.w_s, fr.w_s - fr.w_lo
    span = w_root + (n - 1) * c
    # every searcher must be inside the area across (no searcher beyond the area's edge)
    if span > max(side_n, side_s) - 1.0:
        return None
    half = inp.foot_across_m / 2.0
    covered_w = min(side_n, span + half) + min(side_s, span + half)
    covered_u = min(u_hi + inp.foot_along_m / 2.0, fr.u_b) - fr.u_a
    cover = max(covered_u, 0.0) / (fr.u_b - fr.u_a) * covered_w / (fr.w_hi - fr.w_lo)
    return Shape(k, n, tuple(spine), c, w_root, u_lo, u_hi, cover)


def _shapes(inp: Inputs, fr: Frame, drones: int) -> list[Shape]:
    """Every (spine, crossbar) split of `drones`, the one whose connected union covers most first, then fewer drones."""
    out = []
    for k in range(1, drones):
        for n in range(1, drones - k + 1):
            sh = _shape(inp, fr, k, n)
            if sh is not None:
                out.append(sh)
    out.sort(key=lambda s: (-round(s.cover, 4), s.k + s.n, -s.k))
    return out


# ------------------------------------------------------------------ the crossbar's loop
@dataclass(frozen=True)
class Loop:
    """The crossbar's motion as a function of time. The crossbar is a rigid row: searcher j sits at w = w_s + o0 + j c,
    where o0 (the row's lowest offset from the spine's line) is `w_root` on the +1 side (searcher 0 is the root) and
    -w_root - (n-1) c on the -1 side (searcher n-1 is the root); a flip translates the row from one to the other one
    layer up, so no two searchers pass each other. The final cycle starts at `t_final` (the last site has appeared) at
    u_lo on the +1 side: out to u_hi, flip, back to u_lo on the -1 side (`t_end`), flip. Before it the loop runs back
    to `t_form`, at whatever phase that is."""
    sh: Shape
    t_form: float
    t_final: float
    sweep_s: float
    flip_s: float
    climb_s: float
    slide_s: float
    v: float
    vmax: float
    a: float

    @property
    def cycle_s(self) -> float:
        return 2.0 * (self.sweep_s + self.flip_s)

    @property
    def t_end(self) -> float:
        return self.t_final + 2.0 * self.sweep_s + self.flip_s

    @property
    def o_plus(self) -> float:
        return self.sh.w_root

    @property
    def o_minus(self) -> float:
        return -self.sh.w_root - (self.sh.n - 1) * self.sh.c

    @property
    def u_form(self) -> float:
        """Where the crossbar forms: before the final cycle it forms on the -1 side and sweeps in to u_lo, arriving
        one flip before the final cycle (at u_hi if it forms a whole half cycle early)."""
        lead = self.t_loop0 - self.flip_s - self.t_form
        if lead <= 0.0:
            return self.sh.u_lo
        d = self.sh.u_hi - self.sh.u_lo
        lo, hi = 0.0, d
        for _ in range(60):                                       # the leg whose rest-to-rest time is `lead`
            mid = (lo + hi) / 2.0
            if fm.leg_time(mid, self.v, self.a) < lead:
                lo = mid
            else:
                hi = mid
        return self.sh.u_lo + lo

    @property
    def form_side(self) -> float:
        return 1.0 if self.t_form >= self.t_loop0 - 1e-6 else -1.0

    def state(self, t: float) -> tuple[float, float, float, str]:
        """(u, o0, level 0..1 between L0 and L1, phase) at t."""
        sh = self.sh
        d = sh.u_hi - sh.u_lo
        if t < self.t_loop0 - 1e-9 and self.t_form < self.t_loop0 - 1e-9:      # the lead-in before the loop
            t_in = self.t_loop0 - self.flip_s
            if t < t_in:
                uf = self.u_form
                return uf - fm.leg_pos(uf - sh.u_lo, self.v, self.a, max(t - self.t_form, 0.0)), self.o_minus, 0.0, \
                    "sweep"
            o, lvl = self._flip(t - t_in, self.o_minus, self.o_plus)
            return sh.u_lo, o, lvl, "flip"
        tau = (t - self.t_final) % self.cycle_s
        if tau < self.sweep_s:
            return sh.u_lo + fm.leg_pos(d, self.v, self.a, tau), self.o_plus, 0.0, "sweep"
        tau -= self.sweep_s
        if tau < self.flip_s:
            o, lvl = self._flip(tau, self.o_plus, self.o_minus)
            return sh.u_hi, o, lvl, "flip"
        tau -= self.flip_s
        if tau < self.sweep_s:
            return sh.u_hi - fm.leg_pos(d, self.v, self.a, tau), self.o_minus, 0.0, "sweep"
        tau -= self.sweep_s
        o, lvl = self._flip(tau, self.o_minus, self.o_plus)
        return sh.u_lo, o, lvl, "flip"

    def _flip(self, tau: float, o_from: float, o_to: float) -> tuple[float, float]:
        """Climb one layer, slide across the spine, come down: (o0, level)."""
        if tau < self.climb_s:
            return o_from, fm.leg_pos(1.0, self.vz_up, self.az, tau)
        tau -= self.climb_s
        if tau < self.slide_s:
            dd = abs(o_to - o_from)
            k = fm.leg_pos(dd, self.vmax, self.a, tau) / max(dd, 1e-9)
            return o_from + k * (o_to - o_from), 1.0
        tau -= self.slide_s
        return o_to, 1.0 - fm.leg_pos(1.0, self.vz_down, self.az, tau)

    # vertical speeds in layers per second (the leg helpers take a unit leg)
    vz_up: float = 0.1
    vz_down: float = 0.1
    az: float = 0.1
    m_cycles: int = 0          # whole cycles flown before the final one

    @property
    def t_loop0(self) -> float:
        """The periodic loop starts here (at u_lo on the +1 side); the lead-in, if any, comes before it."""
        return self.t_final - self.m_cycles * self.cycle_s


def make_loop(inp: Inputs, sh: Shape, t_form: float, m_cycles: int = 0) -> Loop:
    d = sh.u_hi - sh.u_lo
    sweep = fm.leg_time(d, inp.search_speed_mps, inp.a_max_mps2)
    gap = inp.layer_gap
    climb = fm.leg_time(gap, inp.climb_mps, inp.a_max_mps2)
    down = fm.leg_time(gap, inp.descent_mps, inp.a_max_mps2)
    slide = fm.leg_time(2.0 * sh.w_root + (sh.n - 1) * sh.c, inp.v_max_mps, inp.a_max_mps2)
    # a unit leg at speed v / gap with acceleration a / gap takes the same time as the real one
    return Loop(sh, t_form, inp.t_last_site_s, sweep, climb + slide + down, climb, slide, inp.search_speed_mps,
                inp.v_max_mps, inp.a_max_mps2, vz_up=inp.climb_mps / gap, vz_down=inp.descent_mps / gap, az=inp.a_max_mps2 / gap,
                m_cycles=m_cycles)


def bar_pos(inp: Inputs, fr: Frame, lp: Loop, j: int, t: float) -> tuple[float, float, float]:
    """Searcher j of the crossbar at t (world x, y, height above ground)."""
    u, o0, lvl, _ph = lp.state(t)
    x, y = fr.xy(u, fr.w_s + o0 + j * lp.sh.c)
    return x, y, inp.search_agl_m + lvl * inp.layer_gap


# ------------------------------------------------------------------ the plan
def _spots(inp: Inputs, fr: Frame, spine_u: tuple[float, ...]) -> list[tuple[float, float]]:
    """Landing spots on open ground between the apron and the area (`land_out.candidate_spots`' rule: at least one
    separation outside the area, two from every pad and the GCS), one layer gap apart, clear of every spine relay by
    one layer gap. World (x, y)."""
    gap, sep = inp.layer_gap, inp.sep
    pads_uw = [fr.uw(*p) for _s, p in inp.pads]
    fx0, fx1, fy0, fy1 = inp.fence
    u_top = fr.u_a - sep
    u_bot = max(pu for pu, _pw in pads_uw) + 2.0 * sep
    out = []
    u = u_top
    while u >= u_bot - 1e-9:
        w = fr.w_lo + sep
        while w <= fr.w_hi - sep + 1e-9:
            x, y = fr.xy(u, w)
            ok = (fx0 + sep <= x <= fx1 - sep and fy0 + sep <= y <= fy1 - sep
                  and all(math.dist((u, w), q) >= 2.0 * sep for q in pads_uw)
                  and math.dist((u, w), (0.0, fr.w_s)) >= 2.0 * sep
                  and all(math.dist((u, w), (su, fr.w_s)) >= gap for su in spine_u))
            if ok:
                out.append((x, y))
            w += gap
        u -= gap
    return out


def _out_time(inp: Inputs, pad, z_out: float, station) -> float:
    """Launch command -> on the station (x, y, h): take-off, climb to the out layer, over, down."""
    t = inp.arm_to_air_s + fm.leg_time(z_out - inp.handoff_m, inp.climb_mps, inp.a_max_mps2)
    t += fm.leg_time(math.dist(pad, station[:2]), inp.v_max_mps, inp.a_max_mps2)
    return t + fm.leg_time(z_out - station[2], inp.descent_mps, inp.a_max_mps2)


def _home_time(inp: Inputs, start, z_home: float, spot, lane: float | None = None, fr: Frame | None = None) -> float:
    """Station -> on the ground at its spot: up to the home layer, (a relay: sideways to its lane), along, down."""
    t = fm.leg_time(z_home - start[2], inp.climb_mps, inp.a_max_mps2)
    p = start[:2]
    if lane is not None and fr is not None:
        u, w = fr.uw(*p)
        q = fr.xy(u, lane)
        t += fm.leg_time(abs(lane - w), inp.v_max_mps, inp.a_max_mps2)
        p = q
    t += fm.leg_time(math.dist(p, spot), inp.v_max_mps, inp.a_max_mps2)
    return t + fm.leg_time(z_home, inp.descent_mps, inp.a_max_mps2)


def _bar_legs(inp: Inputs, fr: Frame, lp: Loop, j: int, b: _Builder) -> None:
    """Searcher j's legs from `lp.t_form` (a sweep's start) to `lp.t_end`, phase by phase, timed as `Loop.state`."""
    sh = lp.sh
    if lp.t_form < lp.t_loop0 - 1e-6:                                        # the lead-in: in to u_lo, flip to +1
        x, y = fr.xy(sh.u_lo, fr.w_s + lp.o_minus + j * sh.c)
        b.go((x, y, inp.search_agl_m), inp.search_speed_mps, "sweep")
        b.hold_until(lp.t_loop0 - lp.flip_s)
        here = b.cur
        b.go((here[0], here[1], inp.search_agl_m + inp.layer_gap), inp.climb_mps, "flip")
        x, y = fr.xy(sh.u_lo, fr.w_s + lp.o_plus + j * sh.c)
        b.go((x, y, inp.search_agl_m + inp.layer_gap), inp.v_max_mps, "flip")
        b.go((x, y, inp.search_agl_m), inp.descent_mps, "flip")
        b.hold_until(lp.t_loop0)
    while b.t < lp.t_end - 1e-3:
        tau = (b.t - lp.t_final) % lp.cycle_s
        if abs(tau - lp.cycle_s) < 1e-3:
            tau = 0.0
        on_plus = tau < lp.sweep_s + lp.flip_s - 1e-3
        t_before = b.t
        if abs(tau) < 1e-3 or abs(tau - (lp.sweep_s + lp.flip_s)) < 1e-3:      # a sweep starts
            u_to = sh.u_hi if on_plus else sh.u_lo
            o = lp.o_plus if on_plus else lp.o_minus
            x, y = fr.xy(u_to, fr.w_s + o + j * sh.c)
            b.go((x, y, inp.search_agl_m), inp.search_speed_mps, "sweep")
        else:                                                               # a flip starts
            o_to = lp.o_minus if on_plus else lp.o_plus
            here = b.cur
            b.go((here[0], here[1], inp.search_agl_m + inp.layer_gap), inp.climb_mps, "flip")
            u = sh.u_hi if on_plus else sh.u_lo
            x, y = fr.xy(u, fr.w_s + o_to + j * sh.c)
            b.go((x, y, inp.search_agl_m + inp.layer_gap), inp.v_max_mps, "flip")
            b.go((x, y, inp.search_agl_m), inp.descent_mps, "flip")
        if b.t <= t_before + 1e-6:
            raise RuntimeError("spine: the crossbar's legs do not advance")


def _needs(inp: Inputs, lp: Loop) -> list[tuple[float, float]]:
    """For each spine relay (1..k): the first and last time the crossbar needs it. Relay i is needed while the
    crossbar is beyond what relay i-1 (the GCS for i = 1) reaches: u > u_(i-1) + the root's reach."""
    sh = lp.sh
    reach = _root_reach(inp)
    ts = np.arange(lp.t_form, lp.t_end + 1e-9, 1.0)
    us = np.array([lp.state(float(t))[0] for t in ts])
    out = []
    prev = [0.0] + list(sh.spine_u[:-1])
    for i in range(sh.k):
        hit = ts[us > prev[i] + reach]
        out.append((float(hit[0]), float(hit[-1])) if len(hit) else (math.inf, -math.inf))
    return out


def _schedule(inp: Inputs, order: list[int], latest: dict[int, float], earliest: dict[int, float]) -> dict | None:
    """Launch times in `order`, one apron take-off cycle apart (between the run's first launch and the next, two:
    ArduCopter's first arming takes 15-20 s against 9 s, `vehicle.takeoff` comment), each as late as its station allows;
    None if a drone would then have to launch before its battery allows it (or before 0)."""
    cyc = inp.takeoff_cycle_s
    out, t_next = {}, math.inf
    for idx in range(len(order) - 1, -1, -1):
        sid = order[idx]
        gap = 2.0 * cyc if idx == 0 else cyc
        t = min(latest[sid], t_next - gap) if idx < len(order) - 1 else latest[sid]
        out[sid] = t
        t_next = t
    if any(t < max(earliest[sid], 0.0) - 1e-6 for sid, t in out.items()):
        return None
    return out


def _build(inp: Inputs, fr: Frame, sh: Shape, t_form: float, sysids: list[int],
           near_first: bool = True, by_need: bool = True, m_cycles: int = 0,
           limit: float | None = None) -> Plan | None:
    lp = make_loop(inp, sh, t_form, m_cycles)
    z0, z2 = inp.search_agl_m, inp.search_agl_m + 2.0 * inp.layer_gap
    limit = inp.t_max_s - inp.landing_reserve_s if limit is None else limit
    needs = _needs(inp, lp)
    if any(not math.isfinite(a) for a, _b in needs):
        return None                                               # a relay the crossbar never uses
    rel = range(sh.k) if near_first else range(sh.k - 1, -1, -1)
    roles = [("relay", i) for i in rel] + [("sweep", j) for j in range(sh.n - 1, -1, -1)]
    if len(roles) > len(sysids):
        return None
    pads = dict(inp.pads)
    # stations and need windows
    station, need_from, need_to = {}, {}, {}
    for kind, i in roles:
        if kind == "relay":
            x, y = fr.xy(sh.spine_u[i], fr.w_s)
            station[(kind, i)] = (x, y, z0)
            # every relay stays until the crossbar's last sweep ends and all leave together: on one line, one hop
            # apart, flying the same profile, they keep their spacing home (staggered, a relay climbing out met the
            # one beyond it passing over on its way home)
            need_from[(kind, i)], need_to[(kind, i)] = needs[i][0] - ARRIVE_MARGIN_S, lp.t_end
        else:
            station[(kind, i)] = bar_pos(inp, fr, lp, i, t_form)
            need_from[(kind, i)], need_to[(kind, i)] = t_form - ARRIVE_MARGIN_S, lp.t_end
    # who flies what: the drones in sysid order take the roles in launch order (relays far to near, then the crossbar
    # outermost first); the apron's pads are all within a few metres, so the choice moves nothing that matters
    who = {roles[m]: sysids[m] for m in range(len(roles))}
    # Home (all leave together when the crossbar's last sweep ends). Each drone flies home on a lane of its own, one
    # layer up (L1: the crossbar's flip layer, free then), and lands at the lane's end on open ground one separation
    # short of the area. The crossbar ends on the -1 side: each searcher climbs and flies straight back along its own
    # row. The relays slide sideways at L1 to lanes one layer gap apart on the +1 side, the nearest relay on the
    # innermost lane, then fly back along them: a relay's slide never reaches the lane of a relay beyond it, and no lane
    # passes another's landing spot.
    pads_uw = [fr.uw(*q) for _s, q in inp.pads]
    u_c = fr.u_a - inp.sep
    if u_c < max(pu for pu, _pw in pads_uw) + 2.0 * inp.sep:
        return None                                               # no open ground between the apron and the area
    spot_of, end_at = {}, {}
    gap = inp.layer_gap
    lane_of = {}
    for r in roles:
        if r[0] == "relay":
            lane = fr.w_s + gap * (r[1] + 1) if fr.w_hi - fr.w_s >= gap * sh.k else fr.w_s - gap * (r[1] + 1)
            lane_of[r] = lane
            end_at[r] = station[r]
        else:
            ex = bar_pos(inp, fr, lp, r[1], lp.t_end)
            end_at[r] = ex
            lane_of[r] = fr.uw(*ex[:2])[1]
        spot_of[r] = fr.xy(u_c, lane_of[r])
        if math.dist((u_c, lane_of[r]), (0.0, fr.w_s)) < 2.0 * inp.sep or \
                any(math.dist((u_c, lane_of[r]), q) < 2.0 * inp.sep for q in pads_uw):
            return None
    z1 = inp.search_agl_m + inp.layer_gap
    latest, earliest = {}, {}
    for r in roles:
        p = pads[who[r]]
        latest[who[r]] = need_from[r] - _out_time(inp, p, z2, station[r])
        earliest[who[r]] = need_to[r] + _home_time(inp, end_at[r], z1, spot_of[r], lane_of[r] if r[0] == "relay"
                                                   else None, fr) - limit
    order = [who[r] for r in roles]
    if by_need:
        # launch in the order each drone is needed (the latest launch first last): packed back from the needs, every
        # sortie is as short as it can be (a far relay is needed only when the crossbar reaches it)
        order.sort(key=lambda sid: latest[sid])
    launch = _schedule(inp, order, latest, earliest)
    if launch is None:
        return None
    tracks = {}
    for r in roles:
        sid = who[r]
        p = pads[sid]
        t0 = launch[sid]
        t_top = t0 + inp.arm_to_air_s + fm.leg_time(z2 - inp.handoff_m, inp.climb_mps, inp.a_max_mps2)
        b = _Builder(inp, (p[0], p[1], z2), t_top)
        st = station[r]
        b.go((st[0], st[1], z2), inp.v_max_mps)
        b.go(st, inp.descent_mps)
        if r[0] == "relay":
            b.hold_until(need_to[r])
        else:
            b.hold_until(t_form)
            _bar_legs(inp, fr, lp, r[1], b)
        ex = b.cur
        sp = spot_of[r]
        b.go((ex[0], ex[1], z1), inp.climb_mps)
        if r[0] == "relay":
            ux, _w = fr.uw(ex[0], ex[1])
            lx, ly = fr.xy(ux, lane_of[r])
            b.go((lx, ly, z1), inp.v_max_mps)
        b.go((sp[0], sp[1], z1), inp.v_max_mps)
        b.go((sp[0], sp[1], 0.0), inp.descent_mps, "down")
        role = f"spine {r[1] + 1}" if r[0] == "relay" else f"bar {r[1] + 1}"
        tracks[sid] = Track(sid, p, role, r[0], t0, z2, t_top, tuple(b.out), sp)
    meta = {"k": sh.k, "n": sh.n, "spine_hop_m": round(inp.hop, 1), "bar_spacing_m": round(sh.c, 1),
            "u_hi_m": round(sh.u_hi, 1), "cover": round(sh.cover, 4), "cycle_s": round(lp.cycle_s, 1),
            "t_form": round(t_form, 1), "t_final": round(lp.t_final, 1), "t_end_bar": round(lp.t_end, 1),
            "first_launch": round(min(launch.values()), 1), "last_launch": round(max(launch.values()), 1),
            "spares": [s for s in sysids if s not in who.values()]}
    return Plan(inp, fr, tracks, meta)


def positions(plan: Plan, ts: np.ndarray) -> tuple[list[int], np.ndarray]:
    """Every track's (x, y, h) at the times `ts`; NaN where the drone is on the ground."""
    ids = sorted(plan.tracks)
    out = np.full((len(ts), len(ids), 3), np.nan)
    for c, sid in enumerate(ids):
        tr = plan.tracks[sid]
        for r, t in enumerate(ts):
            p = tr.pos(plan.inp, float(t))
            if p is not None:
                out[r, c] = p
    return ids, out


def energy_s(inp: Inputs, tr: Track, dt: float = CHECK_DT_S) -> float:
    """The energy a track draws, in seconds of hover (the battery holds T_MAX_BATTERY of them, `Battery.full`): the
    power model's draw (`RotorPowerModel.power`, never below hover) at the track's own speeds, sampled every dt."""
    if inp.power is None:
        return tr.t_land - tr.t_launch
    ts = np.arange(tr.t_launch, tr.t_land + dt, dt)
    P = np.array([tr.pos(inp, float(t)) or (tr.spot[0], tr.spot[1], 0.0) for t in ts])
    V = np.diff(P, axis=0) / dt
    hov = inp.power.hover
    return float(sum(inp.power.power(float(math.hypot(v[0], v[1])), float(v[2])) / hov for v in V) * dt)


def check(plan: Plan, dt: float = CHECK_DT_S) -> dict:
    """The schedule's own proof: closest airborne pair (both above 1 m), sortie lengths, fence, and the share of the
    crossbar's airborne time with a radio route to the GCS (links up to R_COMM, the GCS mast at the ground)."""
    inp = plan.inp
    t_lo = min(tr.t_launch for tr in plan.tracks.values())
    t_hi = max(tr.t_land for tr in plan.tracks.values())
    ts = np.arange(t_lo, t_hi + dt, dt)
    ids, P = positions(plan, ts)
    air = P[:, :, 2] > 1.0
    worst, worst_at = math.inf, None
    bad = 0
    for r in range(len(ts)):
        idx = np.nonzero(air[r])[0]
        if len(idx) < 2:
            continue
        Q = P[r, idx]
        D = np.linalg.norm(Q[:, None, :] - Q[None, :, :], axis=2)
        np.fill_diagonal(D, np.inf)
        m = float(D.min())
        if m < inp.sep - 1e-6:
            bad += 1
        if m < worst:
            a, b = np.unravel_index(int(np.argmin(D)), D.shape)
            worst, worst_at = m, (float(ts[r]), ids[idx[a]], ids[idx[b]])
    fx0, fx1, fy0, fy1 = inp.fence
    xs, ys = P[:, :, 0][air], P[:, :, 1][air]
    fence = float(min((xs - fx0).min(), (fx1 - xs).min(), (ys - fy0).min(), (fy1 - ys).min())) if len(xs) else math.inf
    sortie = max(tr.t_land - tr.t_launch for tr in plan.tracks.values())
    energy = max(energy_s(inp, tr, dt) for tr in plan.tracks.values())
    # connectivity of the crossbar, on the schedule
    g = np.array([inp.gcs_xy[0], inp.gcs_xy[1], 0.0])
    bar = [c for c, sid in enumerate(ids) if plan.tracks[sid].kind == "sweep"]
    conn = tot = air_c = air_t = 0
    for r in range(0, len(ts), max(1, int(round(2.0 / dt)))):
        idx = np.nonzero(air[r])[0]
        if not len(idx):
            continue
        Q = np.vstack([g, P[r, idx]])
        D = np.linalg.norm(Q[:, None, :] - Q[None, :, :], axis=2) <= inp.r_comm_m
        seen = {0}
        stack = [0]
        while stack:
            a = stack.pop()
            for b in np.nonzero(D[a])[0]:
                if b not in seen:
                    seen.add(int(b))
                    stack.append(int(b))
        air_t += len(idx)
        air_c += sum(1 for q in range(1, len(idx) + 1) if q in seen)
        for q, c in enumerate(idx, start=1):
            if c in bar:
                lg = plan.tracks[ids[c]].leg_at(float(ts[r]))
                if lg is None or lg.kind != "sweep":
                    continue
                tot += 1
                conn += q in seen
    return {"min_pair_m": round(worst, 2), "min_pair_at": worst_at, "samples_below_sep": bad,
            "longest_sortie_s": round(sortie, 1), "sortie_limit_s": round(inp.t_max_s - inp.landing_reserve_s, 1),
            "most_energy_hover_s": round(energy, 1), "air_connected": round(air_c / air_t, 4) if air_t else None,
            "fence_margin_m": round(fence, 2), "bar_connected": round(conn / tot, 4) if tot else None}


ORDERS = ((True, False), (True, True), (False, True), (False, False))   # launch orders tried: (relays nearest first,
#   then by the time each drone is needed); of those that pass, the one connected longest on the schedule is kept


def _fit_energy(inp: Inputs, fr: Frame, sh: Shape, t_form: float, sysids, near_first: bool, by_need: bool, m: int):
    """`_build` with the sortie limit cut until every track's energy (`energy_s`) fits the battery less the landing
    reserve; the plan, its check, or (None, None, why)."""
    e_lim = inp.t_max_s - inp.landing_reserve_s - ENERGY_MARGIN_S
    limit = e_lim
    for _ in range(4):
        p = _build(inp, fr, sh, t_form, sysids, near_first, by_need, m, limit)
        if p is None:
            return None, None, "no launch order fits the battery"
        ck = check(p)
        if ck["samples_below_sep"] or ck["fence_margin_m"] < 0:
            return None, None, f"check failed {ck}"
        over = ck["most_energy_hover_s"] - e_lim
        if over <= 0.0 and ck["longest_sortie_s"] <= e_lim + 1e-6:
            return p, ck, ""
        limit -= max(over, 0.0) + 1.0
    return None, None, "energy over the battery"


def plan(inp: Inputs, max_shapes: int = 12) -> tuple[Plan | None, str]:
    """The plan whose connected union covers most and that passes `check`, or (None, reason)."""
    fr = frame(inp)
    if fr is None:
        return None, "the GCS is inside the area"
    sysids = [s for s, _p in inp.pads]
    drones = len(sysids) - inp.spares
    reason = "no shape"
    for sh in _shapes(inp, fr, drones)[:max_shapes]:
        lp0 = make_loop(inp, sh, inp.t_last_site_s)
        half = lp0.sweep_s + lp0.flip_s
        # the earliest formation that fits first: m whole cycles before the final one, after a lead-in of up to half a
        # cycle (forming on the -1 side and sweeping in to u_lo), or forming at the loop's start (u_lo, +1 side)
        cands = []
        for m in range(int(inp.t_last_site_s // lp0.cycle_s), -1, -1):
            t0 = inp.t_last_site_s - m * lp0.cycle_s
            cands += [(m, t0 - half + i * FORM_STEP_S) for i in range(int(half // FORM_STEP_S) + 1)
                      if t0 - half + i * FORM_STEP_S <= t0 - lp0.flip_s]
            cands.append((m, t0))
        for m, t_form in cands:
            if t_form < 0.0:
                continue
            best = None
            for near_first, by_need in ORDERS:
                p, ck, why = _fit_energy(inp, fr, sh, t_form, sysids, near_first, by_need, m)
                if p is None:
                    reason = f"k {sh.k} n {sh.n} form {t_form:.0f}: {why}"
                    continue
                p.meta.update(ck, near_first=near_first, by_need=by_need, cycles_before_final=m)
                if best is None or ck["air_connected"] > best.meta["air_connected"] + 1e-6:
                    best = p
            if best is not None:
                return best, ""
    return None, reason


def plan_from_scenario(sc, manifest, r_comm_m: float, r_safe_m: float, t_max_s: float, fence):
    return plan(inputs_from_scenario(sc, manifest, r_comm_m, r_safe_m, t_max_s, fence))


# ------------------------------------------------------------------ the driver (run by each drone)
def fly(ag, t: float, own, pos, beacons, connected: bool):
    """Fly this drone's track on the clock, led by the airframe's dead time as on the conveyor; every command through
    the safety layer on what it hears. On its pad before its launch; on its spot after its landing (it stays)."""
    import numpy as np_
    pl: Plan = ag.spine
    tr = pl.track(ag.sysid)
    ag._service_reports(t, connected)
    if tr is None or ag.switched_off:                    # a spare, or switched off: on its pad
        if own.on_ground:
            ag._telemetry(t, own)
            return None
    inp = pl.inp
    if own.on_ground:
        if ag.state in ("LANDING_OUT", "LANDED_OUT") or (tr is not None and t > tr.t_land):
            if ag.state != "LANDED_OUT":
                ag._go("LANDED_OUT", t, "touchdown_out")
                ag.events.append({"t": t, "ev": "spine_landed", "drone": ag.name,
                                  "xy": [round(float(pos[0]), 1), round(float(pos[1]), 1)]})
            ag._telemetry(t, own)
            return None
        if t < tr.t_launch:
            ag._telemetry(t, own)
            return None
        if ag.state != "TAKEOFF":
            ag._go("TAKEOFF", t, "spine_launch")
            ag.events.append({"t": t, "ev": "spine_launch", "drone": ag.name, "role": tr.role})
    elif ag.state == "TAKEOFF" and float(pos[2]) - float(ag.home[2]) >= inp.handoff_m - ag.HANDOFF_TOL_M:
        ag._go("ENROUTE", t, "airborne")
    if tr is None:                                       # airborne with no track (cannot happen): hold where it is
        return ag.safety.filter(t, ag.sysid, pos, np_.zeros(3), beacons, -1e9, v_now=own.vel, v_cap=ag.cfg.v_max)
    z0 = float(ag.home[2])
    lead = ag.cfg.response_delay
    dest = tr.spot
    p = tr.pos(inp, t + lead) or (dest[0], dest[1], 0.0)
    nx = tr.pos(inp, t + lead + 0.5) or (dest[0], dest[1], 0.0)
    lg = tr.leg_at(t + lead)
    down = t + lead >= tr.t_desc
    if down and ag.state not in ("LANDING_OUT",):
        ag._go("LANDING_OUT", t, "spine_home")
    elif not down and ag.state != "TAKEOFF":
        want = "WORKING" if lg is not None and lg.kind in ("sweep", "flip", "hold") and t >= tr.t_top else "ENROUTE"
        if lg is not None and lg.kind == "hold" and tr.kind == "relay":
            want = "WORKING"
        if want != ag.state:
            ag._go(want, t, "clock")
    from .tasks import Task
    if ag.state == "WORKING":
        if ag.task is None or ag.task.kind != tr.kind:
            ag.task = Task(tr.kind, f"spine:{tr.role}", (p[0], p[1]))
    elif ag.task is not None:
        ag.task = None
    ag.conv_slot = ("spine", tr.role, tr.kind)
    target = np_.array([p[0], p[1], z0 + p[2]])
    ff = (np_.array(nx) - np_.array(p)) / 0.5
    pred = pos + np_.asarray(own.vel, float) * lead
    v_des = ff + ag.CONV_GAIN * (target - pred)
    hs = float(np_.hypot(v_des[0], v_des[1]))
    if hs > ag.cfg.v_max:
        v_des[:2] *= ag.cfg.v_max / hs
    on_final = down and math.dist(pos[:2], dest) < 1.0
    if on_final:
        h = float(pos[2]) - ag._ground(pos[0], pos[1])
        v_des[2] = -min(ag.cfg.descent_max, max(0.3, 0.5 * h))
    v_des[2] = max(-ag.cfg.descent_max, min(ag.cfg.climb_max, v_des[2]))
    landing = ag.state in ("TAKEOFF", "LANDING_OUT")
    floor = -1e9 if landing else ag._floor(pos[0], pos[1], ag._look_r())
    sp = ag.safety.filter(t, ag.sysid, pos, v_des, beacons, floor, landing=landing, on_final=on_final,
                          floor_margin=ag.cfg.clearance, v_now=own.vel, v_cap=ag.cfg.v_max,
                          own_landing=ag.state == "LANDING_OUT",
                          own_endurance_s=own.battery_j / max(ag.power.hover, 1e-6), tag=f"spine_{tr.kind}")
    ag._record(t, own)
    ag._telemetry(t, own)
    return sp
