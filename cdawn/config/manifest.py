"""Manifest parsing — the contract between a simulator and our autonomy (ledger S9).

The same parser reads the real uavsim manifest (`/tmp/uavsim/rescue/manifest.json`, schema v4)
and the manifest our twin writes. Unknown keys are preserved, never rejected. The manifest never
contains site positions (S9); nothing here may ever accept them.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .errors import ConfigError

MANIFEST_ENV = "CDAWN_MANIFEST"
UAVSIM_DEFAULT_MANIFEST = Path("/tmp/uavsim/rescue/manifest.json")   # S9


@dataclass(frozen=True)
class SensorSpec:
    kind: str                        # camera.rgb | camera.thermal | lidar | ...
    topic: str | None                # ROS topic when the backend is uavsim
    rate_hz: float | None
    params: dict[str, Any] = field(default_factory=dict)   # resolution, fov, ... when declared


@dataclass(frozen=True)
class VehicleSpec:
    name: str
    sysid: int
    spawn_enu: tuple[float, float, float, float]    # x, y, z, yaw
    mavlink: str | None
    extra_out: tuple[str, ...]
    sensors: tuple[SensorSpec, ...]

    def sensor(self, kind: str) -> SensorSpec | None:
        return next((s for s in self.sensors if s.kind == kind), None)


@dataclass(frozen=True)
class Manifest:
    world_name: str
    origin: dict[str, float]
    extent_enu: tuple[float, float, float, float]   # xmin, xmax, ymin, ymax
    gcs_pose_enu: tuple[float, float, float]
    pad_count: int
    roi_count: int
    marker_dictionary: str
    marker_size_m: float
    marker_ids: tuple[int, ...]
    vehicles: tuple[VehicleSpec, ...]
    source: str
    sha256: str
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def width_m(self) -> float:
        return self.extent_enu[1] - self.extent_enu[0]

    @property
    def height_m(self) -> float:
        return self.extent_enu[3] - self.extent_enu[2]

    def sensor_kinds(self) -> set[str]:
        """Every sensor kind some vehicle carries (05 W3.1): the autonomy plans with these."""
        return {s.kind for v in self.vehicles for s in v.sensors}

    def vehicle(self, name: str) -> VehicleSpec:
        for v in self.vehicles:
            if v.name == name:
                return v
        raise KeyError(name)


def _req(d: dict, path: str, source: str) -> Any:
    node: Any = d
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            raise ConfigError(f"manifest.{path}", source)
        node = node[part]
    return node


FORBIDDEN_KEYS = ("rois", "ground_truth", "sites")    # S9/S17: positions must never arrive here


def parse_manifest(data: dict, source: str = "<dict>") -> Manifest:
    targets = _req(data, "targets", source)
    for bad in FORBIDDEN_KEYS:
        if isinstance(targets, dict) and bad in targets and isinstance(targets[bad], list):
            raise ConfigError(f"manifest.targets.{bad}", source,
                              "site positions present: refusing (fair play, S17)")
    ext = _req(data, "roi.mission_extent_enu", source)
    if len(ext) != 4:
        raise ConfigError("manifest.roi.mission_extent_enu", source, "need 4 numbers")
    gcs = _req(data, "gcs.pose_enu", source)
    vehicles = []
    for i, v in enumerate(_req(data, "vehicles", source)):
        vs = f"{source}#vehicles[{i}]"
        spawn = _req(v, "spawn.enu", vs)
        sensors = []
        for s in (v.get("capabilities", {}) or {}).get("sensors", []) or []:
            ros = s.get("ros") or {}
            params = {k: val for k, val in s.items() if k not in ("kind", "ros", "rate_hz")}
            sensors.append(SensorSpec(kind=s.get("kind", "unknown"), topic=ros.get("topic"),
                                      rate_hz=s.get("rate_hz"), params=params))
        eps = v.get("endpoints", {}) or {}
        vehicles.append(VehicleSpec(
            name=_req(v, "name", vs), sysid=int(_req(v, "sysid", vs)),
            spawn_enu=(float(spawn[0]), float(spawn[1]), float(spawn[2]),
                       float(spawn[5]) if len(spawn) > 5 else 0.0),
            mavlink=eps.get("mavlink"), extra_out=tuple(eps.get("extra_out", []) or []),
            sensors=tuple(sensors)))
    if not vehicles:
        raise ConfigError("manifest.vehicles", source, "no vehicles declared")
    marker = _req(data, "targets.marker", source)
    blob = json.dumps(data, sort_keys=True, default=str).encode()
    known = {"world", "roi", "gcs", "targets", "vehicles"}
    return Manifest(
        world_name=str(_req(data, "world.name", source)),
        origin=dict(_req(data, "world.origin", source)),
        extent_enu=tuple(float(x) for x in ext),
        gcs_pose_enu=(float(gcs[0]), float(gcs[1]), float(gcs[2])),
        pad_count=int(_req(data, "gcs.pads", source)),
        roi_count=int(_req(data, "targets.roi_count", source)),
        marker_dictionary=str(_req(marker, "dictionary", source + "#targets.marker")),
        marker_size_m=float(_req(marker, "size_m", source + "#targets.marker")),
        marker_ids=tuple(int(x) for x in _req(marker, "ids", source + "#targets.marker")),
        vehicles=tuple(vehicles), source=source, sha256=hashlib.sha256(blob).hexdigest(),
        extra={k: v for k, v in data.items() if k not in known})


def load_manifest_file(path: str | Path | None = None) -> Manifest:
    """Read a manifest JSON: explicit path, then $CDAWN_MANIFEST, then the uavsim default (S9)."""
    p = Path(path or os.environ.get(MANIFEST_ENV) or UAVSIM_DEFAULT_MANIFEST)
    if not p.exists():
        raise ConfigError("<file>", str(p), "manifest not found (is the simulator up?)")
    return parse_manifest(json.loads(p.read_text(encoding="utf-8")), str(p))
