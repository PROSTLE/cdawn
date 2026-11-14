"""Deadline-tethered market tasking (model M4) — joint selection of search sectors and relay slots.

Per planning cycle:
 1. Value each sector: V_s = sum over its cells of lambda_c * P_pass_c (expected new cues from
    one sweep), with P_pass from the measured-canopy-aware sensor model.
 2. Greedily add the sector with the best V_s / (1 + marginal relays), recomputing the backbone
    (relay.plan_backbone) each time, while relays + searchers fit the usable fleet.
 3. Assign drones to tasks with the Hungarian method on cost = travel time + energy term,
    discounted by `hysteresis` for a drone's current task, with infeasible (unaffordable) pairs
    excluded.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import linear_sum_assignment

from .maps import CanopyMap, CellGrid, IntensityMap
from .relay import Slot, plan_backbone
from .sensing import SensorSuite
from .tasks import Task

BIG = 1e9


@dataclass
class Sector:
    key: str
    x0: float
    x1: float
    y0: float
    y1: float
    sl: tuple                         # cell window
    value: float = 0.0
    agl_m: float = 0.0
    last_assigned_t: float = -1e9

    @property
    def centre(self) -> tuple[float, float]:
        return 0.5 * (self.x0 + self.x1), 0.5 * (self.y0 + self.y1)

    @property
    def half_diag(self) -> float:
        return 0.5 * math.hypot(self.x1 - self.x0, self.y1 - self.y0)


def make_sectors(extent, side: float, grid: CellGrid) -> list[Sector]:
    x0, x1, y0, y1 = extent
    nx = max(1, round((x1 - x0) / side))
    ny = max(1, round((y1 - y0) / side))
    sx, sy = (x1 - x0) / nx, (y1 - y0) / ny
    out = []
    for i in range(nx):
        for j in range(ny):
            a0, a1 = x0 + i * sx, x0 + (i + 1) * sx
            b0, b1 = y0 + j * sy, y0 + (j + 1) * sy
            ci0, ci1 = int((a0 - grid.x0) // grid.cell), int(math.ceil((a1 - grid.x0) / grid.cell))
            cj0, cj1 = int((b0 - grid.y0) // grid.cell), int(math.ceil((b1 - grid.y0) / grid.cell))
            out.append(Sector(key=f"S{i:02d}_{j:02d}", x0=a0, x1=a1, y0=b0, y1=b1,
                              sl=(slice(max(ci0, 0), min(ci1, grid.nx)), slice(max(cj0, 0), min(cj1, grid.ny)))))
    return out


def lawnmower(sec: Sector, spacing: float) -> list[tuple[float, float]]:
    """Boustrophedon along the longer side, lanes `spacing` apart, starting at the nearer end."""
    w, h = sec.x1 - sec.x0, sec.y1 - sec.y0
    pts = []
    if w >= h:
        n = max(1, math.ceil(h / spacing))
        for k in range(n):
            y = sec.y0 + (k + 0.5) * h / n
            row = [(sec.x0 + spacing * 0.25, y), (sec.x1 - spacing * 0.25, y)]
            pts += row if k % 2 == 0 else row[::-1]
    else:
        n = max(1, math.ceil(w / spacing))
        for k in range(n):
            x = sec.x0 + (k + 0.5) * w / n
            col = [(x, sec.y0 + spacing * 0.25), (x, sec.y1 - spacing * 0.25)]
            pts += col if k % 2 == 0 else col[::-1]
    return pts


def path_length(points: list[tuple[float, float]]) -> float:
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


@dataclass
class DroneView:
    """What the GCS believes about one drone (from delivered telemetry)."""
    name: str
    pos: tuple[float, float, float]
    on_pad: bool
    ready: bool                      # on pad, charged, healthy
    usable_s: float                  # endurance left after the return reserve (s)
    current_key: str | None
    current_kind: str | None


@dataclass
class Allocation:
    sectors: list[Sector]
    slots: list[Slot]
    assignment: dict[str, Task] = field(default_factory=dict)


def value_sectors(sectors: list[Sector], belief: IntensityMap, canopy: CanopyMap,
                  suite: SensorSuite, base_agl: float, clearance: float, speed: float,
                  type_weights: dict) -> None:
    gap = canopy.gap_estimate()
    lam = belief.lam
    top = canopy.top
    ground = canopy.ground
    cache: dict[float, np.ndarray] = {}
    for s in sectors:
        # height needed to clear the measured (or prior) canopy in this sector
        sub_top, sub_gr = top[s.sl], ground[s.sl]
        canopy_h = np.where(np.isnan(sub_top) | np.isnan(sub_gr), canopy.prior_canopy_m,
                            sub_top - np.where(np.isnan(sub_gr), 0.0, sub_gr))
        need = float(np.nanmax(canopy_h)) + clearance if canopy_h.size else base_agl
        agl = round(max(base_agl, need) / 2.5) * 2.5
        s.agl_m = agl
        if agl not in cache:
            cache[agl] = suite.p_pass(agl, speed, gap, type_weights)
        s.value = float(np.sum(lam[s.sl] * cache[agl][s.sl]))


def select(sectors: list[Sector], gcs_xy, capacity: int, spacing: float, r_comm: float,
           band: float, min_value: float, top_k: int, late_credit: float, scale_m: float,
           committed: set[str] | None = None) -> tuple[list[Sector], list[Slot], list[Sector]]:
    """Joint greedy over two ways to search a sector, scored as value per drone (docs/01 M4):

      tethered    value * 1            / (1 + marginal relays)   (report inside the deadline)
      untethered  value * late_credit  / 1 * distance discount     (store-and-forward, late)

    `late_credit` is the score share of a late report (02 §3). Sectors already being swept
    (`committed`) are kept first when still affordable, which damps relay churn."""
    chosen: list[Sector] = []
    unteth: list[Sector] = []
    slots: list[Slot] = []
    committed = committed or set()
    pool = sorted((s for s in sectors if s.value > min_value), key=lambda s: -s.value)

    def reach_of(s: Sector) -> float:
        return max(0.5 * r_comm, r_comm + band - s.half_diag)

    for s in [s for s in pool if s.key in committed]:
        trial = plan_backbone(gcs_xy, [c.centre for c in chosen + [s]], spacing, reach_of(s))
        if len(trial) + len(chosen) + len(unteth) + 1 <= capacity:
            chosen.append(s)
            slots = trial
            pool.remove(s)

    while pool and len(chosen) + len(unteth) + len(slots) < capacity:
        best, best_score, best_slots, best_mode = None, -1.0, None, None
        for s in pool[:top_k]:
            trial = plan_backbone(gcs_xy, [c.centre for c in chosen + [s]], spacing, reach_of(s))
            if len(trial) + len(chosen) + len(unteth) + 1 <= capacity:
                # marginal relays this sector costs. The greedy backbone can come out SHORTER with one
                # more anchor (it re-plans from scratch), so the difference is floored at 0: a
                # negative count made the divisor 0 and crashed the planner (07 D33)
                score = s.value / (1.0 + max(0, len(trial) - len(slots)))
                if score > best_score:
                    best, best_score, best_slots, best_mode = s, score, trial, "tethered"
            u_score = s.value * late_credit / (1.0 + math.dist(s.centre, gcs_xy) / scale_m)
            if u_score > best_score:
                best, best_score, best_slots, best_mode = s, u_score, slots, "untethered"
        if best is None:
            break
        if best_mode == "tethered":
            chosen.append(best)
            slots = best_slots
        else:
            unteth.append(best)
        pool.remove(best)
    return chosen, slots, unteth


def untethered_fill(sectors: list[Sector], chosen: list[Sector], n: int, gcs_xy, scale_m: float,
                    min_value: float) -> list[Sector]:
    """Sectors beyond the tether for drones left over: found late (store-and-forward) beats never.

    Ranked by value discounted with distance from the GCS (longer mule trips deliver later)."""
    if n <= 0:
        return []
    taken = {s.key for s in chosen}
    pool = [s for s in sectors if s.key not in taken and s.value > min_value]
    pool.sort(key=lambda s: -s.value / (1.0 + math.dist(s.centre, gcs_xy) / scale_m))
    return pool[:n]


def assign(drones: list[DroneView], tasks: list[Task], speed: float, takeoff_s: float,
           hysteresis: float, energy_weight: float, need_s: dict[str, float]) -> dict[str, Task]:
    if not drones or not tasks:
        return {}
    C = np.full((len(drones), len(tasks)), BIG)
    for i, d in enumerate(drones):
        for j, t in enumerate(tasks):
            travel = math.dist(d.pos[:2], t.target) / speed + (takeoff_s if d.on_pad else 0.0)
            required = travel + need_s.get(t.key, 0.0)
            if d.usable_s < required:
                continue
            cost = travel + energy_weight * travel
            if d.current_key == t.key:
                cost *= (1.0 - hysteresis)
            elif d.on_pad:
                cost += takeoff_s           # prefer drones already airborne
            C[i, j] = cost
    rows, cols = linear_sum_assignment(C)
    return {drones[i].name: tasks[j] for i, j in zip(rows, cols) if C[i, j] < BIG}
