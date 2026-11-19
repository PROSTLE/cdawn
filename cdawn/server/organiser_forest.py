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


# ---------------------------------------------------------------- 08 U18: the rest of their look (display only)
_GRASS = re.compile(r'<visual name="grass_\d+_\d+">\s*<pose>([^<]+)</pose>.*?<size>([\d.]+) ([\d.]+) [\d.]+</size>', re.S)
_POST = re.compile(r'<visual name="(boundary_\d+|boundary_origin)">\s*<pose>([^<]+)</pose>\s*<geometry><cylinder>'
                   r'<radius>([\d.]+)</radius><length>([\d.]+)</length>')
_AXIS = re.compile(r'<visual name="([rgb])">.*?<pose>([^<]+)</pose>.*?<size>([^<]+)</size>.*?<diffuse>([^<]+)</diffuse>', re.S)
_MACRO = re.compile(r"\{% macro (\w+)\(\) %\}(.*?)\{% endmacro %\}", re.S)
_LOOP = re.compile(r"\{% for ([\w, ]+) in (\[.*?\]) %\}(.*?)\{% endfor %\}", re.S)
_PRIM = re.compile(r"<visual name=\"(\w+)\">\s*<pose>([^<]+)</pose>\s*<geometry><(\w+)>(.*?)</\3></geometry>.*?"
                   r"<diffuse>([^<]+)</diffuse>(?:<emissive>([^<]+)</emissive>)?", re.S)


def _nums(text: str) -> list[float]:
    return [float(v) for v in text.split()]


def _expand_loops(body: str) -> str:
    """The template's one kind of loop: `{% for a, b, c in [(...), ...] %}` with `{{ a }}`, `{{ loop.index0 }}`."""
    import ast

    def one(m):
        names = [n.strip() for n in m.group(1).split(",")]
        out = []
        for i, vals in enumerate(ast.literal_eval(m.group(2))):
            chunk = m.group(3).replace("{{ loop.index0 }}", str(i))
            for n, v in zip(names, vals if isinstance(vals, tuple) else (vals,)):
                chunk = chunk.replace("{{ " + n + " }}", repr(v))
            out.append(chunk)
        return "".join(out)
    return _LOOP.sub(one, re.sub(r"\{#.*?#\}", "", body, flags=re.S))


def site_props(template: Path) -> dict:
    """Their site objects (`worlds/templates/rois.sdf.j2`): per type, its primitives as {name, shape, dims, pose
    (x y z roll pitch yaw, z up), diffuse, emissive}. Shapes: box (x y z), cylinder / capsule (radius, length),
    cone (radius, length), sphere (radius)."""
    out = {}
    for name, body in _MACRO.findall(template.read_text(encoding="utf-8")):
        prims = []
        for vname, pose, shape, geo, diffuse, emissive in _PRIM.findall(_expand_loops(body)):
            dims = ([float(v) for v in re.search(r"<size>([^<]+)</size>", geo).group(1).split()] if shape == "box"
                    else [float(re.search(r"<radius>([^<]+)</radius>", geo).group(1))]
                    + ([float(re.search(r"<length>([^<]+)</length>", geo).group(1))] if "<length>" in geo else []))
            prims.append({"name": vname, "shape": shape, "dims": dims, "pose": _nums(pose),
                          "diffuse": _nums(diffuse)[:3], "emissive": _nums(emissive)[:3] if emissive else None})
        out[name] = prims
    return out


def load_look(folder: str | Path | None = None) -> dict:
    """Their ground tiles, boundary posts, origin axes and site objects, or {"error": why}. Read from their checkout
    at start-up and sent to the browser; nothing of it is copied into this repository (their grass texture has no
    licence of its own: it is served from their checkout, `grass_png`, or the console uses a plain colour)."""
    d = Path(folder or os.environ.get(FOREST_ENV) or default_dir())
    sdf_p, tpl = d / "roi_forest.sdf", d.parent / "templates" / "rois.sdf.j2"
    if not sdf_p.exists():
        return {"error": f"organisers' world not found in {d}"}
    sdf = sdf_p.read_text(encoding="utf-8")
    grass = [(_nums(pose)[:2], float(sx)) for pose, sx, _sy in _GRASS.findall(sdf)]
    world_py = d.parents[1] / "uavsim" / "world.py"
    off = re.search(r"marker_offset_m: float = ([\d.]+)", world_py.read_text(encoding="utf-8")) if world_py.exists() else None
    return {"grass_xy": [xy for xy, _ in grass], "grass_tile_m": grass[0][1] if grass else None,
            "grass_png": grass_png(d) is not None,
            "posts": [{"name": n, "xyz": _nums(p)[:3], "radius": float(r), "length": float(h)}
                      for n, p, r, h in _POST.findall(sdf)],
            "axes": [{"name": n, "xyz": _nums(p)[:3], "size": _nums(sz), "rgb": _nums(c)[:3]}
                     for n, p, sz, c in _AXIS.findall(sdf.split("<visual name=\"grass_", 1)[0])],
            "props": site_props(tpl) if tpl.exists() else {},
            "marker_offset_m": float(off.group(1)) if off else None}


def grass_png(folder: str | Path | None = None) -> Path | None:
    d = Path(folder or os.environ.get(FOREST_ENV) or default_dir())
    p = d.parents[1] / "models" / "grasspatch_visual" / "materials" / "textures" / "grass_dry.png"
    return p if p.exists() else None

