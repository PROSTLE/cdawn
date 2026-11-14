"""Safety layer (model M8). Every setpoint that reaches a vehicle is built here — by construction.

`SafeSetpoint` can only be constructed with a private token that only `SafetyLayer.filter` holds;
backends accept nothing else (tests/test_safety.py proves a bypass raises).

Airspace (all derived from the manifest + live R_SAFE + scenario policy, docs/04):
  sep          = R_SAFE + separation_buffer
  bands        search band at z_search(x,y); inbound band = +sep; relay band = +2 sep
  apron        radius covering every pad; the hold ring sits sep outside it; holding slots are
               spaced >= sep on the ring, extra layers stacked sep higher
  geofence     search extent (+ turn margin) U corridor from the apron ring to the forest edge
Deconfliction: closest-point-of-approach over `cpa_horizon_s` against one-hop beacons; lateral push
away from the CPA vector plus a deterministic vertical split (lower sysid goes lower).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .observations import Beacon

_TOKEN = object()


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

    @classmethod
    def derive(cls, manifest, r_safe: float, buffer: float, pad_spacing: float, pad_count: int | None = None) -> "Airspace":
        gx, gy = manifest.gcs_pose_enu[:2]
        apron_r = max(math.dist((gx, gy), v.spawn_enu[:2]) for v in manifest.vehicles) + pad_spacing
        return cls(extent=manifest.extent_enu, gcs_xy=(gx, gy), apron_r=apron_r,
                   sep=r_safe + buffer, turn_margin=buffer,
                   fleet=pad_count or manifest.pad_count or len(manifest.vehicles))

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
        by sysid modulo the slot count."""
        cx = 0.5 * (self.extent[0] + self.extent[1])
        cy = 0.5 * (self.extent[2] + self.extent[3])
        toward = math.atan2(cy - self.gcs_xy[1], cx - self.gcs_xy[0])
        r = self.hold_ring_r
        n = max(1, int(math.pi * r // self.sep))
        ang = toward + (-0.5 + (sysid % n + 0.5) / n) * math.pi
        return self.gcs_xy[0] + r * math.cos(ang), self.gcs_xy[1] + r * math.sin(ang)

    def in_fence(self, x: float, y: float, inset: float = 0.0) -> bool:
        a, b, c, d = self.fence_box()
        return a + inset <= x <= b - inset and c + inset <= y <= d - inset

    def clamp(self, x: float, y: float, inset: float = 0.0) -> tuple[float, float]:
        a, b, c, d = self.fence_box()
        return min(max(x, a + inset), b - inset), min(max(y, c + inset), d - inset)


@dataclass
class SafetyConfig:
    v_max: float
    climb_max: float
    descent_max: float
    horizon_s: float
    a_max: float


class SafetyLayer:
    def __init__(self, cfg: SafetyConfig, airspace: Airspace):
        self.cfg = cfg
        self.air = airspace
        self.interventions: list[dict] = []

    def filter(self, t: float, sysid: int, pos, v_des, beacons: list[Beacon], floor_z: float,
               landing: bool = False, on_final: bool = False, floor_margin: float | None = None) -> SafeSetpoint:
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
        battery was flat (07 D24)."""
        p = np.asarray(pos, float)
        v = np.asarray(v_des, float).copy()
        sep = self.air.sep
        push = np.zeros(3)
        vz_floor, vz_ceil = -math.inf, math.inf     # vertical constraints from conflicts
        worst = math.inf
        for b in beacons:
            if b.on_ground or on_final:  # parked on its own pad: not traffic (S47 counts airborne only)
                continue
            r = np.asarray(b.pos) - p
            w = np.asarray(b.vel) - v
            ww = float(w @ w)
            ts = 0.0 if ww < 1e-9 else min(max(-float(r @ w) / ww, 0.0), self.cfg.horizon_s)
            c = r + w * ts
            d = float(np.linalg.norm(c))
            now = float(np.linalg.norm(r))
            worst = min(worst, d, now)
            if d < sep or now < sep:
                # urgency grows as the predicted miss shrinks and as the encounter gets closer in time
                urg = max((sep - d) / sep, 0.0) * (1.0 + (self.cfg.horizon_s - ts) / self.cfg.horizon_s)
                lat = -c[:2] / max(np.linalg.norm(c[:2]), 1e-3)
                push[:2] += lat * min(urg, 1.0) * self.cfg.v_max
                if now < sep:                       # already inside: back off directly
                    away = -r / max(now, 1e-3)
                    push[:2] += away[:2] * (sep - now) / sep * self.cfg.v_max
                # vertical split follows the geometry: whoever is below yields downward (overriding
                # its own climb), whoever is above yields upward; sysid only breaks an exact tie
                dz = float(r[2])
                below = dz > 0.5 or (abs(dz) <= 0.5 and sysid < b.sysid)
                mag = max(min(urg, 1.0), 0.3) * (self.cfg.descent_max if below else self.cfg.climb_max)
                if below:
                    vz_ceil = min(vz_ceil, -mag)
                else:
                    vz_floor = max(vz_floor, mag)
        if np.any(push) or vz_ceil < math.inf or vz_floor > -math.inf:
            v += push
            if vz_ceil < math.inf:
                v[2] = min(v[2], vz_ceil)
            elif vz_floor > -math.inf:
                v[2] = max(v[2], vz_floor)
            self.interventions.append({"t": t, "sysid": sysid, "min_cpa_m": round(worst, 2),
                                       "dv": [round(float(x), 2) for x in push]})
        # geofence: keep the stopping point inside an inset fence (stopping distance v^2 / 2a)
        hs = float(np.linalg.norm(v[:2]))
        stop = hs * hs / (2 * self.cfg.a_max) + hs * 0.5
        nxt = p[:2] + (v[:2] / hs * stop if hs > 1e-6 else 0.0)
        if not self.air.in_fence(nxt[0], nxt[1], inset=1.0):
            cx, cy = self.air.clamp(nxt[0], nxt[1], inset=1.0)
            v[:2] = (np.array([cx, cy]) - p[:2]) / max(stop / max(hs, 1e-6), 1.0)
        # floor (canopy + clearance) unless landing on its own pad
        if not landing and p[2] + v[2] * 1.0 < floor_z:
            v[2] = max(v[2], min(self.cfg.climb_max, (floor_z - p[2]) + 0.5))
        hs = float(np.linalg.norm(v[:2]))
        cap = self.cfg.v_max
        if not landing and floor_margin is not None and floor_margin > 0 and p[2] < floor_z:
            cap *= max(0.0, 1.0 - (floor_z - p[2]) / floor_margin)
        if hs > cap:
            v[:2] *= cap / max(hs, 1e-9)
        v[2] = min(max(v[2], -self.cfg.descent_max), self.cfg.climb_max)
        return SafeSetpoint(v, landing, t, _token=_TOKEN)
