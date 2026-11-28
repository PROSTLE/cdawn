"""Sensor simulation: ground truth -> observations a real drone could produce (model M2, twin side).

Each look is ray-traced through the canopy (World.ray_transmittance, Beer–Lambert, S40).
  RGB      plate cue / ArUco decode from plate pixels (DecodeModel fitted to S15), x transmittance gate,
           x motion-blur factor; geolocation noise from pointing + pixel error.
  Thermal  per (drone, site) AOS accumulator of transmittances over distinct viewpoints; integrated
           SNR from models.detection.thermal_snr (S42 style).
  LiDAR    canopy cells (top, ground, gap) with measurement noise; structure returns on objects
           ~ Poisson(pulses * dwell * area share * gap^2 * structure strength) (two-way loss, S40/S43).
  False alarms: Poisson in the newly covered area at configured rates.
"""

from __future__ import annotations

import math

import numpy as np

from ..autonomy.maps import CellGrid
from ..autonomy.observations import CandidateObs, CanopyObs, MarkerObs
from ..config.geometry import CameraModel
from ..models.detection import DecodeModel, logistic, motion_blur_factor, thermal_snr
from .world import World


def rgb_footprint_over(cam: CameraModel, agl: float, pos, vel, x: float, y: float) -> bool:
    """Whether the ground point (x, y) lies inside the RGB footprint of camera `cam` on a drone `agl` metres above the
    ground at `pos`, flying at `vel` (the footprint's long side along the track; heading east below 0.3 m/s). One
    geometry for the twin's judge (`SensorSim.rgb_over`) and the console's uavsim mode, which reads it off the logged
    poses (07 D250)."""
    if agl < 2.0:
        return False
    speed = float(np.hypot(vel[0], vel[1]))
    heading = math.atan2(vel[1], vel[0]) if speed > 0.3 else 0.0
    c, s = math.cos(heading), math.sin(heading)
    half_w, half_l = (d / 2 for d in cam.footprint_m(agl))
    dx, dy = x - pos[0], y - pos[1]
    return abs(dx * c + dy * s) <= half_l and abs(-dx * s + dy * c) <= half_w


