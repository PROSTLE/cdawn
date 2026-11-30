"""Safety layer (model M8). Every setpoint that reaches a vehicle is built here — by construction.

`SafeSetpoint` can only be constructed with a private token that only `SafetyLayer.filter` holds;
backends accept nothing else (tests/test_safety.py proves a bypass raises).

Airspace (all derived from the manifest + live R_SAFE + scenario policy, docs/04):
  sep          = R_SAFE + separation_buffer
  bands        search band at z_search(x,y); inbound band = +sep; relay band = +2 sep
  apron        radius covering every pad; the hold ring sits sep outside it; holding slots are
               spaced >= sep on the ring, extra layers stacked sep higher
  geofence     the organisers' shape when set (forest U corridor U apron, 07 D263, `geofence.py`); else the
               search extent (+ turn margin) U corridor from the apron ring to the forest edge
Deconfliction: a conflict (inside `sep` now, or closest point of approach inside it within
`cpa_horizon_s`) against one-hop beacons triggers a sampled reciprocal-velocity-obstacle choice over
all heard neighbours at once, with a right-of-way bias for head-on encounters (07 D36). It replaced a
per-pair lateral push + vertical split that cancelled out with three or more drones.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from .geofence import Fence
from .observations import Beacon

_TOKEN = object()


def stopping_distance(v: float, a_max: float, tau: float = 0.0, delay: float = 0.0) -> float:
    """Distance a vehicle cruising at `v` covers once commanded to stop, for the twin's airframe
    model: the command reaches the autopilot `delay` late (07 D78), then velocity follows it through
    a first-order lag `tau` with its change limited to `a_max` (07 D74). The dead time adds v * delay.
    The lag asks for v / tau of deceleration: above a_max * tau the limit holds until the speed is
    a_max * tau, then the lag decays it exponentially over a_max * tau^2, so the braking distance is
    v^2 / (2 a_max) + a_max tau^2 / 2; below it, v tau. With tau = delay = 0: v^2 / (2 a_max)."""
    if v <= a_max * tau:
        return v * (tau + delay)
    return v * delay + v * v / (2.0 * a_max) + a_max * tau * tau / 2.0


def stop_speed(d: float, a_max: float, tau: float = 0.0, delay: float = 0.0) -> float:
    """The inverse of `stopping_distance`: the fastest speed from which the airframe, told to stop
    now, comes to rest within `d`. Above v = a tau: v delay + v^2 / (2a) + a tau^2 / 2 <= d, so
    v = -a delay + sqrt(a^2 delay^2 + 2 a d - a^2 tau^2), which holds when d > a tau (tau + delay);
    else v = d / (tau + delay). With tau = delay = 0: sqrt(2 a d), the approach the agents used
    before 07 D79, whose gain grows without bound near the target: with a dead time that is a limit
    cycle over the pad (W2.1)."""
    if d <= 0.0:
        return 0.0
    if d > a_max * tau * (tau + delay):
        return -a_max * delay + math.sqrt((a_max * delay) ** 2 + 2.0 * a_max * d - (a_max * tau) ** 2)
    return d / (tau + delay)


def horizon_speed(v_max: float, a_max: float, r_comm: float, r_safe: float, tau: float = 0.0,
                  delay: float = 0.0) -> float:
    """Fastest cruise at which two vehicles that first hear each other at `r_comm`, closing head-on,
    can still stop before `r_safe` (07 D36): 2 stopping_distance(v) <= r_comm - r_safe = D, that is
    v <= stop_speed(D / 2). With tau = delay = 0 that is sqrt(a D): 9.49 m/s at R_COMM 50, R_SAFE 20,
    3 m/s^2. If r_comm <= r_safe no speed is safe by this argument; the cap is then not applied (the
    feasibility analyser reports such a setting)."""
    if r_comm <= r_safe:
        return v_max
    return min(v_max, stop_speed((r_comm - r_safe) / 2.0, a_max, tau, delay))


class SafeSetpoint:
    """Velocity setpoint (ENU m/s) that has passed the safety layer."""

    __slots__ = ("vel", "landing", "t")

    def __init__(self, vel, landing: bool, t: float, _token=None):
        if _token is not _TOKEN:
            raise PermissionError("setpoints must come from SafetyLayer.filter (docs/01 M8)")
        self.vel = np.asarray(vel, float)
        self.landing = landing
        self.t = t


@dataclass
class Airspace:
    extent: tuple[float, float, float, float]
    gcs_xy: tuple[float, float]
    apron_r: float
    sep: float
    turn_margin: float

    fleet: int = 1
    # 07 D263: the organisers' geofence (forest + corridor + apron, `geofence.py`). Set: `in_fence` and `clamp` (the
    # safety layer's fence and the twin's exit count) use it. None: the box `fence_box`, as before
    shape: "Fence | None" = None

    @classmethod
    def derive(cls, manifest, r_safe: float, buffer: float, pad_spacing: float, pad_count: int | None = None,
               shape: "Fence | None" = None) -> "Airspace":
        gx, gy = manifest.gcs_pose_enu[:2]
        apron_r = max(math.dist((gx, gy), v.spawn_enu[:2]) for v in manifest.vehicles) + pad_spacing
        return cls(extent=manifest.extent_enu, gcs_xy=(gx, gy), apron_r=apron_r,
                   sep=r_safe + buffer, turn_margin=buffer,
                   fleet=pad_count or manifest.pad_count or len(manifest.vehicles), shape=shape)

    def copy(self) -> "Airspace":
        """An airspace of one's own (07 D197): each drone and the GCS hold one, so a value one of them sets
        (`sep` after a live R_SAFE change) reaches another only over the radio. The fence cache is not
        carried: it is rebuilt from the copy's own `sep`."""
        return replace(self)

    def max_hold_r(self) -> float:
        """Radius of the outermost hold ring the whole apron capacity could need."""
        return max(math.dist(self.hold_point(k)[:2], self.gcs_xy) for k in range(self.fleet + 1))

    def fence_box(self) -> tuple[float, float, float, float]:
        """Geofence = bounding box of the search area and the apron with all its hold rings
        (the open ground between the GCS and the forest, S1/S2), plus the turn margin."""
        key = (self.sep, self.fleet)
        cache = getattr(self, "_fence_cache", None)
        if cache and cache[0] == key:
            return cache[1]
        box = self._fence_box()
        self._fence_cache = (key, box)
        return box

    def _fence_box(self) -> tuple[float, float, float, float]:
        x0, x1, y0, y1 = self.extent
        r = self.max_hold_r() + self.sep
        m = self.turn_margin
        return (min(x0, self.gcs_xy[0] - r) - m, max(x1, self.gcs_xy[0] + r) + m,
                min(y0, self.gcs_xy[1] - r) - m, max(y1, self.gcs_xy[1] + r) + m)

    @property
    def hold_ring_r(self) -> float:
        return self.apron_r + self.sep

    def hold_point(self, sysid: int) -> tuple[float, float, int]:
        """Holding slot for a vehicle: on semicircles facing AWAY from the search area, so departures
        (toward the area) never cross holders. Ring k has radius hold_ring_r + k*sep and holds
        floor(pi * r_k / sep) slots spaced >= sep. Returns (x, y, ring index); all rings fly at the
        same (lowest) layer, so the inner ring stays in radio range and relays the outer ones."""
        cx = 0.5 * (self.extent[0] + self.extent[1])
        cy = 0.5 * (self.extent[2] + self.extent[3])
        away = math.atan2(self.gcs_xy[1] - cy, self.gcs_xy[0] - cx)
        k, ring = sysid, 0
        while True:
            r = self.hold_ring_r + ring * self.sep
            n = max(1, int(math.pi * r // self.sep))
            if k < n:
                break
            k -= n
            ring += 1
        ang = away + (-0.5 + (k + 0.5) / n) * math.pi
        return self.gcs_xy[0] + r * math.cos(ang), self.gcs_xy[1] + r * math.sin(ang), ring

    def delivery_point(self, sysid: int) -> tuple[float, float]:
        """Where a data mule hands over: a slot on the inner-ring radius on the side FACING the search
        area (07 D27). Hold slots are on the far side and landings cross from there to the pads, so a
        mule waiting here is clear of both; departures pass above on the outbound layer. Inner-ring
        radius because that is the ring in radio range of the mast; slots are `sep` apart and shared
        by sysid modulo the slot count. A mule takes a *free* slot with `free_delivery_slot` (07 D37)."""
        slots = self.delivery_slots()
        return slots[sysid % len(slots)]

    def delivery_slots(self) -> list[tuple[float, float]]:
        cx = 0.5 * (self.extent[0] + self.extent[1])
        cy = 0.5 * (self.extent[2] + self.extent[3])
        toward = math.atan2(cy - self.gcs_xy[1], cx - self.gcs_xy[0])
        r = self.hold_ring_r
        n = max(1, int(math.pi * r // self.sep))
        return [(self.gcs_xy[0] + r * math.cos(a), self.gcs_xy[1] + r * math.sin(a))
                for a in (toward + (-0.5 + (k + 0.5) / n) * math.pi for k in range(n))]

    def free_delivery_slot(self, sysid: int, occupied_xy: list[tuple[float, float]]) -> tuple[float, float]:
        """The own slot if no other airborne drone is within `sep` of it (horizontally), else the free
        slot nearest to it, else the own slot. Sharing a slot by sysid modulo the count stacked two mules
        26 m apart vertically; the upper one was failed by the evaluator and fell onto the lower one
        (1 km, fail1 seed 5, R_COMM 50, 07 D37)."""
        slots = self.delivery_slots()
        own = sysid % len(slots)
        free = [k for k, s in enumerate(slots) if all(math.dist(s, o) >= self.sep for o in occupied_xy)]
        if not free:
            return slots[own]
        n = len(slots)
        return slots[min(free, key=lambda k: (min((k - own) % n, (own - k) % n), k))]

    def in_fence(self, x: float, y: float, inset: float = 0.0) -> bool:
        if self.shape is not None:
            return self.shape.contains(x, y, inset)
        a, b, c, d = self.fence_box()
        return a + inset <= x <= b - inset and c + inset <= y <= d - inset

    def clamp(self, x: float, y: float, inset: float = 0.0) -> tuple[float, float]:
        if self.shape is not None:
            return self.shape.clamp(x, y, inset)
        a, b, c, d = self.fence_box()
        return min(max(x, a + inset), b - inset), min(max(y, c + inset), d - inset)


@dataclass
class SafetyConfig:
    v_max: float
    climb_max: float
    descent_max: float
    horizon_s: float
    a_max: float
    avoid_headings: int          # policy.avoid_headings: directions sampled for traffic avoidance (D36)
    avoid_speed_steps: int       # policy.avoid_speed_steps: speeds sampled per direction, up to v_max
    avoid_right_bias: float      # policy.avoid_right_bias: cost per m/s of leftward deviation (head-on rule)
    response_tau: float = 0.0    # vehicle.response_tau_s: velocity lag of the airframe (07 D74); `from_scenario`
    response_delay: float = 0.0  # vehicle.response_delay_s: command dead time of the airframe (07 D78)

    @classmethod
    def from_scenario(cls, sc) -> "SafetyConfig":
        return cls(sc.num("vehicle.v_max_mps"), sc.num("vehicle.climb_max_mps"), sc.num("vehicle.descent_max_mps"),
                   sc.num("policy.cpa_horizon_s"), sc.num("vehicle.a_max_mps2"), int(sc.num("policy.avoid_headings")),
                   int(sc.num("policy.avoid_speed_steps")), sc.num("policy.avoid_right_bias"),
                   sc.num("vehicle.response_tau_s"), sc.num("vehicle.response_delay_s"))


class SafetyLayer:
    def __init__(self, cfg: SafetyConfig, airspace: Airspace, log: list[dict] | None = None):
        """`log`: the list the layer appends its intervention records to. A backend may pass one list to every
        drone's layer so its records stay in one place, in the order they were made (07 D197); the layer
        only writes to it, and no autonomy code reads it."""
        self.cfg = cfg
        self.air = airspace
        self.interventions: list[dict] = [] if log is None else log

    def filter(self, t: float, sysid: int, pos, v_des, beacons: list[Beacon], floor_z: float,
               landing: bool = False, on_final: bool = False, floor_margin: float | None = None,
               v_now=None, v_cap: float | None = None, own_landing: bool = False,
               own_endurance_s: float = math.inf, tag: str | None = None) -> SafeSetpoint:
        """`floor_margin`: the clearance `floor_z` carries above the highest obstacle near the vehicle
        (floor = obstacle top + margin). Below the floor the ground speed is scaled by
        1 - deficit / margin: full speed at the floor, none at or below the obstacle top, so the
        vehicle only moves sideways once it is higher than everything around it (climb first, then
        go). Without it a vehicle leaving low airspace (the open corridor, a confirm orbit) at full
        speed flew into the forest edge while still climbing (07 D25).

        `on_final`: the vehicle is over its own pad and descending onto it. It has right of way:
        traffic avoidance never lifts it off its final descent or moves it off the pad column (the
        other vehicle yields, as for any landing aircraft). Without this rule two vehicles landing
        on pads closer than `sep` (S47: pads are 6 m apart) pushed the upper one back up until its
        battery was flat (07 D24).

        `v_now`: the vehicle's measured velocity (reciprocal avoidance needs it; v_des if absent).
        `v_cap`: ground-speed limit below v_max, from `horizon_speed` (07 D36).
        `own_landing`: the vehicle is in LANDING (not TAKEOFF): it keeps its path; only a lander with less
        `own_endurance_s` (hover time left) than it, sysid breaking ties, is avoided (D40).
        `tag`: what the vehicle was doing, kept with an intervention (B02 step 6(a): where they happen)."""
        v_lim = self.cfg.v_max if v_cap is None else min(self.cfg.v_max, v_cap)
        p = np.asarray(pos, float)
        v = np.asarray(v_des, float).copy()
        traffic = [] if on_final else [b for b in beacons if not b.on_ground]  # parked: not traffic (S47)
        if own_landing:
            # a landing aircraft has right of way: every other vehicle yields to it (share = 1 for a
            # LANDING neighbour in `_avoid`, at a speed it can stop from, `horizon_speed`), so it keeps its
            # path. Between two landers the one with less hover time left has it (sysid breaks a tie); the
            # other stops or side-steps (07 D40: two landers each waited for the other and hovered until
            # flat; a lander side-stepping round the apron for 40 s ran flat 5 m over its pad; one with 61 s
            # left yielded 30 s to a fuller one that only had the lower sysid, and ran flat)
            mine = (own_endurance_s, sysid)
            traffic = [b for b in traffic if b.state == "LANDING" and (b.endurance_s, b.sysid) < mine]
        if traffic and self._conflict(p, v, traffic):
            v_now = v if v_now is None else np.asarray(v_now, float)
            floor_lim = None if landing else floor_z
            v, worst, other = self._avoid(p, v, v_now, traffic, floor_lim, None if landing else floor_margin, v_lim)
            self.interventions.append({"t": t, "sysid": sysid, "min_cpa_m": round(worst, 2),
                                       "dv": [round(float(x), 2) for x in v - np.asarray(v_des, float)],
                                       "tag": tag, "other": other})
        # geofence: keep the stopping point inside an inset fence (stopping distance with the
        # airframe's dead time and lag, plus half a second of reaction as before)
        hs = float(np.linalg.norm(v[:2]))
        stop = stopping_distance(hs, self.cfg.a_max, self.cfg.response_tau, self.cfg.response_delay) + hs * 0.5
        nxt = p[:2] + (v[:2] / hs * stop if hs > 1e-6 else 0.0)
        if self.air.shape is not None:
            # 07 D263: the path to the stopping point too, not only the point: across the apron's front corner the
            # point can be inside while the path is not (twin Q3 dry run: 6.7 m out on the line's return legs)
            cx, cy = self.air.shape.clamp_path(p[:2], nxt, inset=1.0)
            if (cx, cy) != (float(nxt[0]), float(nxt[1])):
                v[:2] = (np.array([cx, cy]) - p[:2]) / max(stop / max(hs, 1e-6), 1.0)
        elif not self.air.in_fence(nxt[0], nxt[1], inset=1.0):
            cx, cy = self.air.clamp(nxt[0], nxt[1], inset=1.0)
            v[:2] = (np.array([cx, cy]) - p[:2]) / max(stop / max(hs, 1e-6), 1.0)
        # floor (canopy + clearance) unless landing on its own pad
        if not landing and p[2] + v[2] * 1.0 < floor_z:
            v[2] = max(v[2], min(self.cfg.climb_max, (floor_z - p[2]) + 0.5))
        hs = float(np.linalg.norm(v[:2]))
        cap = v_lim
        if not landing and floor_margin is not None and floor_margin > 0 and p[2] < floor_z:
            cap *= max(0.0, 1.0 - (floor_z - p[2]) / floor_margin)
        if hs > cap:
            v[:2] *= cap / max(hs, 1e-9)
        v[2] = min(max(v[2], -self.cfg.descent_max), self.cfg.climb_max)
        return SafeSetpoint(v, landing, t, _token=_TOKEN)

    # ------------------------------------------------------------------ traffic avoidance
    def _conflict(self, p: np.ndarray, v: np.ndarray, traffic: list[Beacon]) -> bool:
        """Any neighbour inside `sep` now, or predicted inside it within the horizon at velocity `v`."""
        sep, H = self.air.sep, self.cfg.horizon_s
        for b in traffic:
            r = np.asarray(b.pos, float) - p
            w = np.asarray(b.vel, float) - v
            ww = float(w @ w)
            ts = 0.0 if ww < 1e-9 else min(max(-float(r @ w) / ww, 0.0), H)
            if float(np.linalg.norm(r)) < sep or float(np.linalg.norm(r + w * ts)) < sep:
                return True
        return False

    def _candidates(self, p: np.ndarray, v_des: np.ndarray, floor_z: float | None,
                    floor_margin: float | None, v_lim: float) -> np.ndarray:
        """Velocities the vehicle can be commanded to, already passed through the floor rules below
        (so a candidate is scored for what it will really do): a polar grid of horizontal speeds up
        to v_max, the desired horizontal velocity scaled down, and climb / hold / descent rates."""
        c = self.cfg
        ang = np.arange(c.avoid_headings) * (2 * math.pi / c.avoid_headings)
        frac = np.arange(1, c.avoid_speed_steps + 1) / c.avoid_speed_steps
        ring = (frac[:, None, None] * v_lim * np.stack([np.cos(ang), np.sin(ang)], -1)[None]).reshape(-1, 2)
        xy = np.vstack([np.zeros((1, 2)), ring, frac[:, None] * v_des[None, :2]])
        vz = np.array([-c.descent_max, -c.descent_max / 2, 0.0, c.climb_max / 2, c.climb_max, v_des[2]])
        U = np.concatenate([np.repeat(xy, len(vz), 0), np.tile(vz, len(xy))[:, None]], 1)
        if floor_z is not None:
            low = p[2] + U[:, 2] < floor_z
            U[low, 2] = np.maximum(U[low, 2], min(c.climb_max, floor_z - p[2] + 0.5))
            if floor_margin is not None and floor_margin > 0 and p[2] < floor_z:
                cap = v_lim * max(0.0, 1.0 - (floor_z - p[2]) / floor_margin)
                hs = np.linalg.norm(U[:, :2], axis=1)
                U[:, :2] *= np.minimum(1.0, cap / np.maximum(hs, 1e-9))[:, None]
        return U

    def _avoid(self, p: np.ndarray, v_des: np.ndarray, v_now: np.ndarray, traffic: list[Beacon],
               floor_z: float | None, floor_margin: float | None = None,
               v_lim: float | None = None) -> tuple[np.ndarray, float, int]:
        """Sampled reciprocal velocity obstacles (07 D36; 08 P15, source R9: van den Berg et al.).

        Every candidate velocity u is scored against *all* heard neighbours at once:
          cost(u) = |u - v_des| + sum_j penalty_j(u) + right_bias * (leftward part of u - v_des)
        Reciprocity: each of a pair takes half the avoidance, so neighbour j sees us move at
        v_now + 2 (u - v_now). A neighbour in LANDING may be on final with right of way (D24) and
        is assumed not to yield: we take all of it.
        Penalty, from the time t_c at which the pair would first come within `sep`:
          outside sep: sep * (1/t_c - 1/H) for t_c < H (the speed it would take to cover the
                       separation in the time left, minus what the horizon already allows), else 0;
          inside sep:  2 v_max * max(0, 1 - opening rate / v_max): any closing candidate costs more
                       than the largest possible deviation, and opening fast costs nothing.
        The right bias breaks head-on symmetry the way the rules of the air do (both turn right), so
        two drones never dodge the same way or flip sides tick to tick, which the old push-apart rule
        did (trace 06 §D 2026-11-14). Returns the chosen velocity, the worst current/CPA distance and the sysid of the
        neighbour it belongs to (logged with the intervention, brief B04 S7)."""
        c = self.cfg
        sep, H = self.air.sep, c.horizon_s
        U = self._candidates(p, v_des, floor_z, floor_margin, c.v_max if v_lim is None else v_lim)
        if floor_z is None:
            # taking off or landing: traffic may slow, stop or side-step the vehicle but not move it
            # vertically beyond its own path; the others yield to it (share = 1 for LANDING above).
            # A dodge downward hit the ground beside the pad; a dodge upward lifted an emergency lander
            # 18 m and it ran flat 0.6 m over its pad (07 D38)
            vdz = float(v_des[2])
            U[:, 2] = np.clip(U[:, 2], min(vdz, 0.0), max(vdz, 0.0))
        P = np.array([b.pos for b in traffic], float) - p                                 # [k, 3]
        V = np.array([b.vel for b in traffic], float)
        share = np.array([1.0 if b.state == "LANDING" else 0.5 for b in traffic])          # our part
        U_eff = v_now[None, None, :] + (U[:, None, :] - v_now[None, None, :]) / share[None, :, None]
        W = V[None] - U_eff                                                                # [n, k, 3]
        a = np.einsum("nkd,nkd->nk", W, W)
        bq = np.einsum("kd,nkd->nk", P, W)
        rr = np.einsum("kd,kd->k", P, P)
        now = np.sqrt(rr)
        inside = rr < sep * sep
        disc = bq * bq - a * (rr - sep * sep)[None]
        with np.errstate(divide="ignore", invalid="ignore"):
            tc = np.where((bq < 0) & (disc >= 0) & (a > 1e-12), (-bq - np.sqrt(np.maximum(disc, 0))) / a, np.inf)
            pen_out = np.where(tc < H, sep * (1.0 / np.maximum(tc, 1e-3) - 1.0 / H), 0.0)
        opening = bq / np.maximum(now, 1e-6)[None]
        pen_in = 2 * c.v_max * np.maximum(0.0, 1.0 - opening / c.v_max)
        pen = np.where(inside[None], pen_in, pen_out).sum(1)
        dev = U - v_des[None]
        ref = v_des[:2] if np.hypot(*v_des[:2]) > 0.5 else v_now[:2]
        nref = float(np.hypot(*ref))
        left = (ref[0] * dev[:, 1] - ref[1] * dev[:, 0]) / nref if nref > 0.5 else np.zeros(len(U))
        cost = np.linalg.norm(dev, axis=1) + pen + c.avoid_right_bias * np.maximum(left, 0.0)
        k = int(np.argmin(cost))
        ts = np.clip(-np.einsum("kd,kd->k", P, W[k]) / np.maximum(a[k], 1e-9), 0.0, H)
        cpa = np.linalg.norm(P + W[k] * ts[:, None], axis=1)
        worst = np.minimum(now, cpa)
        j = int(np.argmin(worst))
        return U[k].copy(), float(worst[j]), traffic[j].sysid
