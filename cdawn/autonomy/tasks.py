"""Task and plan types exchanged between the GCS brain and onboard agents."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Task:
    kind: str                                  # sweep | relay | confirm | return | hold
    key: str                                   # stable id: sector id, slot id, candidate id
    target: tuple[float, float]                # anchor point (x, y)
    waypoints: list[tuple[float, float]] = field(default_factory=list)
    agl_m: float | None = None                 # requested height above ground (sweep/confirm)
    band: str = "search"                       # search | relay | inbound (altitude layer)
    value: float = 0.0
    tethered: bool = True                      # False: beyond the deadline tether (store-and-forward search)


@dataclass
class Plan:
    drone: str
    version: int
    task: Task | None
    takeoff_clear: bool = False
    land_clear: bool = False
    known_sites: list[tuple[float, float]] = field(default_factory=list)
    known_ids: list[int] = field(default_factory=list)   # marker ids the GCS holds a report for
    params: dict = field(default_factory=dict)  # live R_SAFE, R_COMM, ... echoed to the agent
    roster: object = None                      # conveyor mode: the GCS's launch roster (conveyor.RosterMsg; 07 D99)
    bridge: object = None                      # conveyor mode: a spare's order to bridge a hole (bridge.Route; B04 step 2)
    excursion: object = None                   # conveyor mode: an order to search the area the line never reaches (B12)
    spine: object = None                       # spine mode (brief B16): a spare's order, the track it flies (spine.Track)
    # B05, B06 item 4: the reports whose image is complete at the GCS, by marker id and by position (a report with no
    # marker id); a drone stops re-sending a report only when its image is in, not when the report text is
    imaged_ids: list[int] = field(default_factory=list)
    imaged_sites: list[tuple[float, float]] = field(default_factory=list)
