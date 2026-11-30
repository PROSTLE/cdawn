"""The organisers' geofence (03 S72, 07 D263): the forest, the GCS site (the apron) and the corridor between them.

The organisers' e-mail of 2026-11-30: the geofence is the whole forest region and the GCS site with the corridor. With
the numbers the e-mail gives, the corridor's ground runs from the apron's front edge to the forest edge across the
forest's full width, and the GCS site is the apron: the pad grid plus `apron_margin_m` all round (uavsim `site.py`
`SiteLayout`: 4 x 6 pads 6 m apart, margin 3 m, so 30 x 42 m). On the 1 km world that is an L: x, y in [-500, 500]
(forest), x in [-600, -500] at any y in [-500, 500] (corridor), x in [-630, -600] with y in [-21, 21] (apron).

Nothing here is typed in: the forest is the manifest's mission extent, the pads are the manifest's spawn points, the
pad spacing and the apron margin are scenario values (`world.gcs.pads`). The shape is held as axis-aligned boxes,
each wholly inside the geofence and overlapping where they meet, so a point is inside a box shrunk by `inset` only if
it is at least `inset` from the outside (a little more near the inner corner: conservative).

`main` is the convex part over open ground: the forest and the corridor, one box. A straight leg between two points
of `main` never leaves the geofence; only a leg to or from the apron can cut its corner (`segment_inside`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

Box = tuple[float, float, float, float]          # xmin, xmax, ymin, ymax


def _shrink(b: Box, d: float) -> Box | None:
    s = (b[0] + d, b[1] - d, b[2] + d, b[3] - d)
    return s if s[0] <= s[1] + 1e-9 and s[2] <= s[3] + 1e-9 else None


def _box_dist(b: Box, x: float, y: float) -> float:
    dx = max(b[0] - x, 0.0, x - b[1])
    dy = max(b[2] - y, 0.0, y - b[3])
    return math.hypot(dx, dy)


@dataclass(frozen=True)
class Fence:
    boxes: tuple[Box, ...]       # union = the geofence; boxes[0] is `main`
    margin: float = 0.0          # policy.geofence_margin_m: how far inside planned points and legs keep

    @property
    def main(self) -> Box:
        return self.boxes[0]

    @property
    def bbox(self) -> Box:
        return (min(b[0] for b in self.boxes), max(b[1] for b in self.boxes),
                min(b[2] for b in self.boxes), max(b[3] for b in self.boxes))

    def contains(self, x: float, y: float, inset: float = 0.0) -> bool:
        for b in self.boxes:
            s = _shrink(b, inset)
            if s is not None and s[0] <= x <= s[1] and s[2] <= y <= s[3]:
                return True
        return False

    def depth_outside(self, x: float, y: float) -> float:
        """How far (m) the point is outside the geofence; 0 inside."""
        return min(_box_dist(b, x, y) for b in self.boxes)

    def clamp(self, x: float, y: float, inset: float = 0.0) -> tuple[float, float]:
        """The nearest point at least `inset` inside (over the shrunk boxes); the point itself if it is."""
        best, bd = (x, y), math.inf
        for b in self.boxes:
            s = _shrink(b, inset)
            if s is None:
                continue
            p = (min(max(x, s[0]), s[1]), min(max(y, s[2]), s[3]))
            d = math.dist(p, (x, y))
            if d < bd:
                best, bd = p, d
        return best

    def clamp_path(self, p, q, inset: float = 0.0) -> tuple[float, float]:
        """Where to aim from `p` for `q` (x, y) so the straight move stays inside: `q` if the leg there stays `inset`
        inside; else `q` clamped into a box that holds `p`, shrunk by `inset` (boxes are convex: the leg stays in it),
        the nearest such point; `p` in no box: `clamp(q)`. A drone in the corridor heading for a pad slides along the
        apron's front edge until the leg clears the corner, instead of cutting it (twin Q3 dry run: 6.7 m out)."""
        px, py, qx, qy = float(p[0]), float(p[1]), float(q[0]), float(q[1])
        shrunk = [_shrink(b, inset) for b in self.boxes]
        for s in shrunk:
            if s is not None and s[0] <= px <= s[1] and s[2] <= py <= s[3] and s[0] <= qx <= s[1] and s[2] <= qy <= s[3]:
                return qx, qy
        if self.segment_inside((px, py), (qx, qy), inset, step=0.5):
            return qx, qy
        best, bd = None, math.inf
        for b, s in zip(self.boxes, shrunk):
            if s is None or not (b[0] <= px <= b[1] and b[2] <= py <= b[3]):
                continue
            c = (min(max(qx, s[0]), s[1]), min(max(qy, s[2]), s[3]))
            d = math.dist(c, (qx, qy))
            if d < bd:
                best, bd = c, d
        return best if best is not None else self.clamp(qx, qy, inset)

    def in_main(self, x: float, y: float, inset: float | None = None) -> bool:
        """Inside the open-ground box (forest + corridor), `inset` (default: the margin) from its edges."""
        s = _shrink(self.main, self.margin if inset is None else inset)
        return s is not None and s[0] <= x <= s[1] and s[2] <= y <= s[3]

    def segment_inside(self, a, b, inset: float | None = None, step: float = 1.0) -> bool:
        """Does the straight leg from a to b (x, y) stay `inset` (default: the margin) inside, sampled every `step` m?"""
        d = self.margin if inset is None else inset
        n = max(1, int(math.ceil(math.dist(a[:2], b[:2]) / step)))
        return all(self.contains(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n, d) for k in range(n + 1))


