"""Message and observation types. Owned by the autonomy; any backend (twin or uavsim) produces them.

These carry only what a real drone could know: its own state from its autopilot, what its own
sensors measured, and what arrives over the radio.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class OwnState:
    """The drone's own autopilot telemetry (MAVLink-equivalent)."""
    name: str
    t: float
    pos: tuple[float, float, float]        # ENU (m)
    vel: tuple[float, float, float]        # ENU (m/s)
    agl_m: float                           # rangefinder / LiDAR height above ground
    battery_frac: float
    battery_j: float
    on_ground: bool
    radio_ok: bool                         # its own radio is powered and healthy


@dataclass
class Beacon:
    """One-hop neighbour broadcast (position + velocity), used for onboard deconfliction."""
    name: str
    sysid: int
    pos: tuple[float, float, float]
    vel: tuple[float, float, float]
    t: float
    state: str = ""                         # sender's FSM state (apron coordination without the GCS)
    on_ground: bool = False                 # parked on its pad: not airborne traffic (judge rule S47)
    endurance_s: float = float("inf")       # sender's hover time left (its own battery report, 07 D40)


@dataclass
class MarkerObs:
    """RGB decode of a fiducial: identity is known."""
    drone: str
    t: float
    marker_id: int
    est_xy: tuple[float, float]
    sigma_m: float
    image_id: str


@dataclass
class CandidateObs:
    """A cue that something may be there; identity unknown. kind: plate | thermal | lidar."""
    drone: str
    t: float
    kind: str
    est_xy: tuple[float, float]
    sigma_m: float
    strength: float                         # plate px / thermal SNR / lidar return count
    image_id: str | None = None


@dataclass
class CanopyObs:
    """LiDAR measurement of belief cells: canopy top and ground (absolute m), gap fraction."""
    drone: str
    t: float
    cells: list[int]
    canopy_top: list[float]
    ground: list[float]
    gap: list[float]


@dataclass
class Packet:
    """A unit the network carries. kind: telemetry | coverage | report | image | candidate | canopy | plan."""
    kind: str
    src: str
    dst: str
    nbytes: int
    t_created: float
    payload: Any = None
    deadline: float | None = None
    pid: int = 0
    attempts: int = 0
    meta: dict = field(default_factory=dict)
