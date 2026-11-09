"""Expected detection probability of one pass over a cell, per sensor (model M2, autonomy side).

Uses only what the swarm knows: its own altitude, speed and camera specs, and the canopy gap
fraction it has measured (CanopyMap). Combines sensors and site types into one per-cell
probability that a present site would have been cued on this pass.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import special, stats

from ..config.geometry import CameraModel
from ..models.detection import DecodeModel, expected_views, logistic


@dataclass
class SensorSuite:
    rgb: CameraModel
    thermal: CameraModel | None
    decode: DecodeModel
    plate_size_m: float
    plate_p50_px: float
    plate_slope_px: float
    rgb_rate_hz: float
    thermal_rate_hz: float
    aos_baseline_m: float
    thermal_noise: float
    thermal_clutter: float
    thermal_z: float
    lidar_pulses_s: float
    lidar_half_angle: float
    lidar_min_returns: int
    signatures: dict              # type -> {thermal_contrast, lidar_structure, object_size_m}
    types: list[str]
    rgb_min_tau: float

    @classmethod
    def from_scenario(cls, sc) -> "SensorSuite":
        rgb = CameraModel.from_fov(int(sc.get("sensors.rgb.width_px")), int(sc.get("sensors.rgb.height_px")),
                                   sc.num("sensors.rgb.hfov_rad"))
        th = CameraModel.from_fov(int(sc.get("sensors.thermal.width_px")),
                                  int(sc.get("sensors.thermal.height_px")), sc.num("sensors.thermal.hfov_rad"))
        plate = sc.num("sites.plate_size_m")
        return cls(rgb=rgb, thermal=th,
                   decode=DecodeModel.fit(rgb, plate, sc.get("sensors.rgb.decode_calibration")),
                   plate_size_m=plate,
                   plate_p50_px=sc.num("sensors.rgb.plate_candidate.p50_px"),
                   plate_slope_px=sc.num("sensors.rgb.plate_candidate.slope_px"),
                   rgb_rate_hz=sc.num("sensors.rgb.rate_hz"),
                   thermal_rate_hz=sc.num("sensors.thermal.rate_hz"),
                   aos_baseline_m=sc.num("sensors.thermal.aos_min_baseline_m"),
                   thermal_noise=sc.num("sensors.thermal.noise_sigma"),
                   thermal_clutter=sc.num("sensors.thermal.clutter_sigma"),
                   thermal_z=sc.num("sensors.thermal.z_threshold"),
                   lidar_pulses_s=sc.num("sensors.lidar.pulses_per_s"),
                   lidar_half_angle=sc.num("sensors.lidar.swath_half_angle_rad"),
                   lidar_min_returns=int(sc.get("sensors.lidar.structure_min_returns")),
                   signatures=sc.section("sites.signature"), types=list(sc.get("sites.types")),
                   rgb_min_tau=sc.num("sensors.rgb.min_transmittance"))

    # ---- per-sensor pass probabilities ----------------------------------------------------
    def p_rgb_pass(self, agl: float, speed: float, gap: np.ndarray) -> np.ndarray:
        """Plate cue (candidate or decode) on one pass. Visible only through open sky (gap)."""
        px = self.rgb.object_px(self.plate_size_m, agl)
        p_frame = max(float(logistic(px, self.plate_p50_px, self.plate_slope_px)), float(self.decode.p(px)))
        along = self.rgb.footprint_m(agl)[1]
        n = expected_views(along, speed, self.rgb_rate_hz, self.aos_baseline_m)
        p_pass = 1.0 - (1.0 - p_frame) ** n
        visible = np.clip((gap - self.rgb_min_tau) / (1.0 - self.rgb_min_tau), 0.0, 1.0)
        return p_pass * visible

    def p_thermal_pass(self, agl: float, speed: float, gap: np.ndarray, contrast: float,
                       size_m: float) -> np.ndarray:
        if self.thermal is None or contrast <= 0:
            return np.zeros_like(gap)
        if self.thermal.object_px(size_m, agl) < 2.0:
            return np.zeros_like(gap)
        along = self.thermal.footprint_m(agl)[1]
        n = expected_views(along, speed, self.thermal_rate_hz, self.aos_baseline_m)
        # oblique views see through more gaps than nadir; mean tau over a pass ~ gap^(1/cos 30deg)
        t = np.power(np.clip(gap, 1e-6, 1.0), 1.0 / math.cos(math.radians(30)))
        per_view = self.thermal_clutter * np.sqrt(t * (1.0 - t)) + self.thermal_noise
        snr = contrast * t / (per_view / math.sqrt(max(int(n), 1)))    # same as models.thermal_snr
        return special.ndtr(snr - self.thermal_z)

    def p_lidar_pass(self, agl: float, speed: float, gap: np.ndarray, structure: float,
                     size_m: float) -> np.ndarray:
        if structure <= 0:
            return np.zeros_like(gap)
        swath_r = max(agl * math.tan(self.lidar_half_angle), 1.0)
        dwell = 2 * swath_r / max(speed, 0.5)
        area_frac = (size_m * size_m) / (math.pi * swath_r * swath_r)
        mu = self.lidar_pulses_s * dwell * area_frac * np.clip(gap, 0, 1) ** 2 * structure
        return stats.poisson.sf(self.lidar_min_returns - 1, mu)

    def p_pass(self, agl: float, speed: float, gap: np.ndarray, type_weights: dict) -> np.ndarray:
        """P(a present site in the cell is cued on this pass), averaged over remaining types."""
        p_rgb = self.p_rgb_pass(agl, speed, gap)
        total = np.zeros_like(gap)
        wsum = sum(type_weights.values()) or 1.0
        cache: dict = {}
        for typ, w in type_weights.items():
            if w <= 0:
                continue
            sig = self.signatures[typ]
            key = (sig["thermal_contrast"], sig["lidar_structure"], sig["object_size_m"])
            if key not in cache:
                pt = self.p_thermal_pass(agl, speed, gap, float(sig["thermal_contrast"]), float(sig["object_size_m"]))
                pl = self.p_lidar_pass(agl, speed, gap, float(sig["lidar_structure"]), float(sig["object_size_m"]))
                cache[key] = 1.0 - (1.0 - p_rgb) * (1.0 - pt) * (1.0 - pl)
            total += (w / wsum) * cache[key]
        return total
