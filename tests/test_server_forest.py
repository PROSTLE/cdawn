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
    assert got["n"] == len(trees) == meta["tree_count"] == 1452          # uavsim d7e9ca8 (03 S68): the 1 km forest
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


# ---------------------------------------------------------------- 08 U18: their whole look; the console's pace
@pytest.mark.skipif(not (F.default_dir() / "roi_forest.sdf").exists(), reason="organisers' checkout not beside the repo")
def test_their_look_is_read_from_their_files_and_only_for_their_world():
    from cdawn.server import app as server
    look = F.load_look()
    assert len(look["grass_xy"]) == 4624 and look["grass_tile_m"] == 15.0   # 1 km (03 S68)
    assert len(look["posts"]) == 201 and {a["name"] for a in look["axes"]} == {"r", "g", "b"}
    assert set(look["props"]) == {"survivor", "wreckage", "tent", "crate", "signal_fire"}
    assert all(p["shape"] in ("box", "cylinder", "capsule", "cone", "sphere") for v in look["props"].values() for p in v)
    assert len(look["props"]["signal_fire"]) == 5               # flame, embers and the template's three logs
    assert server.organiser_look([-500, 500, -500, 500]) is not None
    assert server.organiser_look([-250, 250, -250, 250]) is None  # the old 500 m twin world is no longer theirs


def test_no_truth_reaches_the_look():
    """Their site objects are shapes per type only; where a site is comes from our reports (web/scene/organiser.js)."""
    look = F.load_look()
    text = json.dumps(look.get("props", {}))
    assert "aruco_id" not in text and "site_" not in text
    js = (ROOT / "web" / "scene" / "organiser.js").read_text(encoding="utf-8")
    assert "found" in js and "truth" not in js.split("// ")[0]


def test_the_console_summary_does_not_rerun_the_analyser(tmp_path, monkeypatch):
    """07 D171: the feasibility line comes from the line the GCS flies; the analyser is not run once a second."""
    import threading
    from cdawn.autonomy import formation
    from cdawn.server import app as server
    c = server.Controller.__new__(server.Controller)
    c.lock = threading.RLock()
    c.speed, c.paused, c.judge_view, c.sim, c.metrics = 4.0, True, False, None, None
    c.log, c.seq, c._ei, c._ji, c.metric_cache, c.sitrep_cache, c.t_metrics = [], 0, 0, 0, {}, {}, -1e9
    c.cfg = {"scenario": "uavsim_forest_500", "seed": 3, "fleet": None, "params": {}, "log_dir": str(tmp_path)}
    c.reset(c.cfg)
    c.slow_payload()
    calls = []
    real = formation.design
    monkeypatch.setattr(formation, "design", lambda *a, **k: calls.append(1) or real(*a, **k))
    for _ in range(3):
        c.sim.step()
        c.slow_payload()
    assert calls == []
