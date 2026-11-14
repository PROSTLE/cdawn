"""Procedural world: terrain, forest, canopy optics rasters and site layout (model M1).

Ground truth lives here. Construction is deterministic in (scenario, seed).

Canopy optics (ledger S40): each crown is a turbid medium with leaf area density u (m^2/m^3).
A ray crossing a crown over a chord l is attenuated by exp(-G * Omega * u * l), with G the leaf
projection function (0.5 for a spherical leaf-angle distribution) and Omega the clumping index.
Overlapping crowns are merged per raster column into one interval [bottom, top] carrying the
summed optical depth, which is exact for isolated crowns and conservative for overlaps.

Tree heights (ledger S41): truncated Weibull per species via inverse-CDF sampling on
[F(min), F(max)], so bounds never pile up probability mass. Crown radius follows height
(allometry: radius = per_height * h, clipped).

Site rules mirror uavsim (S12, S14): ids map to types by id % len(types); >= min_separation
between plates; edge margin; 1-3 present at t = 0, the rest uniform in the window, the last at
the window end. `under_canopy_fraction` (C5) places that share of plates beneath crowns.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field

import numpy as np
from scipy import ndimage

from ..config.errors import ConfigError
from ..config.loader import Scenario


# ----------------------------------------------------------------------------- data classes

@dataclass
class Site:
    index: int
    marker_id: int
    type: str
    x: float
    y: float
    z: float
    appear_s: float
    under_canopy: bool
    vertical_transmittance: float
    emergency: bool = False          # injected by the operator mid-run (template §7)


@dataclass
class Forest:
    x: np.ndarray
    y: np.ndarray
    z0: np.ndarray            # ground elevation at trunk
    height: np.ndarray        # tree height above its ground
    crown_r: np.ndarray
    crown_depth: np.ndarray
    lad: np.ndarray
    species: np.ndarray       # index into species list
    species_names: list[str]
    species_shapes: list[str]

    def __len__(self) -> int:
        return len(self.x)


@dataclass
class Grid:
    x0: float
    y0: float
    res: float
    nx: int
    ny: int

    def ij(self, x, y):
        i = np.clip(((np.asarray(x) - self.x0) / self.res).astype(int), 0, self.nx - 1)
        j = np.clip(((np.asarray(y) - self.y0) / self.res).astype(int), 0, self.ny - 1)
        return i, j

    def centres(self) -> tuple[np.ndarray, np.ndarray]:
        xs = self.x0 + (np.arange(self.nx) + 0.5) * self.res
        ys = self.y0 + (np.arange(self.ny) + 0.5) * self.res
        return xs, ys


@dataclass
class World:
    scenario_name: str
    seed: int
    extent: tuple[float, float, float, float]
    grid: Grid
    ground: np.ndarray            # [nx, ny] absolute ground elevation (m, local)
    canopy_top: np.ndarray        # [nx, ny] absolute canopy top (== ground where no crown)
    crown_bottom: np.ndarray      # [nx, ny] absolute crown bottom (inf where no crown)
    optical_depth: np.ndarray     # [nx, ny] summed G*Omega*u*vertical_chord
    k_ext: float                  # G * Omega
    forest: Forest
    sites: list[Site]
    gcs_pose: tuple[float, float, float]
    pads: list[tuple[float, float, float]]
    pad_radius_m: float
    meta: dict = field(default_factory=dict)

    # ---- point queries (twin-side truth; the autonomy never calls these) -----
    def ground_z(self, x: float, y: float) -> float:
        i, j = self.grid.ij(x, y)
        return float(self.ground[i, j])

    def canopy_z(self, x: float, y: float) -> float:
        i, j = self.grid.ij(x, y)
        return float(self.canopy_top[i, j])

    def vertical_transmittance(self, x: float, y: float) -> float:
        i, j = self.grid.ij(x, y)
        return float(np.exp(-self.optical_depth[i, j]))

    def ray_transmittance(self, a: np.ndarray, b: np.ndarray, step_m: float | None = None) -> float:
        """Beer–Lambert transmittance along the segment a->b (3D, metres) through crown volumes."""
        a = np.asarray(a, float)
        b = np.asarray(b, float)
        d = b - a
        length = float(np.linalg.norm(d))
        if length < 1e-6:
            return 1.0
        step = step_m or self.grid.res * 0.75
        n = max(2, int(length / step))
        t = (np.arange(n) + 0.5) / n
        pts = a[None, :] + t[:, None] * d[None, :]
        i, j = self.grid.ij(pts[:, 0], pts[:, 1])
        top = self.canopy_top[i, j]
        bot = self.crown_bottom[i, j]
        inside = (pts[:, 2] <= top) & (pts[:, 2] >= bot)
        if not inside.any():
            return 1.0
        chord = np.maximum(top - bot, 1e-3)
        density = self.optical_depth[i, j] / chord          # optical depth per metre in column
        tau_depth = float(np.sum(density[inside]) * (length / n))
        return math.exp(-tau_depth)

    def terrain_blocks(self, a: np.ndarray, b: np.ndarray) -> bool:
        """True if the ground rises above the straight segment a->b (radio line of sight)."""
        a = np.asarray(a, float)
        b = np.asarray(b, float)
        length = float(np.linalg.norm(b[:2] - a[:2]))
        n = max(2, int(length / (self.grid.res * 2)))
        t = (np.arange(1, n)) / n
        pts = a[None, :] + t[:, None] * (b - a)[None, :]
        i, j = self.grid.ij(pts[:, 0], pts[:, 1])
        return bool(np.any(self.ground[i, j] > pts[:, 2]))

    def in_extent(self, x: float, y: float) -> bool:
        x0, x1, y0, y1 = self.extent
        return x0 <= x <= x1 and y0 <= y <= y1

    def fingerprint(self) -> str:
        h = hashlib.sha256()
        for arr in (self.ground, self.canopy_top, self.optical_depth):
            h.update(np.ascontiguousarray(arr.astype(np.float32)).tobytes())
        h.update(repr([(s.marker_id, round(s.x, 2), round(s.y, 2), s.appear_s)
                       for s in self.sites]).encode())
        return h.hexdigest()


# ----------------------------------------------------------------------------- generation

def _fbm(grid: Grid, rng: np.random.Generator, base_wavelength: float, octaves: int,
         persistence: float) -> np.ndarray:
    """Fractal value noise in [0, 1] on the grid (sum of cubic-interpolated random lattices)."""
    xs, ys = grid.centres()
    total = np.zeros((grid.nx, grid.ny))
    amp, norm = 1.0, 0.0
    for o in range(octaves):
        wl = base_wavelength / (2 ** o)
        nxl = int(math.ceil((xs[-1] - xs[0]) / wl)) + 4
        nyl = int(math.ceil((ys[-1] - ys[0]) / wl)) + 4
        lattice = rng.random((nxl, nyl))
        ci = (xs - xs[0]) / wl + 1.0
        cj = (ys - ys[0]) / wl + 1.0
        CI, CJ = np.meshgrid(ci, cj, indexing="ij")
        total += amp * ndimage.map_coordinates(lattice, [CI, CJ], order=3, mode="nearest")
        norm += amp
        amp *= persistence
    total /= norm
    lo, hi = total.min(), total.max()
    return (total - lo) / (hi - lo) if hi > lo else np.zeros_like(total)


def _truncated_weibull(rng, n, k, lam, lo, hi) -> np.ndarray:
    F = lambda h: 1.0 - np.exp(-(h / lam) ** k)
    u = rng.uniform(F(lo), F(hi), size=n)
    return lam * (-np.log1p(-u)) ** (1.0 / k)


def _pads(sc: Scenario) -> tuple[list[tuple[float, float, float]], float]:
    gx, gy, gz = (float(v) for v in sc.get("world.gcs.pose_enu")[:3])
    rows = int(sc.get("world.gcs.pads.rows"))
    cols = int(sc.get("world.gcs.pads.cols"))
    s = sc.num("world.gcs.pads.spacing_m")
    pads = []
    for row in range(rows):                      # same ordering as uavsim site.py (S2)
        for col in range(cols):
            x = gx + (rows - 1 - row) * s - (rows - 1) * s / 2.0
            y = gy + (col - (cols - 1) / 2.0) * s
            pads.append((x, y, gz))
    return pads, sc.num("world.gcs.pads.radius_m")


def build_world(sc: Scenario, seed: int) -> World:
    rng = np.random.default_rng(seed)
    x0, x1, y0, y1 = (float(v) for v in sc.get("world.extent_enu"))
    pads, pad_r = _pads(sc)
    gx, gy, _ = (float(v) for v in sc.get("world.gcs.pose_enu")[:3])
    res = sc.num("world.raster_m")
    margin = 4 * sc.num("world.gcs.pads.spacing_m") + 30.0
    gx0 = min(x0, min(p[0] for p in pads) - margin)
    gx1 = max(x1, max(p[0] for p in pads) + margin)
    gy0 = min(y0, min(p[1] for p in pads) - margin)
    gy1 = max(y1, max(p[1] for p in pads) + margin)
    grid = Grid(gx0, gy0, res, int(math.ceil((gx1 - gx0) / res)), int(math.ceil((gy1 - gy0) / res)))
    xs, ys = grid.centres()
    X, Y = np.meshgrid(xs, ys, indexing="ij")

    # terrain: fBm, then the GCS apron flattened to its local mean (a drone pad must be level).
    # Optional ridged component (world.terrain.ridge_weight, default 0 = plain fBm): a second fBm
    # field folded about its mid-level, 1 - |2n - 1|, puts crests where that field crosses 0.5 and
    # valley floors between them, so the relief reads as ridgelines and drainage instead of smooth
    # domes. The blend is renormalised so relief_m stays the peak-to-trough range.
    relief = sc.num("world.terrain.relief_m")
    if relief > 0:
        wavelength = sc.num("world.terrain.base_wavelength_m")
        octaves = int(sc.get("world.terrain.octaves"))
        persistence = sc.num("world.terrain.persistence")
        shape = _fbm(grid, rng, wavelength, octaves, persistence)
        ridge_w = float(sc.opt("world.terrain.ridge_weight", 0.0))
        if not 0.0 <= ridge_w <= 1.0:
            raise ConfigError("world.terrain.ridge_weight", sc.source, f"expected 0..1, got {ridge_w!r}")
        if ridge_w > 0:
            folded = 1.0 - np.abs(2.0 * _fbm(grid, rng, wavelength, octaves, persistence) - 1.0)
            shape = (1.0 - ridge_w) * shape + ridge_w * folded
            shape = (shape - shape.min()) / max(float(np.ptp(shape)), 1e-12)
        ground = relief * shape
    else:
        ground = np.zeros((grid.nx, grid.ny))
    apron_r = math.dist((gx, gy), (pads[0][0], pads[0][1])) + 3 * sc.num("world.gcs.pads.spacing_m")
    d_apron = np.hypot(X - gx, Y - gy)
    apron_level = float(ground[d_apron < apron_r].mean()) if relief > 0 else 0.0
    blend = np.clip((d_apron - apron_r) / (2 * apron_r), 0.0, 1.0)
    ground = apron_level + (ground - apron_level) * blend
    ground -= apron_level                                  # apron at local z = 0
    pads = [(p[0], p[1], 0.0) for p in pads]

    # forest: count from density over the area, clearings from a low-frequency mask
    area_ha = (x1 - x0) * (y1 - y0) / 1e4
    n_trees = int(round(sc.num("forest.stems_per_ha") * area_ha))
    clear_frac = float(sc.opt("forest.clearings.fraction", 0.0))
    in_ext = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
    clearing = np.zeros_like(ground, dtype=bool)
    if clear_frac > 0:
        mask = _fbm(grid, rng, sc.num("forest.clearings.wavelength_m"), 2, 0.5)
        clearing = mask > np.quantile(mask[in_ext], 1.0 - clear_frac)
    species = sc.get("forest.species")
    shares = np.array([float(s["share"]) for s in species])
    tx, ty = [], []
    while len(tx) < n_trees:                               # rejection: not in a clearing
        cx = rng.uniform(x0, x1, size=n_trees)
        cy = rng.uniform(y0, y1, size=n_trees)
        i, j = grid.ij(cx, cy)
        keep = ~clearing[i, j]
        tx.extend(cx[keep].tolist())
        ty.extend(cy[keep].tolist())
    tx = np.array(tx[:n_trees])
    ty = np.array(ty[:n_trees])
    counts = np.round(shares / shares.sum() * n_trees).astype(int)     # exact counts per species
    counts[np.argmax(shares)] += n_trees - counts.sum()
    sp = rng.permutation(np.repeat(np.arange(len(species)), counts))
    height = np.empty(n_trees)
    crown_r = np.empty(n_trees)
    depth = np.empty(n_trees)
    lad = np.empty(n_trees)
    for k, s in enumerate(species):
        m = sp == k
        hw = s["height_weibull"]
        height[m] = _truncated_weibull(rng, int(m.sum()), float(hw["k"]), float(hw["lambda_m"]),
                                       float(hw["min_m"]), float(hw["max_m"]))
        cr = s["crown_radius"]
        crown_r[m] = np.clip(float(cr["per_height"]) * height[m], float(cr["min_m"]), float(cr["max_m"]))
        depth[m] = float(s["crown_depth_fraction"]) * height[m]
        lad[m] = float(s["leaf_area_density"])
    ti, tj = grid.ij(tx, ty)
    z0 = ground[ti, tj]
    forest = Forest(tx, ty, z0, height, crown_r, depth, lad, sp,
                    [s["name"] for s in species], [s["shape"] for s in species])

    # canopy optics rasters
    k_ext = sc.num("forest.optics.leaf_projection_G") * sc.num("forest.optics.clumping_omega")
    canopy_top = ground.copy()
    crown_bottom = np.full_like(ground, np.inf)
    optical = np.zeros_like(ground)
    for t in range(n_trees):
        R = crown_r[t]
        w = int(math.ceil(R / res)) + 1
        i0, j0 = ti[t], tj[t]
        ia, ib = max(0, i0 - w), min(grid.nx, i0 + w + 1)
        ja, jb = max(0, j0 - w), min(grid.ny, j0 + w + 1)
        rho = np.hypot(X[ia:ib, ja:jb] - tx[t], Y[ia:ib, ja:jb] - ty[t]) / R
        inside = rho < 1.0
        if not inside.any():
            continue
        D = depth[t]
        top_abs = z0[t] + height[t]
        base_abs = top_abs - D
        if forest.species_shapes[sp[t]] == "cone":
            col_top = top_abs - rho * D
            chord = D * (1.0 - rho)
            col_bot = np.full_like(rho, base_abs)
        else:  # ellipsoid
            half = 0.5 * D * np.sqrt(np.clip(1.0 - rho ** 2, 0.0, 1.0))
            centre = base_abs + 0.5 * D
            col_top = centre + half
            col_bot = centre - half
            chord = 2.0 * half
        sub_top = canopy_top[ia:ib, ja:jb]
        sub_bot = crown_bottom[ia:ib, ja:jb]
        sub_od = optical[ia:ib, ja:jb]
        sub_top[inside] = np.maximum(sub_top[inside], col_top[inside])
        sub_bot[inside] = np.minimum(sub_bot[inside], col_bot[inside])
        sub_od[inside] += k_ext * lad[t] * chord[inside]

    # sites
    sites = _place_sites(sc, rng, grid, ground, canopy_top, optical, forest, (x0, x1, y0, y1))

    return World(scenario_name=sc.name, seed=seed, extent=(x0, x1, y0, y1), grid=grid,
                 ground=ground, canopy_top=canopy_top, crown_bottom=crown_bottom,
                 optical_depth=optical, k_ext=k_ext, forest=forest, sites=sites,
                 gcs_pose=(gx, gy, 0.0), pads=pads, pad_radius_m=pad_r,
                 meta={"n_trees": n_trees, "clearing_fraction": clear_frac,
                       "canopy_max_m": float(np.max(canopy_top - ground))})


def _place_sites(sc, rng, grid, ground, canopy_top, optical, forest, ext) -> list[Site]:
    x0, x1, y0, y1 = ext
    n = int(sc.get("sites.count"))
    types = list(sc.get("sites.types"))
    first_id = int(sc.opt("sites.first_marker_id", 0))
    sep = sc.num("sites.min_separation_m")
    edge = sc.num("sites.edge_margin_m") + sc.num("sites.plate_size_m") / 2.0
    n_under = int(round(float(sc.get("sites.under_canopy_fraction")) * n))
    half_diag = sc.num("sites.plate_size_m") / math.sqrt(2.0)
    under_flags = [True] * n_under + [False] * (n - n_under)
    rng.shuffle(under_flags)
    placed: list[tuple[float, float]] = []
    sites: list[Site] = []

    def clear_of_canopy(x, y) -> bool:
        r = half_diag + 1.0
        for dx in (-r, 0, r):
            for dy in (-r, 0, r):
                i, j = grid.ij(x + dx, y + dy)
                if optical[i, j] > 0:
                    return False
        return True

    for idx in range(n):
        for _ in range(20000):
            if under_flags[idx] and len(forest):
                t = int(rng.integers(len(forest)))
                ang = rng.uniform(0, 2 * math.pi)
                r = rng.uniform(1.5, max(1.6, 0.6 * forest.crown_r[t]))
                x, y = forest.x[t] + r * math.cos(ang), forest.y[t] + r * math.sin(ang)
            else:
                x, y = rng.uniform(x0 + edge, x1 - edge), rng.uniform(y0 + edge, y1 - edge)
            if not (x0 + edge <= x <= x1 - edge and y0 + edge <= y <= y1 - edge):
                continue
            if any(math.hypot(x - px, y - py) < sep for px, py in placed):
                continue
            i, j = grid.ij(x, y)
            tv = math.exp(-optical[i, j])
            if under_flags[idx]:
                if tv > 0.5:
                    continue
            elif not clear_of_canopy(x, y):
                continue
            placed.append((x, y))
            sites.append(Site(index=idx, marker_id=first_id + idx, type=types[idx % len(types)],
                              x=round(x, 2), y=round(y, 2), z=float(ground[i, j]), appear_s=0.0,
                              under_canopy=bool(under_flags[idx]), vertical_transmittance=tv))
            break
        else:
            raise RuntimeError(f"could not place site {idx}; relax sites.* clearances")

    # timing (S12): 1..3 at start, rest uniform in the window, last exactly at window end
    lo_n, hi_n = (int(v) for v in sc.get("sites.timing.at_start"))
    w0, w1 = (float(v) for v in sc.get("sites.timing.window_s"))
    at_start = min(n, int(rng.integers(lo_n, hi_n + 1)))
    late = list(rng.permutation(n)[: n - at_start])
    for k in late[:-1]:
        sites[k].appear_s = round(float(rng.uniform(w0, w1)), 1)
    if late:
        sites[late[-1]].appear_s = w1 if bool(sc.get("sites.timing.last_at_window_end")) \
            else round(float(rng.uniform(w0, w1)), 1)
    return sites
