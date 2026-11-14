"""Autonomy-side maps over the search area: cell grid, measured canopy, and the belief intensity.

Belief (model M3) is a PHD-style intensity field: lambda[c] = expected number of *undiscovered,
already-present* sites in cell c.
  * Negative look with per-pass detection probability P:  lambda <- lambda * (1 - P)
    (exact thinning for a Poisson field).
  * Births: the expected number of sites appearing in [t, t+dt] under the published timing rule
    (S12) is spread uniformly over the area (placement is area-uniform, S14).
  * A confirmed find removes the intensity around it and the total is capped at N - found.
"""

from __future__ import annotations

import math
import threading
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class CellGrid:
    x0: float
    y0: float
    cell: float
    nx: int
    ny: int

    @classmethod
    def over(cls, extent, cell_m: float) -> "CellGrid":
        x0, x1, y0, y1 = extent
        return cls(x0, y0, cell_m, int(math.ceil((x1 - x0) / cell_m)), int(math.ceil((y1 - y0) / cell_m)))

    @property
    def n(self) -> int:
        return self.nx * self.ny

    def centres(self) -> tuple[np.ndarray, np.ndarray]:
        xs = self.x0 + (np.arange(self.nx) + 0.5) * self.cell
        ys = self.y0 + (np.arange(self.ny) + 0.5) * self.cell
        return np.meshgrid(xs, ys, indexing="ij")

    def index(self, x: float, y: float) -> int | None:
        i = int((x - self.x0) // self.cell)
        j = int((y - self.y0) // self.cell)
        if 0 <= i < self.nx and 0 <= j < self.ny:
            return i * self.ny + j
        return None

    def ij(self, idx: int) -> tuple[int, int]:
        return idx // self.ny, idx % self.ny

    def centre(self, idx: int) -> tuple[float, float]:
        i, j = self.ij(idx)
        return self.x0 + (i + 0.5) * self.cell, self.y0 + (j + 0.5) * self.cell

    def window(self, x: float, y: float, r: float) -> tuple[slice, slice]:
        # clamp both ends into [0, n]: a point beyond the grid must give an EMPTY window. Unclamped,
        # a negative stop index is read by numpy as "from the end" and returns most of the grid.
        i0 = min(max(0, int((x - r - self.x0) // self.cell)), self.nx)
        i1 = max(i0, min(self.nx, int((x + r - self.x0) // self.cell) + 1))
        j0 = min(max(0, int((y - r - self.y0) // self.cell)), self.ny)
        j1 = max(j0, min(self.ny, int((y + r - self.y0) // self.cell) + 1))
        return slice(i0, i1), slice(j0, j1)

    def footprint_mask(self, x: float, y: float, heading: float, half_w: float, half_l: float,
                       X: np.ndarray, Y: np.ndarray) -> tuple[tuple[slice, slice], np.ndarray]:
        """Cells whose centres fall inside a rectangle centred at (x,y) aligned with `heading`."""
        r = math.hypot(half_w, half_l)
        sl = self.window(x, y, r)
        dx = X[sl] - x
        dy = Y[sl] - y
        c, s = math.cos(heading), math.sin(heading)
        along = dx * c + dy * s
        across = -dx * s + dy * c
        return sl, (np.abs(along) <= half_l) & (np.abs(across) <= half_w)


class CanopyMap:
    """What the swarm has *measured* with LiDAR (never truth): per-cell canopy top, ground, gap."""

    def __init__(self, grid: CellGrid, prior_gap: float, prior_canopy_m: float, prior_outside_m: float):
        self.grid = grid
        self.top = np.full((grid.nx, grid.ny), np.nan)
        self.ground = np.full((grid.nx, grid.ny), np.nan)
        self.gap = np.full((grid.nx, grid.ny), np.nan)
        self.prior_gap = prior_gap
        self.prior_canopy_m = prior_canopy_m
        # canopy assumed over ground the grid does not cover: the grid spans the search area only, so
        # this is the apron and the transit corridor (open ground, S2). Scenario value, not a literal.
        self.prior_outside_m = prior_outside_m
        self.lock = threading.Lock()

    def ingest(self, cells, top, ground, gap) -> None:
        if not cells:
            return
        idx = np.asarray(cells)
        i, j = idx // self.grid.ny, idx % self.grid.ny
        with self.lock:
            old = self.gap[i, j]
            g = np.asarray(gap)
            self.gap[i, j] = np.where(np.isnan(old), g, 0.5 * (old + g))
            self.top[i, j] = np.fmax(self.top[i, j], np.asarray(top))
            gr = np.asarray(ground)
            og = self.ground[i, j]
            self.ground[i, j] = np.where(np.isnan(og), gr, 0.5 * (og + gr))

    def gap_estimate(self) -> np.ndarray:
        return np.where(np.isnan(self.gap), self.prior_gap, self.gap)

    def known_fraction(self) -> float:
        return float(np.mean(~np.isnan(self.top)))

    def floor_z(self, x: float, y: float, radius: float, fallback_ground: float) -> float:
        """Highest obstacle top near (x,y). Measured cells use the LiDAR value, unmeasured cells
        inside the search area use ground + the forest canopy prior, and any part of the window
        beyond the search area uses ground + the outside prior."""
        sl = self.grid.window(x, y, radius)
        top = self.top[sl]
        gr = self.ground[sl]
        base = np.where(np.isnan(gr), fallback_ground, gr)
        est = np.where(np.isnan(top), base + self.prior_canopy_m, np.fmax(top, base))
        outside = fallback_ground + self.prior_outside_m
        if not est.size:
            return outside
        g = self.grid
        inside = (x - radius >= g.x0 and x + radius <= g.x0 + g.nx * g.cell
                  and y - radius >= g.y0 and y + radius <= g.y0 + g.ny * g.cell)
        return float(np.max(est)) if inside else max(float(np.max(est)), outside)

    def ground_z(self, x: float, y: float, fallback: float) -> float:
        idx = self.grid.index(x, y)
        if idx is None:
            return fallback
        i, j = self.grid.ij(idx)
        g = self.ground[i, j]
        return fallback if np.isnan(g) else float(g)


class IntensityMap:
    """PHD-style belief intensity over the grid (see module docstring)."""

    def __init__(self, grid: CellGrid, n_total: int, timing: dict):
        self.grid = grid
        self.n_total = n_total
        self.timing = timing
        self.found = 0
        self.lam = np.zeros((grid.nx, grid.ny))
        self._spawned_expect = 0.0
        self.lock = threading.Lock()
        self.births(0.0)

    def expected_spawned(self, t: float) -> float:
        """E[number of sites present by time t] under the published rule (S12)."""
        lo, hi = (int(v) for v in self.timing["at_start"])
        w0, w1 = (float(v) for v in self.timing["window_s"])
        n0 = 0.5 * (lo + hi)
        late = self.n_total - n0
        last_fixed = bool(self.timing.get("last_at_window_end", False))
        uniform_late = late - (1.0 if last_fixed else 0.0)
        frac = min(max((t - w0) / (w1 - w0), 0.0), 1.0)
        out = n0 + uniform_late * frac
        if last_fixed and t >= w1:
            out += 1.0
        return min(out, float(self.n_total))

    def births(self, t: float) -> float:
        e = self.expected_spawned(t)
        add = max(0.0, e - self._spawned_expect)
        self._spawned_expect = e
        if add > 0:
            with self.lock:
                self.lam += add / self.lam.size
                self._cap()
        return add

    def _cap(self) -> None:
        cap = max(self.n_total - self.found, 0)
        s = self.lam.sum()
        if s > cap and s > 0:
            self.lam *= cap / s

    def negative(self, sl, mask: np.ndarray, p_det: np.ndarray | float) -> None:
        with self.lock:
            sub = self.lam[sl]
            sub[mask] *= (1.0 - np.asarray(p_det if np.isscalar(p_det) else p_det[mask]))

    def confirm_found(self, x: float, y: float, radius: float) -> None:
        X, Y = self.grid.centres()
        with self.lock:
            self.found += 1
            near = np.hypot(X - x, Y - y) <= radius
            self.lam[near] = 0.0
            self._cap()

    def boost(self, x: float, y: float, radius: float, mass: float) -> None:
        """Operator-reported emergency region: add expected mass there (template §7)."""
        X, Y = self.grid.centres()
        with self.lock:
            near = np.hypot(X - x, Y - y) <= radius
            if near.any():
                self.lam[near] += mass / near.sum()

    def total(self) -> float:
        return float(self.lam.sum())
