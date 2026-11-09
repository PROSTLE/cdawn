"""Camera and coverage geometry as functions of altitude — never stored numbers (docs/04 §2).

Check values (tests only): 640 px at 2.0 rad HFOV gives fx ~ 205.5 px; nadir footprint width
~ 3.115 x altitude (manual table S15: 20 m -> 62 m).
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class CameraModel:
    """Pinhole model with square pixels and a centred principal point.

    `source` records where the intrinsics came from: 'camera_info' (measured, preferred) or
    'declared_fov' (derived from declared width/height/HFOV) — written into provenance.
    """

    width_px: int
    height_px: int
    fx: float
    fy: float
    cx: float
    cy: float
    source: str

    @classmethod
    def from_fov(cls, width_px: int, height_px: int, hfov_rad: float) -> "CameraModel":
        fx = (width_px / 2.0) / math.tan(hfov_rad / 2.0)
        return cls(width_px, height_px, fx, fx, width_px / 2.0, height_px / 2.0, "declared_fov")

    @classmethod
    def from_camera_info(cls, width_px: int, height_px: int, k: list[float]) -> "CameraModel":
        return cls(width_px, height_px, k[0], k[4], k[2], k[5], "camera_info")

    @property
    def hfov_rad(self) -> float:
        return 2.0 * math.atan((self.width_px / 2.0) / self.fx)

    @property
    def vfov_rad(self) -> float:
        return 2.0 * math.atan((self.height_px / 2.0) / self.fy)

    def footprint_m(self, agl_m: float) -> tuple[float, float]:
        """Nadir ground footprint (across-track width, along-track length) in metres."""
        return (self.width_px * agl_m / self.fx, self.height_px * agl_m / self.fy)

    def ground_m_per_px(self, range_m: float) -> float:
        return range_m / self.fx

    def object_px(self, size_m: float, range_m: float) -> float:
        """Apparent size in pixels of an object of `size_m` at slant range `range_m`."""
        return size_m * self.fx / max(range_m, 1e-6)

    def lane_spacing_m(self, agl_m: float, overlap: float) -> float:
        return self.footprint_m(agl_m)[0] * (1.0 - overlap)


def lane_count(span_m: float, spacing_m: float) -> int:
    return max(1, math.ceil(span_m / max(spacing_m, 1e-6)))


def marker_cell_px(camera: CameraModel, marker_size_m: float, bits_per_side: int,
                   range_m: float) -> float:
    """Pixels per ArUco cell: the marker has bits_per_side data cells plus a 1-cell border each side."""
    return camera.object_px(marker_size_m, range_m) / (bits_per_side + 2)
