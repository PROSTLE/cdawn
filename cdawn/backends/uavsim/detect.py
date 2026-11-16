"""ArUco decoding and ground position for the organisers' markers (docs/10 §4, W1.4).

Dictionary and valid ids come from the manifest (`targets.marker`); the camera model comes from
the scenario's declared field of view and the frame's own size (docs/04 §2). No marker size,
image size or field of view is typed here.

Geometry (flat ground, S1): the gimbal holds the camera at nadir (pitch −90°, stabilised), and it
yaws with the vehicle. Pitching a forward-looking camera down by 90° about the body's right axis
makes image-right = body-right and image-up = body-forward. So a pixel (u, v) at height h above
the ground lies at

    forward = −(v − cy)·h/fy,   right = (u − cx)·h/fx

from the point under the camera, and in world ENU with vehicle yaw ψ (0 = east, CCW):

    x = x0 + forward·cos ψ + right·sin ψ,   y = y0 + forward·sin ψ − right·cos ψ

This convention was checked against the judges' truth in the W1.4 run (eval_results).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping

import numpy as np

from cdawn.autonomy.observations import MarkerObs
from cdawn.config.geometry import CameraModel


@dataclass
class MarkerDetection:
    marker_id: int
    centre_px: tuple[float, float]
    corners_px: np.ndarray                     # 4 x 2, OpenCV order (TL, TR, BR, BL of the marker)
    side_px: float                             # mean side length in pixels


class ArucoDecoder:
    """Decode one dictionary, keeping only the manifest's ids. Works with both OpenCV APIs:
    `cv2.aruco.ArucoDetector` (4.7+, the organisers' OpenCV 5.0 has only this) and the older
    `cv2.aruco.detectMarkers` function."""

    def __init__(self, dictionary: str, ids: tuple[int, ...] | list[int],
                 params: Mapping[str, Any] | None = None):
        import cv2

        self._cv2 = cv2
        aru = cv2.aruco
        const = "DICT_" + dictionary.upper()
        if not hasattr(aru, const):
            raise ValueError(f"OpenCV has no ArUco dictionary {const} (manifest says {dictionary!r})")
        self.dictionary_name = dictionary
        self._dict = aru.getPredefinedDictionary(getattr(aru, const))
        self._params = aru.DetectorParameters() if hasattr(aru, "DetectorParameters") \
            else aru.DetectorParameters_create()
        for k, v in (params or {}).items():
            if not hasattr(self._params, k):
                raise ValueError(f"unknown ArUco detector parameter {k!r}")
            setattr(self._params, k, v)
        self.ids = frozenset(int(i) for i in ids)
        self._detector = aru.ArucoDetector(self._dict, self._params) if hasattr(aru, "ArucoDetector") else None
        self.api = "ArucoDetector" if self._detector is not None else "detectMarkers"
        self.rejected_ids = 0                     # decoded ids that are not in the manifest

    def decode(self, gray: np.ndarray) -> list[MarkerDetection]:
        if self._detector is not None:
            corners, ids, _ = self._detector.detectMarkers(gray)
        else:
            corners, ids, _ = self._cv2.aruco.detectMarkers(gray, self._dict, parameters=self._params)
        out: list[MarkerDetection] = []
        if ids is None:
            return out
        for c, i in zip(corners, ids.flatten()):
            mid = int(i)
            if mid not in self.ids:
                self.rejected_ids += 1
                continue
            pts = np.asarray(c, dtype=float).reshape(4, 2)
            centre = pts.mean(axis=0)
            side = float(np.mean([np.linalg.norm(pts[k] - pts[(k + 1) % 4]) for k in range(4)]))
            out.append(MarkerDetection(mid, (float(centre[0]), float(centre[1])), pts, side))
        return out


def ground_point_nadir(camera: CameraModel, u: float, v: float, cam_pos_enu: tuple[float, float, float],
                       yaw_enu: float, ground_z: float) -> tuple[float, float]:
    """World (x, y) of pixel (u, v) for a nadir camera at `cam_pos_enu`, heading `yaw_enu`, flat
    ground at height `ground_z` (module docstring)."""
    h = cam_pos_enu[2] - ground_z
    if h <= 0:
        raise ValueError("camera at or below the ground")
    fwd = -(v - camera.cy) * h / camera.fy
    right = (u - camera.cx) * h / camera.fx
    c, s = math.cos(yaw_enu), math.sin(yaw_enu)
    return (cam_pos_enu[0] + fwd * c + right * s, cam_pos_enu[1] + fwd * s - right * c)


def marker_obs(drone: str, t: float, det: MarkerDetection, camera: CameraModel,
               cam_pos_enu: tuple[float, float, float], yaw_enu: float, ground_z: float,
               px_sigma: float, pose_sigma_m: float) -> MarkerObs:
    """A `MarkerObs` for the autonomy, with a 1-sigma position error from pixel and pose error."""
    xy = ground_point_nadir(camera, det.centre_px[0], det.centre_px[1], cam_pos_enu, yaw_enu, ground_z)
    h = cam_pos_enu[2] - ground_z
    sigma = math.hypot(camera.ground_m_per_px(h) * px_sigma, pose_sigma_m)
    return MarkerObs(drone, t, det.marker_id, xy, sigma, f"{drone}@{t:.2f}#m{det.marker_id}")
