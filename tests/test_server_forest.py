"""Brief B06 step 5 (08 U15, U16): the organisers' trees and Iris in the console, display only.

- the forest the console sends in `uavsim` mode has their tree count, species and positions (their roi_forest files);
- every converted asset keeps its licence and source next to it, and none carries an e-mail address (CLAUDE.md §3.9);
- `cdawn/autonomy` imports nothing from `cdawn.server` and opens no tree or mesh file (03 S17).
"""

from __future__ import annotations

import ast
import base64
import json
import re
from pathlib import Path

import numpy as np
import pytest
import yaml

from cdawn.server import organiser_forest as F

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "web" / "vendor"


@pytest.mark.skipif(not (F.default_dir() / "roi_forest.yaml").exists(), reason="organisers' checkout not beside the repo")
def test_their_forest_equals_their_files():
    got = F.load()
    assert "error" not in got, got
    meta = yaml.safe_load((F.default_dir() / "roi_forest.yaml").read_text(encoding="utf-8"))
    trees = np.frombuffer(base64.b64decode(got["data"]), dtype=np.float32).reshape(-1, 4)
    assert got["n"] == len(trees) == meta["tree_count"] == 726
    assert got["counts"] == [meta["generator_args"]["oak"], meta["generator_args"]["pine"]]
    listed = np.array(meta["trees"], dtype=float)
    assert np.abs(trees[:, :2] - listed).max() <= F.ROUNDING_M + 1e-4      # float32 of a 3-decimal pose
    assert got["generator_seed"] == 20251007


def test_a_forest_that_disagrees_with_its_yaml_is_refused(tmp_path):
    (tmp_path / "roi_forest.sdf").write_text(
        '<visual name="Oak_Tree_1_bark">\n <pose>1.000 2.000 0 0 0 0.5</pose>', encoding="utf-8")
    (tmp_path / "roi_forest.yaml").write_text("tree_count: 1\ntrees:\n  - [1.00, 2.50]\n", encoding="utf-8")
    assert "differ" in F.load(tmp_path)["error"]
    (tmp_path / "roi_forest.yaml").write_text("tree_count: 1\ntrees:\n  - [1.00, 2.00]\n", encoding="utf-8")
    assert F.load(tmp_path)["n"] == 1
    assert "not found" in F.load(tmp_path / "missing")["error"]


@pytest.mark.parametrize("folder,licence", [("fuel/oak_tree_7", "Creative Commons Zero"),
                                            ("fuel/pine_tree_6", "Creative Commons Zero"),
                                            ("iris", "LGPL-3.0")])
def test_every_asset_keeps_its_licence_and_no_email(folder, licence):
    d = VENDOR / folder
    src = (d / "SOURCE.md").read_text(encoding="utf-8")
    assert licence in src and "SHA-256" in src
    if folder == "iris":
        assert (d / "LICENSE").exists() and (d / "NOTICE.md").exists()
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    assert mesh.get("triangles", 0) > 0
    for f in d.iterdir():
        if f.suffix in (".md", ".json", ".config", "") and f.is_file():
            assert not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", f.read_text(encoding="utf-8", errors="ignore")), f


def test_iris_is_light_enough_for_24_drones():
    mesh = json.loads((VENDOR / "iris" / "mesh.json").read_text(encoding="utf-8"))
    assert mesh["triangles"] <= 15000 and mesh["triangles_in"] > 200000
    assert len(mesh["rotors"]) == 4 and {r["spin"] for r in mesh["rotors"]} == {"cw", "ccw"}


def test_autonomy_never_reaches_the_console_or_the_meshes():
    for p in (ROOT / "cdawn" / "autonomy").rglob("*.py"):
        src = p.read_text(encoding="utf-8")
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                mod = ("." * node.level) + (node.module or "")
                assert "server" not in mod.split("."), (p, mod)
            elif isinstance(node, ast.Import):
                assert not any(a.name.startswith("cdawn.server") for a in node.names), p
        for word in ("roi_forest", "mesh.json", "vendor/fuel", "vendor/iris", ".dae"):
            assert word not in src, (p, word)
