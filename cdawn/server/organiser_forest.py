"""The organisers' forest for the console's `uavsim` view (brief B06 step 5, 08 U15). Display only: nothing here
reaches `cdawn/autonomy` (03 S17; `tests/test_server_forest.py` checks the autonomy imports nothing from
`cdawn.server` and opens no tree or mesh file).

Their world is fixed: `worlds/fragments/roi_forest.yaml` lists the 726 trunk positions (`generator_seed` 20251007; a
run's `--seed` moves only the sites), and `roi_forest.sdf`, generated with it, draws each tree as the Fuel "Oak tree"
v7 or "Pine Tree" v6 mesh at an x, y and yaw. Species and yaw are in the SDF only, so both files are read: every tree
the SDF draws must be in the yaml as the same entry of the yaml's list ("in SDF order") within its rounding, 5 mm per axis,
and the counts must agree, or the console says so and shows the twin's forest.

    CDAWN_UAVSIM_FOREST=<their checkout>/worlds/fragments      (default: ../upstream/uavsim/worlds/fragments)
"""

from __future__ import annotations

import base64
import hashlib
import os
import re
from pathlib import Path

import numpy as np
import yaml

from ..config.loader import PROJECT_ROOT

FOREST_ENV = "CDAWN_UAVSIM_FOREST"
SPECIES = ("oak", "pine")
ROUNDING_M = 0.005                                 # the yaml's 2 decimals
_VISUAL = re.compile(r'<visual name="(Oak|Pine)_Tree_(\d+)_bark">\s*<pose>([^<]+)</pose>')


def default_dir() -> Path:
    return PROJECT_ROOT.parent / "upstream" / "uavsim" / "worlds" / "fragments"


def load(folder: str | Path | None = None) -> dict:
    """Their trees as the browser draws them, or {"error": why} when the files are missing or disagree."""
    d = Path(folder or os.environ.get(FOREST_ENV) or default_dir())
    sdf_p, yml_p = d / "roi_forest.sdf", d / "roi_forest.yaml"
    if not sdf_p.exists() or not yml_p.exists():
        return {"error": f"organisers' forest not found in {d}"}
    sdf = sdf_p.read_text(encoding="utf-8")
    meta = yaml.safe_load(yml_p.read_text(encoding="utf-8")) or {}
    trees = []
    for kind, _idx, pose in _VISUAL.findall(sdf):
        x, y, _z, _r, _p, yaw = (float(v) for v in pose.split())
        trees.append((x, y, yaw, SPECIES.index(kind.lower())))
    listed = [tuple(float(v) for v in t) for t in meta.get("trees") or []]
    want = int(meta.get("tree_count", len(listed)))
    if len(trees) != want or len(listed) != want:
        return {"error": f"tree counts disagree: SDF {len(trees)}, yaml list {len(listed)}, yaml tree_count {want}"}
    # the yaml lists the trunks "in SDF order", rounded to 2 decimals (137.505 -> 137.51): tree k of the SDF must be
    # entry k of the yaml within half a centimetre on each axis
    off = np.abs(np.array([t[:2] for t in trees]) - np.array(listed)).max(axis=1)
    bad = np.nonzero(off > ROUNDING_M + 1e-9)[0]
    if len(bad):
        k = int(bad[0])
        return {"error": f"{len(bad)} SDF trees differ from the yaml list, first tree {k} at {trees[k][:2]}"}
    arr = np.array(trees, dtype=np.float32)
    counts = np.bincount(arr[:, 3].astype(int), minlength=len(SPECIES)).tolist()
    return {"n": len(trees), "species": list(SPECIES), "counts": counts,
            "data": base64.b64encode(arr.tobytes()).decode(),      # x, y, yaw (rad), species index per tree
            "generator_seed": meta.get("generator_seed"), "folder": str(d),
            "sha256": {"roi_forest.sdf": hashlib.sha256(sdf.encode()).hexdigest(),
                       "roi_forest.yaml": hashlib.sha256(yml_p.read_bytes()).hexdigest()},
            "meshes": {"oak": "fuel/oak_tree_7", "pine": "fuel/pine_tree_6"}}
