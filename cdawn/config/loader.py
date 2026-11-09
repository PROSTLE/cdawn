"""Scenario loading: strict, dotted-key access, `extends:` inheritance, stable hashing.

Values are never defaulted silently: `Scenario.get("a.b")` raises ConfigError naming the key and
the file when it is absent. The only way to have an optional value is `Scenario.opt(key, default)`,
which callers use only for genuinely optional features (documented at the call site).
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml

from .errors import ConfigError

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCENARIOS_DIR = PROJECT_ROOT / "scenarios"


def _deep_merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def _read_yaml(path: Path, chain: tuple[Path, ...] = ()) -> tuple[dict, list[str]]:
    if path in chain:
        raise ConfigError("extends", str(path), "circular inheritance")
    if not path.exists():
        raise ConfigError("<file>", str(path), "file not found")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ConfigError("<root>", str(path), "top level must be a mapping")
    sources = [str(path)]
    parent = data.pop("extends", None)
    if parent:
        base, base_sources = _read_yaml((path.parent / parent).resolve(), chain + (path,))
        data = _deep_merge(base, data)
        sources = base_sources + sources
    return data, sources


class Scenario:
    """A loaded scenario. Read with get('dotted.key'); every miss names the key and file."""

    def __init__(self, data: dict, sources: list[str]):
        self._data = data
        self.sources = sources
        self.name: str = self.get("name")

    @property
    def source(self) -> str:
        return " <- ".join(reversed(self.sources))

    def get(self, key: str) -> Any:
        node: Any = self._data
        for part in key.split("."):
            if not isinstance(node, dict) or part not in node:
                raise ConfigError(key, self.source)
            node = node[part]
        return node

    def opt(self, key: str, default: Any) -> Any:
        try:
            return self.get(key)
        except ConfigError:
            return default

    def num(self, key: str) -> float:
        v = self.get(key)
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ConfigError(key, self.source, f"expected a number, got {v!r}")
        return float(v)

    def section(self, key: str) -> dict:
        v = self.get(key)
        if not isinstance(v, dict):
            raise ConfigError(key, self.source, "expected a mapping")
        return copy.deepcopy(v)

    def with_overrides(self, overrides: dict) -> "Scenario":
        return Scenario(_deep_merge(self._data, overrides), self.sources + ["<overrides>"])

    def as_dict(self) -> dict:
        return copy.deepcopy(self._data)

    def sha256(self) -> str:
        blob = json.dumps(self._data, sort_keys=True, default=str).encode()
        return hashlib.sha256(blob).hexdigest()


REQUIRED_KEYS = [
    "name", "mission.duration_s", "mission.sim_dt_s", "mission.plan_period_s",
    "world.extent_enu", "world.origin", "world.raster_m", "world.terrain.relief_m",
    "world.gcs.pose_enu", "world.gcs.pads.rows", "world.gcs.pads.cols", "world.gcs.pads.spacing_m",
    "forest.stems_per_ha", "forest.species", "forest.optics.leaf_projection_G",
    "forest.optics.clumping_omega", "forest.canopy_prior_max_m",
    "sites.count", "sites.types", "sites.timing.window_s", "sites.timing.at_start",
    "fleet.count", "vehicle.v_max_mps", "vehicle.power.rotor_radius_m",
    "sensors.rgb.width_px", "sensors.rgb.hfov_rad", "sensors.rgb.decode_calibration",
    "comms.r_comm_ceiling_m", "comms.report_deadline_s", "belief.cell_m",
    "policy.search_agl_m", "health.heartbeat_timeout_s", "scoring.priority",
]


def load_scenario(name_or_path: str | Path) -> Scenario:
    """Load `scenarios/<name>.yaml` (or an explicit path) and validate the required keys."""
    p = Path(name_or_path)
    if not p.suffix:
        p = SCENARIOS_DIR / f"{p}.yaml"
    data, sources = _read_yaml(p.resolve())
    sc = Scenario(data, sources)
    for key in REQUIRED_KEYS:
        sc.get(key)
    ext = sc.get("world.extent_enu")
    if not (isinstance(ext, list) and len(ext) == 4 and ext[0] < ext[1] and ext[2] < ext[3]):
        raise ConfigError("world.extent_enu", sc.source, "expected [xmin, xmax, ymin, ymax]")
    shares = sum(float(s["share"]) for s in sc.get("forest.species"))
    if abs(shares - 1.0) > 1e-3:
        raise ConfigError("forest.species[].share", sc.source, f"shares sum to {shares}, not 1")
    return sc
