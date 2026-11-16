"""Sensor detection models (model M2). No ground truth here: these are likelihood functions.

* RGB ArUco decode: logistic in plate pixels, fitted by maximum likelihood to the organisers'
  measured table (S15) at start-up. Nothing about the curve is typed in code.
* RGB plate candidate: logistic in plate pixels with scenario parameters (A).
* Thermal with multi-view integration (AOS-style, S42): SNR model, see `thermal_snr`.
* LiDAR: ground returns scale with one-way gap probability; structure cue from accumulated returns.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import optimize, special

from ..config.geometry import CameraModel


def logistic(x, x50: float, slope: float):
    return special.expit((np.asarray(x, float) - x50) / slope)


LAPSE_MAX = 0.2      # upper bound of the lapse search, not a value: the fit picks lapse in [0, 0.2]


@dataclass(frozen=True)
class DecodeModel:
    """P(decode | plate pixels) = (1 - lapse) * logistic((px - px50) / slope).

    Fitted by maximum likelihood to calibration points [(altitude_m, k, n), ...] (S15). The lapse
    term is the standard psychometric-function allowance for misses unrelated to pixel size
    (lighting, plate orientation). Known misfit (docs/07): the organisers' table is not monotone
    (25 m: 26/30 vs 30 m: 30/30), so no pixel-only model passes a goodness-of-fit test; we use the
    MLE and re-fit from our own detector on uavsim frames in Phase 6.

    `min_px` (`sensors.rgb.decode_min_px`, optional): no decode at or below this plate size. Our
    own frames (03 C12, brief B02 1a) are not monotone above 25 m either, and the logistic would read
    more there than was measured; the cap keeps the twin from being kinder than the real camera.
    """

    px50: float
    slope: float
    lapse: float
    deviance: float
    fit_points: tuple
    min_px: float | None = None

    @classmethod
    def fit(cls, camera: CameraModel, plate_size_m: float, calibration: list,
            min_px: float | None = None) -> "DecodeModel":
        alt = np.array([float(c[0]) for c in calibration])
        k = np.array([float(c[1]) for c in calibration])
        n = np.array([float(c[2]) for c in calibration])
        px = camera.object_px(plate_size_m, 1.0) / alt          # plate pixels at nadir

        def model(theta):
            x50, log_s, lg = theta
            return (1.0 - LAPSE_MAX * special.expit(lg)) * logistic(px, x50, math.exp(log_s))

        def nll(theta):
            p = np.clip(model(theta), 1e-9, 1 - 1e-9)
            return -float(np.sum(k * np.log(p) + (n - k) * np.log(1 - p)))

        res = optimize.minimize(nll, x0=[float(np.median(px)), 0.0, -2.0], method="Nelder-Mead",
                                options={"maxiter": 4000, "xatol": 1e-6, "fatol": 1e-9})
        x50, log_s, lg = res.x
        p = np.clip(model(res.x), 1e-9, 1 - 1e-9)
        with np.errstate(divide="ignore", invalid="ignore"):
            a = np.where(k > 0, k * np.log(k / (n * p)), 0.0)
            b = np.where(n - k > 0, (n - k) * np.log((n - k) / (n * (1 - p))), 0.0)
        pts = tuple((float(a_), float(p_), float(kk / nn)) for a_, p_, kk, nn in zip(alt, px, k, n))
        return cls(px50=float(x50), slope=float(math.exp(log_s)),
                   lapse=float(LAPSE_MAX * special.expit(lg)), deviance=float(2 * np.sum(a + b)),
                   fit_points=pts, min_px=None if min_px is None else float(min_px))

    def p(self, plate_px) -> np.ndarray:
        p = (1.0 - self.lapse) * logistic(plate_px, self.px50, self.slope)
        if self.min_px is not None:
            p = np.where(np.asarray(plate_px, float) <= self.min_px, 0.0, p)
        return p


def motion_blur_factor(speed_mps: float, exposure_s: float, gsd_m: float) -> float:
    """Decode probability multiplier for motion blur of `speed*exposure/gsd` pixels (A: Gaussian)."""
    blur_px = speed_mps * exposure_s / max(gsd_m, 1e-6)
    return math.exp(-0.5 * (blur_px / 2.0) ** 2)


def thermal_snr(contrast: float, mean_tau: float, n_views: int, noise_sigma: float,
                clutter_sigma: float) -> float:
    """Integrated SNR after `n_views` distinct views with mean transmittance `mean_tau`.

    Integrated target contrast = contrast * mean_tau. Occluder clutter decorrelates across
    viewpoints and averages down; per-view noise = clutter * sqrt(tau(1-tau)) + sensor noise.
    """
    if n_views <= 0 or contrast <= 0:
        return 0.0
    t = min(max(mean_tau, 0.0), 1.0)
    per_view = clutter_sigma * math.sqrt(t * (1.0 - t)) + noise_sigma
    return contrast * t / (per_view / math.sqrt(n_views))


def thermal_p_detect(snr: float, z_threshold: float) -> float:
    return float(special.ndtr(snr - z_threshold))


def expected_views(footprint_along_m: float, speed_mps: float, rate_hz: float,
                   baseline_m: float) -> float:
    """Distinct views of a ground point during one pass (limited by frame rate and baseline)."""
    if speed_mps <= 1e-3:
        return 1.0
    t_in = footprint_along_m / speed_mps
    by_rate = t_in * rate_hz
    by_baseline = footprint_along_m / max(baseline_m, 1e-3)
    return max(1.0, min(by_rate, by_baseline))
