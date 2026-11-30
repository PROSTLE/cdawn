"""Judge a run against the organisers' geofence (03 S72, 07 D263): every pose, how far outside, by drone.

The geofence (organisers' e-mail, 2026-11-30): the forest, the GCS site (the apron) and the corridor between them. The
shape is built here from the manifest and the scenario only, on purpose without `cdawn.autonomy.geofence` (a second
implementation to check the first against):
  forest   the manifest's `roi.mission_extent_enu`
  apron    the bounding box of the manifest's spawn pads, widened by half the pad spacing plus the apron margin
           (scenario `world.gcs.pads.spacing_m`, `apron_margin_m`; uavsim site.py: 4 x 6 pads 6 m apart, margin 3 m)
  corridor from the apron's front edge to the forest's edge, across the forest's full width
On the 1 km world: forest x, y in [-500, 500]; corridor x in [-600, -500]; apron x in [-630, -600], y in [-21, 21].

    python tools/uavsim_fence_check.py <archive.tar.gz> [--manifest m.json] [--scenario uavsim_forest_1000]

Without --manifest the pads are the scenario's pad grid around its GCS pose (what uavsim's site.py builds). Prints, per
drone outside: drone-seconds outside and the deepest point. Exit status 1 if any pose is outside (`--tol` m allowed).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def shape(extent, pads, spacing_m: float, apron_margin_m: float) -> list[tuple[float, float, float, float]]:
    """The geofence as boxes (xmin, xmax, ymin, ymax) whose union it is: forest, apron, corridor."""
    fx0, fx1, fy0, fy1 = (float(v) for v in extent)
    e = spacing_m / 2.0 + apron_margin_m
    xs, ys = [p[0] for p in pads], [p[1] for p in pads]
    ax0, ax1, ay0, ay1 = min(xs) - e, max(xs) + e, min(ys) - e, max(ys) + e
    boxes = [(fx0, fx1, fy0, fy1), (ax0, ax1, ay0, ay1)]
    if fy0 <= ay0 and ay1 <= fy1 and ax1 <= fx0:
        boxes.append((ax1, fx0, fy0, fy1))          # west of the forest
    elif fy0 <= ay0 and ay1 <= fy1 and ax0 >= fx1:
        boxes.append((fx1, ax0, fy0, fy1))          # east
    elif fx0 <= ax0 and ax1 <= fx1 and ay1 <= fy0:
        boxes.append((fx0, fx1, ay1, fy0))          # south
    elif fx0 <= ax0 and ax1 <= fx1 and ay0 >= fy1:
        boxes.append((fx0, fx1, fy1, ay0))          # north
    return boxes


def depth(boxes, x: float, y: float) -> float:
    """Distance (m) from (x, y) to the geofence; 0 inside."""
    best = math.inf
    for x0, x1, y0, y1 in boxes:
        best = min(best, math.hypot(max(x0 - x, 0.0, x - x1), max(y0 - y, 0.0, y - y1)))
    return best


def from_scenario(scenario: str, manifest: dict | None):
    sys.path.insert(0, str(ROOT))
    from cdawn.config.loader import load_scenario
    sc = load_scenario(scenario)
    spacing = sc.num("world.gcs.pads.spacing_m")
    margin = float(sc.opt("world.gcs.pads.apron_margin_m", 0.0))
    if manifest is not None:
        extent = manifest["roi"]["mission_extent_enu"]
        pads = [tuple(v["spawn"]["enu"][:2]) for v in manifest["vehicles"]]
    else:
        extent = sc.get("world.extent_enu")
        gx, gy = sc.get("world.gcs.pose_enu")[:2]
        rows, cols = int(sc.get("world.gcs.pads.rows")), int(sc.get("world.gcs.pads.cols"))
        pads = [(gx + (r - (rows - 1) / 2.0) * spacing, gy + (c - (cols - 1) / 2.0) * spacing)
                for r in range(rows) for c in range(cols)]
    return shape(extent, pads, spacing, margin)


class Tally:
    """Per drone: samples outside, the deepest point; `add` once per pose."""

    def __init__(self, boxes, tol: float = 0.0):
        self.boxes, self.tol, self.per, self.samples = boxes, tol, {}, 0

    def add(self, t: float, name: str, x: float, y: float, z: float) -> None:
        self.samples += 1
        d = depth(self.boxes, x, y)
        if d > self.tol:
            r = self.per.setdefault(name, [0, 0.0, None])
            r[0] += 1
            if d > r[1]:
                r[1], r[2] = d, (round(t, 1), round(x, 1), round(y, 1), round(z, 1))

    def summary(self, dt: float) -> dict:
        return {"boxes": self.boxes, "tol_m": self.tol, "drones_outside": len(self.per),
                "drone_s_outside": round(sum(v[0] for v in self.per.values()) * dt, 1),
                "max_depth_m": round(max((v[1] for v in self.per.values()), default=0.0), 2),
                "per_drone": {n: {"s": round(v[0] * dt, 1), "max_m": round(v[1], 2), "at": v[2]}
                              for n, v in sorted(self.per.items(), key=lambda kv: -kv[1][1])}}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("archive")
    ap.add_argument("--manifest")
    ap.add_argument("--scenario", default="uavsim_forest_1000")
    ap.add_argument("--tol", type=float, default=0.0, help="metres outside tolerated (default 0)")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import uavsim_bag_check as B
    boxes = from_scenario(a.scenario, json.loads(Path(a.manifest).read_text()) if a.manifest else None)
    with tempfile.TemporaryDirectory() as tmp:
        S = B.read_poses(B.find_bag(Path(a.archive), Path(tmp)))
    dt = (S[-1][0] - S[0][0]) / max(len(S) - 1, 1) if S else 0.0
    tal = Tally(boxes, a.tol)
    for t, poses in S:
        for n, (x, y, z) in poses.items():
            tal.add(t, n, x, y, z)
    res = tal.summary(dt)
    print(json.dumps(res, indent=1))
    return 1 if res["drones_outside"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
