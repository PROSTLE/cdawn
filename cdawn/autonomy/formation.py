"""Conveyor line: geometry and sizing (docs/00 §4, 07 D60-D63, brief B02). Pure functions.

One ordered chain of slots runs from the GCS to the far side of the search area:

    slot 1            the gate relay: fixed, one hop from the GCS mast, clear of every pad
    slots 2 .. L      the folding arm: relays between the gate and the near end of the search line
    slots L+1 .. N    the search line: across the area, footprints touching, sweeping back and forth

Every slot position is a function of (slot number, mission time, live parameters, manifest
geometry) and of nothing else, so a drone that knows its slot number knows where to be with no
message from anyone. Rotation, repair and re-spacing are all "move one slot outward" (00 §4); this
module only says where the slots are and how many the fleet, the battery and the apron can sustain.

Frame. The line lies along the area axis that points away from the GCS ("u": 0 at the near edge,
growing away from the GCS); it sweeps along the other axis ("w"). For the organisers' world (S1,
S2) u is east and w is north, but nothing here assumes that.

The arm. Its ends move apart and together as the line sweeps, and neighbours must stay between
R_SAFE + buffer and the radio spacing, so the arm cannot simply stretch. It keeps a constant hop
length and folds at one elbow instead (two straight segments, a triangle with the gate-to-line
distance as its third side). `design` checks every pair of slots over a whole sweep and reports a
configuration it cannot hold instead of returning one that breaks a rule (S32).

Nothing here is a result: sizes come out of the stated inputs. Units: metres, seconds.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field, replace

SWEEP_SAMPLES = 96        # sweep positions checked by `design` (a resolution, not a world value)
MEAN_WAIT_FACTOR = 2.0 / 3.0   # mean wait for a uniformly placed site under a back-and-forth sweep, in pass times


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


@dataclass(frozen=True)
class Chain:
    feasible: bool
    reason: str                    # why not, or what limits the line: "", "fleet", "apron", "battery", ...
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
    arm_hop_m: float = 0.0
    arm_side: float = 1.0          # which side of the gate-to-line segment the elbow folds to
    period_s: float = 0.0          # rotation period: one launch and one landing per period
    fleet_needed: int = 0
    covered_fraction: float = 0.0  # share of the area width under the search footprints
    pass_s: float = 0.0
    mean_wait_s: float = 0.0
    time_home_s: float = 0.0
    min_pair_m: float = 0.0        # closest two slots over a whole sweep
    max_hop_m: float = 0.0         # longest hop in the chain over a whole sweep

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


def _xy(ch: Chain, u: float, w: float) -> tuple[float, float]:
    """World (x, y) of the point `u` metres beyond the near edge at sweep coordinate `w`."""
    a = ch.u_near + ch.sign * u
    return (a, w) if ch.axis == 0 else (w, a)


def sweep_w(ch: Chain, inp: ChainInputs, t: float, offset_m: float = 0.0) -> tuple[float, float]:
    """Sweep coordinate of the line and its rate at mission time `t`: a triangle wave between the
    limits at the search speed. `offset_m` shifts the phase (a turn toward an emergency region is a
    new offset, chosen by the caller and shared in beacons)."""
    span = ch.w_hi - ch.w_lo
    if span <= 0.0:
        return ch.w_lo, 0.0
    s = (ch.w_start - ch.w_lo + inp.search_speed_mps * t + offset_m) % (2.0 * span)
    return (ch.w_lo + s, inp.search_speed_mps) if s <= span else (ch.w_lo + 2.0 * span - s, -inp.search_speed_mps)


def _arm_points(ch: Chain, w: float) -> list[tuple[float, float]]:
    """Positions of the arm relays (slots 2 .. n_link) for the line at sweep coordinate `w`."""
    m = ch.arm_hops
    if m <= 1:
        return []
    ax, ay = ch.gate_xy
    px, py = _xy(ch, ch.search_u[0], w)
    dist = math.hypot(px - ax, py - ay)
    k = m // 2                                   # the elbow is a relay, so every hop is exactly arm_hop_m
    a, b = k * ch.arm_hop_m, (m - k) * ch.arm_hop_m
    dist_c = min(max(dist, abs(a - b)), a + b)   # triangle inequality (design() guarantees it over the sweep)
    ux, uy = ((px - ax) / dist, (py - ay) / dist) if dist > 0.0 else (1.0, 0.0)
    cos_a = (a * a + dist_c * dist_c - b * b) / (2.0 * a * dist_c) if dist_c > 0.0 else 1.0
    cos_a = min(max(cos_a, -1.0), 1.0)
    sin_a = math.sqrt(1.0 - cos_a * cos_a)
    ex = ax + a * (cos_a * ux - ch.arm_side * sin_a * uy)
    ey = ay + a * (cos_a * uy + ch.arm_side * sin_a * ux)
    pts = []
    for j in range(1, m):
        if j <= k:
            f = j / k
            pts.append((ax + f * (ex - ax), ay + f * (ey - ay)))
        else:
            f = (j - k) / (m - k)
            pts.append((ex + f * (px - ex), ey + f * (py - ey)))
    return pts


def slots_at(ch: Chain, w: float) -> list[tuple[float, float]]:
    """(x, y) of every slot, slot 1 first, for the line at sweep coordinate `w`."""
    if not ch.feasible:
        return []
    out = [ch.gate_xy] if ch.n_link >= 1 else []
    out += _arm_points(ch, w)
    out += [_xy(ch, u, w) for u in ch.search_u]
    return out


def slot_state(ch: Chain, inp: ChainInputs, slot: int, t: float, offset_m: float = 0.0,
               dt: float = 0.5) -> tuple[tuple[float, float], tuple[float, float]]:
    """Position and velocity (x, y) of slot `slot` (1-based) at mission time `t`. All chain slots
    are on the search layer (`inp.search_agl_m`); velocity is a central difference of the position."""
    def pos(tt: float) -> tuple[float, float]:
        return slots_at(ch, sweep_w(ch, inp, tt, offset_m)[0])[slot - 1]
    p, p0, p1 = pos(t), pos(t - dt), pos(t + dt)
    return p, ((p1[0] - p0[0]) / (2.0 * dt), (p1[1] - p0[1]) / (2.0 * dt))


# ------------------------------------------------------------------ sizing
def _geometry(inp: ChainInputs, n_search: int, n_full: int, spacing: float, edge: float) -> Chain | str:
    axis, sign, u_near, width, gap, w_min, w_max = _frame(inp)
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
    first = lambda w: _xy(base, search_u[0], w)                       # noqa: E731
    ws = [w_lo + (w_hi - w_lo) * i / (SWEEP_SAMPLES - 1) for i in range(SWEEP_SAMPLES)]
    d_gcs = [math.dist(inp.gcs_xy, first(w)) for w in ws]
    if max(d_gcs) <= hop:                                             # the line itself is in range of the mast
        gate, n_link, arm_hops, arm_hop = inp.gcs_xy, 0, 0, 0.0
    else:
        ga = (inp.gcs_xy[0] + sign * hop, inp.gcs_xy[1]) if axis == 0 else (inp.gcs_xy[0], inp.gcs_xy[1] + sign * hop)
        if inp.pads_xy and min(math.dist(ga, p) for p in inp.pads_xy) < sep:
            return "gate relay cannot stand R_SAFE + buffer clear of the pads within the radio spacing"
        d_arm = [math.dist(ga, first(w)) for w in ws]
        arm_hops = max(math.ceil(max(d_arm) / hop), 1)
        arm_hop = max(d_arm) / arm_hops
        if arm_hops == 1 and min(d_arm) < sep:
            return "the first search slot comes closer to the gate relay than R_SAFE + buffer"
        k = arm_hops // 2
        if arm_hops >= 2 and min(d_arm) < abs(arm_hops - 2 * k) * arm_hop:
            return "the arm cannot fold short enough"
        gate, n_link = ga, arm_hops
    ch = replace(base, gate_xy=gate, n_link=n_link, arm_hops=arm_hops, arm_hop_m=arm_hop)
    best = None
    for side in (1.0, -1.0):                                          # fold to the side that keeps slots apart
        cand = replace(ch, arm_side=side)
        min_pair, max_hop = math.inf, 0.0
        for w in ws:
            pts = slots_at(cand, w)
            for i in range(len(pts)):
                for j in range(i + 1, len(pts)):
                    min_pair = min(min_pair, math.dist(pts[i], pts[j]))
            chain_pts = [inp.gcs_xy] + pts
            max_hop = max(max_hop, max(math.dist(chain_pts[i], chain_pts[i + 1]) for i in range(len(chain_pts) - 1)))
        if best is None or min_pair > best[0]:
            best = (min_pair, max_hop, side)
    min_pair, max_hop, side = best
    tol = 1e-6
    if len(search_u) + n_link > 1 and min_pair < sep - tol:
        return f"two slots come within {min_pair:.1f} m, below R_SAFE + buffer"
    if max_hop > hop + tol:
        return f"a hop reaches {max_hop:.1f} m, above the radio spacing"
    return replace(ch, arm_side=side, min_pair_m=min_pair if math.isfinite(min_pair) else 0.0, max_hop_m=max_hop)


def design(inp: ChainInputs) -> Chain:
    """The longest conveyor line these inputs can sustain, or `feasible=False` with the reason."""
    _axis, _sign, _u_near, width, _gap, w_min, w_max = _frame(inp)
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
    for n in range(n_full, 0, -1):
        spacing = spacing_full if n == n_full else min(hop, lane)
        g = _geometry(inp, n, n_full, spacing, edge)
        if isinstance(g, str):
            last_reason = g
            continue
        far = max(math.dist(inp.gcs_xy, _xy(g, g.search_u[-1], w)) for w in (g.w_lo, g.w_hi))
        t_home = far / inp.v_max_mps + sep / inp.climb_max_mps
        usable = inp.t_max_s - inp.takeoff_cycle_s - t_home - inp.landing_budget_s - inp.landing_reserve_s
        if usable <= 0.0:
            last_reason = "battery: no time on station after take-off, flight home and landing"
            continue
        period = usable / g.n_slots
        if period < inp.landing_budget_s + inp.takeoff_cycle_s:
            last_reason = "apron"                                      # one landing and one take-off per period
            continue
        fleet_needed = g.n_slots + math.ceil((t_home + inp.landing_budget_s + inp.swap_s + inp.takeoff_cycle_s) / period)
        if fleet_needed > inp.fleet:
            last_reason = "fleet"
            continue
        covered = min((g.search_u[-1] + inp.footprint_across_m / 2.0) / width, 1.0) if width > 0 else 1.0
        if n == n_full:
            covered = 1.0
        pass_s = (g.w_hi - g.w_lo) / inp.search_speed_mps if inp.search_speed_mps > 0 else math.inf
        return replace(g, reason="" if n == n_full else last_reason, period_s=period, fleet_needed=fleet_needed,
                       covered_fraction=covered, pass_s=pass_s, mean_wait_s=MEAN_WAIT_FACTOR * pass_s,
                       time_home_s=t_home)
    return Chain(False, last_reason, n_search_full=n_full)


def inputs_from_scenario(sc, manifest, r_comm_m: float, r_safe_m: float, t_max_s: float,
                         fleet: int | None = None) -> ChainInputs:
    """Build the inputs from the scenario, the manifest and the live parameters (docs/04)."""
    from ..config.geometry import CameraModel
    cam = CameraModel.from_fov(int(sc.get("sensors.rgb.width_px")), int(sc.get("sensors.rgb.height_px")),
                               sc.num("sensors.rgb.hfov_rad"))
    agl = sc.num("policy.search_agl_m")
    across, along = cam.footprint_m(agl)
    pads = tuple((v.spawn_enu[0], v.spawn_enu[1]) for v in manifest.vehicles)
    return ChainInputs(
        extent=tuple(manifest.extent_enu), gcs_xy=tuple(manifest.gcs_pose_enu[:2]), pads_xy=pads,
        r_comm_m=r_comm_m, r_safe_m=r_safe_m, t_max_s=t_max_s,
        fleet=len(manifest.vehicles) if fleet is None else fleet,
        spacing_fraction=sc.num("policy.relay_spacing_fraction"), buffer_m=sc.num("policy.separation_buffer_m"),
        lane_overlap=sc.num("policy.lane_overlap"), footprint_across_m=across, footprint_along_m=along,
        search_agl_m=agl, search_speed_mps=sc.num("policy.search_speed_mps"),
        v_max_mps=sc.num("vehicle.v_max_mps"), climb_max_mps=sc.num("vehicle.climb_max_mps"),
        swap_s=sc.num("vehicle.battery_swap_s"), landing_budget_s=sc.num("apron.landing_budget_s"),
        takeoff_cycle_s=sc.num("apron.takeoff_cycle_s"), landing_reserve_s=sc.num("policy.landing_reserve_s"))
