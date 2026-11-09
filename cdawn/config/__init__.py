"""The configuration layer: the single source of every environment-describing value (docs/04)."""

from .errors import ConfigError
from .loader import Scenario, load_scenario, SCENARIOS_DIR
from .params import EvalParams, LiveParams, load_params
from .manifest import Manifest, VehicleSpec, SensorSpec, parse_manifest, load_manifest_file
from .geometry import CameraModel

__all__ = [
    "ConfigError", "Scenario", "load_scenario", "SCENARIOS_DIR",
    "EvalParams", "LiveParams", "load_params",
    "Manifest", "VehicleSpec", "SensorSpec", "parse_manifest", "load_manifest_file",
    "CameraModel",
]
