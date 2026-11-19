"""Build the console's offline model assets (brief B06 step 5: U15 their trees with their look, U16 their Iris).

    python tools/console_assets.py trees <oak tree v7 folder> <pine tree v6 folder> [--zips <oak.zip> <pine.zip>]
    python tools/console_assets.py iris <uavsim checkout>/models/iris_with_standoffs [--cell-mm 8]

Reads Collada (`.dae`) with the standard library only and writes, under `web/vendor/`, one `mesh.json` per model in the
model's own frame (metres, z up, x forward): per material the triangle soup's positions and texture coordinates. The
browser loads them with no Collada loader and draws them instanced. Display only: nothing here reaches `cdawn/autonomy`.

- Trees: Open Robotics "Oak tree" v7 and "Pine Tree" v6 from Gazebo Fuel (CC0 1.0), the meshes the organisers' world
  loads (`worlds/fragments/roi_forest.sdf`); copied unchanged apart from the format, with their textures.
- Iris: the organisers' `models/iris_with_standoffs` (LGPL-3.0, from RotorS via ardupilot_gazebo). Its body mesh has
  261 030 polygons; it is reduced by vertex clustering (cells of `--cell-mm`, default 8) to a size a browser draws 24 times.

Each output folder gets a `SOURCE.md` (origin, version, licence, SHA-256 of what was read, what was changed) and the
licence and notice files. Author e-mail addresses in a `model.config` are replaced by a pointer to the upstream file
(CLAUDE.md §3.9: no personal e-mail addresses in this public repository).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "web" / "vendor"


# ---------------------------------------------------------------- Collada
def _ns(root) -> dict:
    return {"c": root.tag.split("}")[0][1:]}


def _floats(el) -> np.ndarray:
    return np.array(el.text.split(), dtype=np.float64) if el is not None and el.text else np.zeros(0)


def read_dae(path: Path) -> dict[str, dict]:
    """Every triangle of every `instance_geometry` node, in the file's world frame (node matrices applied), grouped
    by material symbol: {material: {"pos": (n, 3), "uv": (n, 2) or None, "texture": file name or None}}."""
    root = ET.parse(path).getroot()
    ns = _ns(root)
    # material symbol -> image file, through effect -> sampler -> surface -> image
    images = {im.get("id"): (im.findtext("c:init_from", default="", namespaces=ns) or "").strip()
              for im in root.findall(".//c:library_images/c:image", ns)}
    effect_img = {}
    for fx in root.findall(".//c:library_effects/c:effect", ns):
        surf = fx.find(".//c:surface/c:init_from", ns)
        if surf is not None and surf.text:
            effect_img[fx.get("id")] = images.get(surf.text.strip(), surf.text.strip())
    mat_img = {}
    for m in root.findall(".//c:library_materials/c:material", ns):
        ie = m.find("c:instance_effect", ns)
        if ie is not None:
            mat_img[m.get("id")] = effect_img.get(ie.get("url", "").lstrip("#"))
    geoms = {g.get("id"): g for g in root.findall(".//c:library_geometries/c:geometry", ns)}
    out: dict[str, dict] = {}

    def walk(node, parent: np.ndarray):
        m = node.find("c:matrix", ns)
        M = parent @ (_floats(m).reshape(4, 4) if m is not None else np.eye(4))
        for ig in node.findall("c:instance_geometry", ns):
            g = geoms[ig.get("url").lstrip("#")]
            bind = {b.get("symbol"): b.get("target", "").lstrip("#")
                    for b in ig.findall(".//c:instance_material", ns)}
            _geometry(g, M, bind, mat_img, out, ns)
        for ch in node.findall("c:node", ns):
            walk(ch, M)

    for vs in root.findall(".//c:library_visual_scenes/c:visual_scene", ns):
        for node in vs.findall("c:node", ns):
            walk(node, np.eye(4))
    for d in out.values():
        d["pos"] = np.concatenate(d["pos"])
        d["uv"] = None if any(u is None for u in d["uv"]) else np.concatenate(d["uv"])
    return out


def _geometry(g, M, bind, mat_img, out, ns) -> None:
    mesh = g.find("c:mesh", ns)
    src = {}
    for s in mesh.findall("c:source", ns):
        acc = s.find(".//c:accessor", ns)
        src[s.get("id")] = _floats(s.find("c:float_array", ns)).reshape(-1, int(acc.get("stride", "1")))
    vert = mesh.find("c:vertices", ns)
    vpos = src[vert.find("c:input[@semantic='POSITION']", ns).get("source").lstrip("#")]
    for prim in mesh:
        kind = prim.tag.split("}")[1]
        if kind not in ("triangles", "polylist"):
            continue
        inputs = prim.findall("c:input", ns)
        stride = max(int(i.get("offset")) for i in inputs) + 1
        p = np.array(prim.findtext("c:p", namespaces=ns).split(), dtype=np.int64).reshape(-1, stride)
        if kind == "polylist":                            # fan-triangulate each polygon
            vc = np.array(prim.findtext("c:vcount", namespaces=ns).split(), dtype=np.int64)
            starts = np.concatenate([[0], np.cumsum(vc)[:-1]])
            tri = [p[s + np.array([0, k, k + 1])] for s, n in zip(starts, vc) for k in range(1, n - 1)]
            p = np.concatenate(tri) if tri else p[:0]
        off = {i.get("semantic"): (int(i.get("offset")), i.get("source").lstrip("#"), i.get("set")) for i in inputs}
        pos = vpos[p[:, off["VERTEX"][0]]]
        pos = (np.c_[pos, np.ones(len(pos))] @ M.T)[:, :3]
        uv = None
        if "TEXCOORD" in off:
            o, s, _ = off["TEXCOORD"]
            uv = src[s][p[:, o]][:, :2]
        sym = prim.get("material") or "default"
        mat = bind.get(sym, sym)
        d = out.setdefault(mat, {"pos": [], "uv": [], "texture": mat_img.get(mat)})
        d["pos"].append(pos)
        d["uv"].append(uv)


def cluster(pos: np.ndarray, cell: float) -> np.ndarray:
    """Vertex clustering: snap each vertex to the mean of its grid cell, drop triangles that collapse, and drop
    duplicates. Returns the reduced triangle soup (n, 3)."""
    key = np.floor(pos / cell).astype(np.int64)
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    mean = np.zeros((len(uniq), 3))
    np.add.at(mean, inv, pos)
    mean /= np.bincount(inv, minlength=len(uniq))[:, None]
    t = inv.reshape(-1, 3)
    keep = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    t = t[keep]
    t = np.unique(np.sort(t, axis=1), axis=0, return_index=True)[1]
    t = inv.reshape(-1, 3)[keep][np.sort(t)]
    return mean[t].reshape(-1, 3)


def _r(a: np.ndarray, nd: int) -> list:
    return [round(float(x), nd) for x in a.reshape(-1)]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _redacted_config(src: Path, dst: Path, upstream: str) -> None:
    text = src.read_text(encoding="utf-8")
    text = re.sub(r"\s*<email>[^<]*</email>", "", text)
    text = re.sub(r'\s+email="[^"]*"', "", text)
    note = (f"<!-- Copied from {upstream}; author e-mail addresses removed (CLAUDE.md §3.9), see the upstream "
            "file for them. -->\n")
    m = re.match(r"\s*<\?xml[^>]*\?>\s*", text)                # the declaration must stay first
    text = text[:m.end()] + note + text[m.end():] if m else note + text
    dst.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------- trees
TREES = {   # Fuel name, version, folder under web/vendor/fuel, mesh file
    "oak": ("Oak tree", 7, "oak_tree_7", "meshes/oak_tree.dae"),
    "pine": ("Pine Tree", 6, "pine_tree_6", "meshes/pine_tree.dae"),
}


def build_trees(dirs: dict[str, Path], zips: dict[str, Path] | None) -> list[Path]:
    wrote = []
    for sp, d in dirs.items():
        name, ver, folder, mesh = TREES[sp]
        out = VENDOR / "fuel" / folder
        out.mkdir(parents=True, exist_ok=True)
        mats = read_dae(d / mesh)
        # the textures Gazebo uses come from the model's SDF (visual "branch" / "bark", pbr albedo_map), not the .dae
        sdf = ET.parse(d / "model.sdf").getroot()
        albedo = {v.get("name"): Path(v.findtext(".//albedo_map")).name for v in sdf.iter("visual")
                  if v.findtext(".//albedo_map")}
        parts = []
        for mat, m in sorted(mats.items()):
            role = "bark" if "bark" in mat.lower() else "branch"
            tex = albedo.get(role) or (m["texture"] and Path(m["texture"]).name)
            if tex:
                shutil.copy(d / "materials" / "textures" / tex, out / tex)
            parts.append({"material": mat, "role": role, "texture": tex,
                          "double_sided": role == "branch", "pos": _r(m["pos"], 4),
                          "uv": None if m["uv"] is None else _r(m["uv"], 4)})
        allp = np.concatenate([m["pos"] for m in mats.values()])
        meta = {"model": name, "version": ver, "source": f"https://fuel.gazebosim.org/1.0/openrobotics/models/"
                f"{name.lower().replace(' ', '%20')}/{ver}", "frame": "metres, z up, as the organisers' world draws it",
                "bbox": [_r(allp.min(0), 3), _r(allp.max(0), 3)], "triangles": int(len(allp) // 3), "parts": parts}
        (out / "mesh.json").write_text(json.dumps(meta, separators=(",", ":")), encoding="utf-8")
        _redacted_config(d / "model.config", out / "model.config", meta["source"] + "/files/model.config")
        z = zips.get(sp) if zips else None
        (out / "SOURCE.md").write_text(
            f"# {name}, version {ver}\n\n"
            f"- Source: Gazebo Fuel, Open Robotics, {meta['source']} (the URI the organisers' "
            f"`worlds/fragments/roi_forest.sdf` loads), downloaded once on 2026-11-19 for brief B06 step 5.\n"
            f"- Licence: **Creative Commons Zero v1.0 Universal** (public domain dedication), "
            f"https://creativecommons.org/publicdomain/zero/1.0/ , as stated on the model's Fuel page.\n"
            f"- Author: Louise Poubel (Open Robotics), per the model's `model.config`.\n"
            + (f"- SHA-256 of the downloaded archive: `{_sha(z)}`.\n" if z else "")
            + f"- SHA-256 of `{mesh}` as read: `{_sha(d / mesh)}`.\n"
            f"- Changed: the Collada mesh is rewritten as `mesh.json` (triangle positions and texture coordinates per "
            f"material, node scale 0.0254 applied; nothing else) by `tools/console_assets.py`; the textures the model's "
            f"`model.sdf` names for its branch and bark visuals copied unchanged; `model.config` copied with the author's e-mail address removed.\n", encoding="utf-8")
        wrote += sorted(out.iterdir())
    return wrote


# ---------------------------------------------------------------- iris
def build_iris(model: Path, cell_mm: float) -> list[Path]:
    out = VENDOR / "iris"
    out.mkdir(parents=True, exist_ok=True)
    sdf = ET.parse(model / "model.sdf").getroot()
    body = np.concatenate([m["pos"] for m in read_dae(model / "meshes" / "iris.dae").values()])
    body_lo = cluster(body, cell_mm / 1000.0)
    props = {}
    for spin in ("ccw", "cw"):
        p = np.concatenate([m["pos"] for m in read_dae(model / "meshes" / f"iris_prop_{spin}.dae").values()])
        props[spin] = cluster(p, cell_mm / 2000.0)
    rotors, legs = [], []
    for link in sdf.iter("link"):
        n = link.get("name", "")
        if n.startswith("rotor_"):
            pose = [float(v) for v in link.findtext("pose").split()]
            uri = link.find(".//visual//uri").text
            col = [float(v) for v in link.find(".//visual//diffuse").text.split()][:3]
            rotors.append({"name": n, "xyz": pose[:3], "spin": "cw" if "prop_cw" in uri else "ccw", "rgb": col})
    for v in sdf.iter("visual"):
        if v.get("name", "").endswith("_leg_visual"):
            pose = [float(x) for x in v.findtext("pose").split()]
            cyl = v.find(".//cylinder")
            legs.append({"xyz": pose[:3], "radius": float(cyl.findtext("radius")), "length": float(cyl.findtext("length"))})
    body_rgb = [float(x) for x in sdf.find(".//visual[@name='base_visual']//diffuse").text.split()][:3]
    meta = {"model": "iris_with_standoffs", "frame": "metres, x forward, y left, z up (the SDF's base_link)",
            "cell_mm": cell_mm, "triangles_in": int(len(body) // 3), "triangles": int(len(body_lo) // 3),
            "body_rgb": body_rgb, "body": _r(body_lo, 3), "props": {k: _r(v, 3) for k, v in props.items()},
            "rotors": rotors, "legs": legs}
    (out / "mesh.json").write_text(json.dumps(meta, separators=(",", ":")), encoding="utf-8")
    repo = model.parents[1]
    for f in ("NOTICE.md", "LICENSE"):
        shutil.copy(repo / f, out / f)
    _redacted_config(model / "model.config", out / "model.config", "models/iris_with_standoffs/model.config of uavsim")
    try:
        rev = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True,
                             check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        rev = "unknown"
    (out / "SOURCE.md").write_text(
        "# Iris with standoffs (the organisers' aircraft)\n\n"
        f"- Source: the organisers' `uavsim` repository, `models/iris_with_standoffs/` at commit `{rev}`; origin "
        "RotorS (ETH Zurich) via ardupilot_gazebo, authors as in `model.config` and `NOTICE.md`.\n"
        "- Licence: **LGPL-3.0** (`LICENSE`, the organisers' copy; their `NOTICE.md` beside it).\n"
        f"- SHA-256 of `meshes/iris.dae` as read: `{_sha(model / 'meshes' / 'iris.dae')}`; of `model.sdf`: "
        f"`{_sha(model / 'model.sdf')}`.\n"
        f"- Changed (a modified version under the same licence): the body mesh reduced from {meta['triangles_in']} to "
        f"{meta['triangles']} triangles by vertex clustering in {cell_mm:g} mm cells, the propellers in "
        f"{cell_mm / 2:g} mm cells, written as `mesh.json` with the rotor and leg poses and colours read from "
        "`model.sdf`, by `tools/console_assets.py`; `model.config` copied with author e-mail addresses removed.\n",
        encoding="utf-8")
    return sorted(out.iterdir())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    t = sub.add_parser("trees")
    t.add_argument("oak", type=Path)
    t.add_argument("pine", type=Path)
    t.add_argument("--zips", nargs=2, type=Path)
    i = sub.add_parser("iris")
    i.add_argument("model", type=Path)
    i.add_argument("--cell-mm", type=float, default=8.0)
    a = ap.parse_args()
    if a.what == "trees":
        wrote = build_trees({"oak": a.oak, "pine": a.pine}, dict(zip(("oak", "pine"), a.zips)) if a.zips else None)
    else:
        wrote = build_iris(a.model, a.cell_mm)
    for p in wrote:
        print(f"{p.relative_to(ROOT)}  {p.stat().st_size} B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