class SensorSim:
    def __init__(self, world: World, sc, grid: CellGrid, rng: np.random.Generator):
        self.w, self.sc, self.grid, self.rng = world, sc, grid, rng
        self.rgb = CameraModel.from_fov(int(sc.get("sensors.rgb.width_px")), int(sc.get("sensors.rgb.height_px")),
                                        sc.num("sensors.rgb.hfov_rad"))
        self.th = CameraModel.from_fov(int(sc.get("sensors.thermal.width_px")),
                                       int(sc.get("sensors.thermal.height_px")), sc.num("sensors.thermal.hfov_rad"))
        self.plate = sc.num("sites.plate_size_m")
        self.decode = DecodeModel.fit(self.rgb, self.plate, sc.get("sensors.rgb.decode_calibration"),
                                      sc.opt("sensors.rgb.decode_min_px", None))
        by = sc.get("sensors.rgb.plate_px_from")
        if by not in ("height", "slant_range"):
            raise ValueError(f"sensors.rgb.plate_px_from: {by!r}, expected height or slant_range")
        self.px_by_height = by == "height"
        self.p50 = sc.num("sensors.rgb.plate_candidate.p50_px")
        self.pslope = sc.num("sensors.rgb.plate_candidate.slope_px")
        self.min_tau = sc.num("sensors.rgb.min_transmittance")
        self.exposure = sc.num("sensors.rgb.exposure_s")
        self.point_sig = math.radians(sc.num("sensors.rgb.pointing_sigma_deg"))
        self.pix_sig = sc.num("sensors.rgb.pixel_sigma_px")
        self.rgb_rate = sc.num("sensors.rgb.rate_hz")
        self.fa_plate = sc.num("sensors.rgb.false_candidates_per_km2")
        self.th_rate = sc.num("sensors.thermal.rate_hz")
        self.th_noise = sc.num("sensors.thermal.noise_sigma")
        self.th_clutter = sc.num("sensors.thermal.clutter_sigma")
        self.th_z = sc.num("sensors.thermal.z_threshold")
        self.th_min_px = sc.num("sensors.thermal.min_target_px")
        self.baseline = sc.num("sensors.thermal.aos_min_baseline_m")
        self.fa_th = sc.num("sensors.thermal.false_alarms_per_km2")
        self.l_pulses = sc.num("sensors.lidar.pulses_per_s")
        self.l_half = sc.num("sensors.lidar.swath_half_angle_rad")
        self.l_sig = sc.num("sensors.lidar.height_sigma_m")
        self.l_range = sc.num("sensors.lidar.max_range_m")
        self.fa_l = sc.num("sensors.lidar.false_alarms_per_km2")
        self.sig = sc.section("sites.signature")
        self.lookahead = sc.num("policy.cpa_horizon_s")
        self._cell_truth()
        self.th_acc: dict = {}
        self.l_acc: dict = {}
        self.t_canopy: dict[str, float] = {}

    def _cell_truth(self) -> None:
        g, w = self.grid, self.w
        top = np.full((g.nx, g.ny), np.nan)
        gr = np.full((g.nx, g.ny), np.nan)
        gap = np.full((g.nx, g.ny), np.nan)
        xs = w.grid.x0 + (np.arange(w.grid.nx) + 0.5) * w.grid.res
        ys = w.grid.y0 + (np.arange(w.grid.ny) + 0.5) * w.grid.res
        ci = ((xs - g.x0) // g.cell).astype(int)
        cj = ((ys - g.y0) // g.cell).astype(int)
        vi = (ci >= 0) & (ci < g.nx)
        vj = (cj >= 0) & (cj < g.ny)
        T = np.exp(-w.optical_depth)
        for i in range(g.nx):
            ri = np.nonzero(vi & (ci == i))[0]
            if ri.size == 0:
                continue
            for j in range(g.ny):
                rj = np.nonzero(vj & (cj == j))[0]
                if rj.size == 0:
                    continue
                blk = np.ix_(ri, rj)
                top[i, j] = float(w.canopy_top[blk].max())
                gr[i, j] = float(w.ground[blk].mean())
                gap[i, j] = float(T[blk].mean())
        self.c_top, self.c_ground, self.c_gap = top, gr, gap

    # ------------------------------------------------------------------ main
    def rgb_over(self, pos, vel, x: float, y: float) -> bool:
        """Whether the point (x, y) on the ground lies inside the RGB camera's footprint of a drone at `pos` flying at
        `vel` (the same footprint as `observe`): the judge's measure of 02 section 4's emergency response (brief B04
        step 5: marked -> the first drone's sensor footprint over it)."""
        p = np.asarray(pos, float)
        return rgb_footprint_over(self.rgb, p[2] - self.w.ground_z(p[0], p[1]), p, np.asarray(vel, float), x, y)

    def observe(self, t: float, dt: float, drone: str, pos, vel, sites, carried=None) -> list:
        """Observations of one step. `carried`: the sensor kinds this vehicle has in the manifest
        (05 W3.1); None means all three. A sensor it does not carry produces nothing, not even
        false alarms."""
        out: list = []
        has = (lambda k: True) if carried is None else (lambda k: k in carried)
        use_rgb, use_th, use_li = has("camera.rgb"), has("camera.thermal"), has("lidar")
        p = np.asarray(pos, float)
        v = np.asarray(vel, float)
        speed = float(np.hypot(v[0], v[1]))
        heading = math.atan2(v[1], v[0]) if speed > 0.3 else 0.0
        ground = self.w.ground_z(p[0], p[1])
        agl = p[2] - ground
        if agl < 2.0:
            return out
        c, s = math.cos(heading), math.sin(heading)
        half_w, half_l = (d / 2 for d in self.rgb.footprint_m(agl))
        th_w, th_l = (d / 2 for d in self.th.footprint_m(agl))
        n_frames = max(1, int(round(self.rgb_rate * dt)))
        swath_r = max(agl * math.tan(self.l_half), 1.0)
        for site in sites:
            dx, dy = site.x - p[0], site.y - p[1]
            along, across = dx * c + dy * s, -dx * s + dy * c
            target = np.array([site.x, site.y, site.z + 0.3])
            rng_m = float(np.linalg.norm(target - p))
            in_rgb = use_rgb and abs(along) <= half_l and abs(across) <= half_w
            in_th = use_th and abs(along) <= th_l and abs(across) <= th_w
            sig = self.sig[site.type]
            key = (drone, site.index)
            if in_rgb or in_th:
                tau = self.w.ray_transmittance(p, target)
            else:
                tau = 0.0
            # RGB plate / decode
            if in_rgb and tau >= self.min_tau and not site.emergency:     # emergencies carry no plate
                # nadir camera: a plate on the ground images at f * size / depth wherever it is in the
                # frame, so the decode depends on height above the plate, not slant range (W1.5 run 2:
                # 0.90-0.99 per frame out to 28 m off-centre at 20 m; 07 D73). The planner already
                # sizes the plate this way (autonomy/sensing.py::p_rgb_pass). The frozen 1 km world
                # keeps slant range (brief B02: it changes only through the vehicle response)
                depth = max(p[2] - site.z, 1e-6) if self.px_by_height else rng_m
                px = self.rgb.object_px(self.plate, depth)
                gsd = self.rgb.ground_m_per_px(rng_m)
                blur = motion_blur_factor(speed, self.exposure, gsd)
                p_dec = float(self.decode.p(px)) * blur
                p_plate = float(logistic(px, self.p50, self.pslope))
                sigma = rng_m * math.tan(self.point_sig) + gsd * self.pix_sig
                if self.rng.random() < 1.0 - (1.0 - p_dec) ** n_frames:
                    est = (site.x + self.rng.normal(0, sigma), site.y + self.rng.normal(0, sigma))
                    out.append(MarkerObs(drone, t, site.marker_id, est, sigma, f"{drone}@{t:.1f}#m{site.marker_id}"))
                elif self.rng.random() < 1.0 - (1.0 - p_plate) ** n_frames:
                    est = (site.x + self.rng.normal(0, 2 * sigma), site.y + self.rng.normal(0, 2 * sigma))
                    out.append(CandidateObs(drone, t, "plate", est, 2 * sigma, px, f"{drone}@{t:.1f}#plate"))
            # Thermal AOS accumulation
            contrast = float(sig["thermal_contrast"])
            if in_th and contrast > 0 and self.th.object_px(float(sig["object_size_m"]), rng_m) >= self.th_min_px:
                acc = self.th_acc.setdefault(key, {"taus": [], "xy": None, "t": t, "sent": 0.0})
                if acc["xy"] is None or math.dist(acc["xy"], p[:2]) >= self.baseline:
                    acc["taus"].append(tau)
                    acc["xy"] = (p[0], p[1])
                acc["t"] = t
                snr = thermal_snr(contrast, float(np.mean(acc["taus"])), len(acc["taus"]),
                                  self.th_noise, self.th_clutter)
                if snr >= self.th_z and snr >= acc["sent"] + 0.5:
                    acc["sent"] = snr
                    sigma = rng_m * math.tan(self.point_sig) + self.th.ground_m_per_px(rng_m)
                    est = (site.x + self.rng.normal(0, sigma), site.y + self.rng.normal(0, sigma))
                    out.append(CandidateObs(drone, t, "thermal", est, sigma, round(snr, 2), f"{drone}@{t:.1f}#th"))
            # LiDAR structure returns
            structure = float(sig["lidar_structure"])
            if use_li and structure > 0 and math.hypot(dx, dy) <= swath_r and rng_m <= self.l_range:
                acc = self.l_acc.setdefault(key, {"n": 0, "t": t, "sent": 0})
                size = float(sig["object_size_m"])
                gap_v = math.exp(-self.w.optical_depth[self.w.grid.ij(site.x, site.y)])
                mu = self.l_pulses * dt * (size * size) / (math.pi * swath_r ** 2) * gap_v ** 2 * structure
                acc["n"] += int(self.rng.poisson(mu))
                acc["t"] = t
                if acc["n"] >= int(self.sc.get("sensors.lidar.structure_min_returns")) and acc["n"] >= acc["sent"] + 4:
                    acc["sent"] = acc["n"]
                    est = (site.x + self.rng.normal(0, 1.0), site.y + self.rng.normal(0, 1.0))
                    out.append(CandidateObs(drone, t, "lidar", est, 1.0, float(acc["n"])))
        # forget stale accumulators (the drone left the target)
        for store in (self.th_acc, self.l_acc):
            for k in [k for k, a in store.items() if k[0] == drone and t - a["t"] > 30.0]:
                del store[k]
        # false alarms in newly covered ground
        new_km2 = 2 * half_w * max(speed, 0.0) * dt / 1e6
        for kind, rate, w_half, on in (("plate", self.fa_plate, half_w, use_rgb), ("thermal", self.fa_th, th_w, use_th),
                                       ("lidar", self.fa_l, swath_r, use_li)):
            if not on:
                continue
            for _ in range(int(self.rng.poisson(rate * new_km2))):
                fx, fy = p[0] + self.rng.uniform(-w_half, w_half), p[1] + self.rng.uniform(-w_half, w_half)
                strength = {"plate": self.p50, "thermal": self.th_z + self.rng.uniform(0, 0.5),
                            "lidar": float(self.sc.get("sensors.lidar.structure_min_returns"))}[kind]
                out.append(CandidateObs(drone, t, kind, (fx, fy), 3.0, strength))
        # LiDAR canopy cells, once per second per drone
        if use_li and t - self.t_canopy.get(drone, -1e9) >= 1.0:     # canopy cells come from the LiDAR
            self.t_canopy[drone] = t
            out.append(self._canopy(drone, t, p, v, agl))
        return out

    def _canopy(self, drone, t, p, v, agl) -> CanopyObs:
        r = max(agl * math.tan(self.l_half), 15.0)
        X, Y = self.grid.centres()
        ahead = p[:2] + v[:2] * self.lookahead
        near = (np.hypot(X - p[0], Y - p[1]) <= r) | (np.hypot(X - ahead[0], Y - ahead[1]) <= r)
        idx = np.nonzero(near.ravel())[0]
        i, j = idx // self.grid.ny, idx % self.grid.ny
        top = self.c_top[i, j]
        ok = ~np.isnan(top)
        idx, i, j = idx[ok], i[ok], j[ok]
        n = max(1, int(self.l_pulses * (self.grid.cell ** 2) / (math.pi * r * r)))
        gap_meas = self.rng.binomial(n, np.clip(self.c_gap[i, j], 0, 1)) / n
        return CanopyObs(drone, t, idx.tolist(),
                         (self.c_top[i, j] + self.rng.normal(0, self.l_sig, idx.size)).tolist(),
                         (self.c_ground[i, j] + self.rng.normal(0, self.l_sig, idx.size)).tolist(),
                         gap_meas.tolist())
