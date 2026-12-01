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
            "marker_offset_m": float(off.group(1)) if off else None,
            **_scene_parts(d)}


def _scene_parts(d: Path) -> dict:
    """07 D267: their GCS site, ground patch, sky, sun and plates; each left out (None) if its file is missing."""
    root = d.parents[1]
    tpl, site_py, yml = d.parent / "templates" / "gcs_site.sdf.j2", root / "uavsim" / "site.py", d / "roi_forest.yaml"
    ext = (yaml.safe_load(yml.read_text(encoding="utf-8")) or {}).get("ground_extent") if yml.exists() else None
    try:
        site = gcs_site(tpl, site_py) if tpl.exists() and site_py.exists() else None
    except (ValueError, KeyError, AttributeError):
        site = None
    try:
        scene = scene_look(root, ext) if (root / "worlds" / "templates" / "base_world.sdf.j2").exists() else None
    except AttributeError:
        scene = None
    return {"gcs_site": site, "scene": scene, "plate": plate_look(root)}


def grass_png(folder: str | Path | None = None) -> Path | None:
    d = Path(folder or os.environ.get(FOREST_ENV) or default_dir())
    p = d.parents[1] / "models" / "grasspatch_visual" / "materials" / "textures" / "grass_dry.png"
    return p if p.exists() else None



# ---------------------------------------------------------------- the rest of their scene (display only, 07 D267)
# Their GCS site, the ground patch under it, the sky, the sun and the ArUco plates, read from their checkout as the
# rest of the look is. Nothing here is a site position: the plates are drawn where OUR swarm reported a marker.
_EXPR = re.compile(r"\{\{(.*?)\}\}")
_PADS_LOOP = re.compile(r"\{% for slot in pads %\}(.*?)\{% endfor %\}", re.S)