def derive(extent: Box, pads_xy, pad_spacing_m: float, apron_margin_m: float, margin: float = 0.0) -> Fence:
    """The forest (`extent`), the apron (the pads' bounding box plus half a pad spacing and the apron margin) and the
    corridor from the apron's front edge to the forest edge, the forest's full width, on whichever side of the forest
    the apron lies. An apron overlapping the forest's span on both axes, or off a corner, has no corridor."""
    fx0, fx1, fy0, fy1 = (float(v) for v in extent)
    if not pads_xy:
        return Fence(((fx0, fx1, fy0, fy1),), margin)
    e = 0.5 * pad_spacing_m + apron_margin_m
    ax0 = min(p[0] for p in pads_xy) - e
    ax1 = max(p[0] for p in pads_xy) + e
    ay0 = min(p[1] for p in pads_xy) - e
    ay1 = max(p[1] for p in pads_xy) + e
    in_y = fy0 <= ay0 and ay1 <= fy1          # the apron within the forest's span across y (west or east of it)
    in_x = fx0 <= ax0 and ax1 <= fx1
    if in_y and ax1 <= fx0:                   # west: main runs from the apron's front edge; the apron reaches into it
        main, apron = (ax1, fx1, fy0, fy1), (ax0, fx1, ay0, ay1)
    elif in_y and ax0 >= fx1:                 # east
        main, apron = (fx0, ax0, fy0, fy1), (fx0, ax1, ay0, ay1)
    elif in_x and ay1 <= fy0:                 # south
        main, apron = (fx0, fx1, ay1, fy1), (ax0, ax1, ay0, fy1)
    elif in_x and ay0 >= fy1:                 # north
        main, apron = (fx0, fx1, fy0, ay0), (ax0, ax1, fy0, ay1)
    else:
        main, apron = (fx0, fx1, fy0, fy1), (ax0, ax1, ay0, ay1)
    return Fence((main, apron), margin)


def from_scenario(sc, manifest) -> Fence:
    """The geofence of `manifest` (extent, spawn pads) with the scenario's pad spacing, apron margin and geofence margin."""
    pads = [(v.spawn_enu[0], v.spawn_enu[1]) for v in manifest.vehicles]
    return derive(tuple(manifest.extent_enu), pads, sc.num("world.gcs.pads.spacing_m"),
                  float(sc.opt("world.gcs.pads.apron_margin_m", 0.0)), float(sc.opt("policy.geofence_margin_m", 0.0)))


def of_schedule(s) -> Fence | None:
    """The geofence a schedule carries (`conveyor.schedule_from_scenario`), or None (then the line's box, as before)."""
    return getattr(s, "fence", None)
