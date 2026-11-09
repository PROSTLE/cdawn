"""The evaluators' parameters (ledger S22) and their live, operator-adjustable form.

`params.yaml` holds R_SAFE (m), R_COMM (m) and T_MAX_BATTERY (min). The organisers state they will
change these during evaluation, so they are read at start-up and may be overridden live from the
console; R_COMM is always clamped to the scenario's ceiling (S21, conflict C2).
"""

from __future__ import annotations

import os
import threading
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .errors import ConfigError
from .loader import SCENARIOS_DIR

PARAMS_ENV = "CDAWN_PARAMS"
REQUIRED = ("R_SAFE", "R_COMM", "T_MAX_BATTERY")


@dataclass(frozen=True)
class EvalParams:
    r_safe_m: float
    r_comm_m: float
    t_max_battery_s: float
    source: str


def load_params(path: str | Path | None = None) -> EvalParams:
    """Resolve the params file: explicit path, then $CDAWN_PARAMS, then scenarios/params.yaml."""
    if path is None:
        path = os.environ.get(PARAMS_ENV) or (SCENARIOS_DIR / "params.yaml")
    p = Path(path)
    if not p.exists():
        raise ConfigError("<file>", str(p), "params file not found")
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    for k in REQUIRED:
        if k not in data:
            raise ConfigError(k, str(p))
        if isinstance(data[k], bool) or not isinstance(data[k], (int, float)) or data[k] <= 0:
            raise ConfigError(k, str(p), f"must be a positive number, got {data[k]!r}")
    return EvalParams(r_safe_m=float(data["R_SAFE"]), r_comm_m=float(data["R_COMM"]),
                      t_max_battery_s=float(data["T_MAX_BATTERY"]) * 60.0, source=str(p))


@dataclass
class LiveParams:
    """Thread-safe, mutable parameters the console may change mid-run (S25, S26)."""

    r_safe_m: float
    r_comm_m: float
    t_max_battery_s: float
    r_comm_ceiling_m: float
    ber: float = 0.0                      # operator BER slider, 0..1 (S25)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    version: int = 0

    @classmethod
    def from_eval(cls, ep: EvalParams, r_comm_ceiling_m: float) -> "LiveParams":
        return cls(r_safe_m=ep.r_safe_m, r_comm_m=min(ep.r_comm_m, r_comm_ceiling_m),
                   t_max_battery_s=ep.t_max_battery_s, r_comm_ceiling_m=r_comm_ceiling_m)

    def set(self, name: str, value: float) -> float:
        """Apply an override with clamping; returns the value actually set."""
        with self._lock:
            if name == "r_comm_m":
                value = max(1.0, min(float(value), self.r_comm_ceiling_m))
            elif name == "ber":
                value = max(0.0, min(float(value), 1.0))
            elif name in ("r_safe_m", "t_max_battery_s"):
                value = max(1.0, float(value))
            else:
                raise KeyError(name)
            setattr(self, name, value)
            self.version += 1
            return value

    def snapshot(self) -> dict:
        with self._lock:
            return {"r_safe_m": self.r_safe_m, "r_comm_m": self.r_comm_m,
                    "t_max_battery_s": self.t_max_battery_s, "ber": self.ber,
                    "r_comm_ceiling_m": self.r_comm_ceiling_m, "version": self.version}