def _arith(expr: str, names: dict) -> float:
    """A template expression of their GCS template: numbers, + - * /, and attributes of the names given."""
    import ast
    import operator as op
    ops = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv, ast.USub: op.neg}

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in ops:
            return ops[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in ops:
            return ops[type(n.op)](ev(n.operand))
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in names:
            return float(names[n.value.id][n.attr])
        raise ValueError(f"unexpected expression in their template: {expr!r}")
    return ev(ast.parse(expr.strip(), mode="eval"))


def site_layout(site_py: Path) -> dict:
    """`SiteLayout`'s field defaults (their `uavsim/site.py`), its derived sizes and its pad slots, by the formulas
    of that file (`apron_length_m`, `apron_width_m`, `front_x_m`, `pad_slots`), in the site frame."""
    text = site_py.read_text(encoding="utf-8")
    body = text.split("class SiteLayout", 1)[1].split("def ", 1)[0]
    s = {k: float(v) for k, v in re.findall(r"^\s+(\w+): (?:int|float) = ([-\d.]+)", body, re.M)}
    rows, cols, sp = int(s["pad_rows"]), int(s["pad_cols"]), s["pad_spacing_m"]
    s["apron_length_m"] = rows * sp + 2 * s["apron_margin_m"]
    s["apron_width_m"] = cols * sp + 2 * s["apron_margin_m"]
    s["front_x_m"] = s["apron_x_m"] + s["apron_length_m"] / 2.0
    pads = [(s["apron_x_m"] + (rows - 1 - r) * sp - (rows - 1) * sp / 2.0, s["apron_y_m"] + (c - (cols - 1) / 2.0) * sp)
            for r in range(rows) for c in range(cols)]
    return {"site": s, "pads": pads}


def gcs_site(template: Path, site_py: Path) -> list[dict]:
    """Their GCS site (`worlds/templates/gcs_site.sdf.j2` with `site.py`'s numbers): apron, pads, shelter, mast and
    windsock as primitives in the site frame, in the same form as `site_props`."""
    lay = site_layout(site_py)
    tpl = re.sub(r"\{#.*?#\}", "", template.read_text(encoding="utf-8"), flags=re.S)
    tpl = _PADS_LOOP.sub(lambda m: "".join(
        m.group(1).replace("{{ loop.index0 }}", str(i)).replace("{{ slot.x }}", repr(x)).replace("{{ slot.y }}", repr(y))
        for i, (x, y) in enumerate(lay["pads"])), tpl)
    tpl = tpl.replace("{{ pose }}", "0 0 0 0 0 0").replace("{{ site_name }}", "gcs_site")
    tpl = _EXPR.sub(lambda m: repr(_arith(m.group(1), {"site": lay["site"]})), tpl)
    tpl = re.sub(r">\s+<", "><", tpl)                  # their apron and pads spread <geometry> over several lines
    prims = []
    for vname, pose, shape, geo, diffuse, emissive in _PRIM.findall(tpl):
        dims = ([float(v) for v in re.search(r"<size>([^<]+)</size>", geo).group(1).split()] if shape == "box"
                else [float(re.search(r"<radius>([^<]+)</radius>", geo).group(1))]
                + ([float(re.search(r"<length>([^<]+)</length>", geo).group(1))] if "<length>" in geo else []))
        prims.append({"name": vname, "shape": shape, "dims": dims, "pose": _nums(pose),
                      "diffuse": _nums(diffuse)[:3], "emissive": _nums(emissive)[:3] if emissive else None})
    return prims


def scene_look(root: Path, ground_extent) -> dict:
    """Their sky, light and the ground patch under the GCS (`base_world.sdf.j2`, `world.py: terrain_patch`)."""
    base = (root / "worlds" / "templates" / "base_world.sdf.j2").read_text(encoding="utf-8")
    world_py = (root / "uavsim" / "world.py").read_text(encoding="utf-8")
    scene = re.search(r"<scene>(.*?)</scene>", base, re.S).group(1)
    sun = re.search(r'<light name="sunUTC"[^>]*>(.*?)</light>', base, re.S).group(1)
    ter = re.search(r'<visual name="terrain">(.*?)</visual>', base, re.S).group(1)
    patch = re.search(r"def terrain_patch\(.*?margin_m: float = ([\d.]+),\s*clearance_m: float = ([\d.]+), "
                      r"depth_m: float = ([\d.]+)\)", world_py, re.S)
    top = re.search(r"-terrain\.depth / 2 - ([\d.]+)", ter)
    tag = lambda txt, t: _nums(re.search(fr"<{t}>([^<]+)</{t}>", txt).group(1))   # noqa: E731
    return {"background": tag(scene, "background")[:3], "ambient": tag(scene, "ambient")[:3],
            "sun_direction": tag(sun, "direction"), "sun_diffuse": tag(sun, "diffuse")[:3],
            "terrain": {"diffuse": tag(ter, "diffuse")[:3], "ground_extent": [float(v) for v in ground_extent],
                        "margin_m": float(patch.group(1)), "clearance_m": float(patch.group(2)),
                        "depth_m": float(patch.group(3)), "top_below_m": float(top.group(1))} if patch and top and ground_extent else None}


def aruco_png(marker_id: int, folder: str | Path | None = None) -> Path | None:
    """Their plate texture for one ArUco id (`models/aruco_marker_<id>/materials/textures/*.png`), or None."""
    d = Path(folder or os.environ.get(FOREST_ENV) or default_dir())
    found = sorted((d.parents[1] / "models" / f"aruco_marker_{int(marker_id)}" / "materials" / "textures").glob("*.png"))
    return found[0] if found else None


def plate_look(root: Path) -> dict | None:
    """Their ArUco plate: size (`aruco_marker_0/model.sdf`), height (`world.py: MARKER_Z_M`), the ids with a texture."""
    sdf, world_py = root / "models" / "aruco_marker_0" / "model.sdf", root / "uavsim" / "world.py"
    if not sdf.exists() or not world_py.exists():
        return None
    size = _nums(re.search(r"<size>([^<]+)</size>", sdf.read_text(encoding="utf-8")).group(1))
    z = re.search(r"MARKER_Z_M = ([\d.]+)", world_py.read_text(encoding="utf-8"))
    ids = sorted(int(m.group(1)) for p in (root / "models").glob("aruco_marker_*")
                 if (m := re.fullmatch(r"aruco_marker_(\d+)", p.name)) and aruco_png(int(m.group(1)), root / "worlds" / "fragments"))
    return {"size_m": size[:2], "z_m": float(z.group(1)) if z else 0.0, "ids": ids}
