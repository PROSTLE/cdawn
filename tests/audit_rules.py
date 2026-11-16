"""Audit rules shared by tests/test_no_hardcode.py and tests/test_fairplay.py (docs/04 §3).

Kept separate from the tests so each rule can be exercised against a deliberately failing fixture.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "cdawn"

# ---------------------------------------------------------------- hardcode audit
HARDCODE_SCOPE_EXCLUDE = ("config", "twin", "server")   # config reads the world; twin is the simulator;
                                                        # server only hosts the twin (it never decides)
PORT_RANGES = ((5760, 5999), (14000, 15999))            # S7
BOUND_LITERALS = {250, -250, 500, 1000, 365, -365, 356, -356, 615, -615}   # area/GCS bounds (S1, S2, C1)
CAMERA_LITERALS = {640, 480, 115}                      # S8
MARKER_FLOATS = {3.0, 2.4}                             # S13, next to these names:
MARKER_NAMES = re.compile(r"plate|marker|size", re.I)
PARAM_LITERALS = {20, 50, 100}                         # S21, S22, next to these names:
PARAM_NAMES = re.compile(r"safe|comm|range|battery|endurance", re.I)
LATLON = re.compile(r"^-?\d{1,3}\.\d{6,}$")             # coordinates carry >= 6 decimals (S3); g = 9.80665 does not
BAD_STRINGS = (re.compile(r"udp:"), re.compile(r"/gimbal_cam/"))

# A reviewed exemption: (relative file, literal repr, reason). An exemption that matches nothing fails.
HARDCODE_EXEMPTIONS: list[tuple[str, str, str]] = [
    ("cdawn/comms/network.py", "1000", "seconds -> milliseconds unit conversion in summary()"),
    ("cdawn/backends/uavsim/link.py", "1000.0", "MS_PER_S: MAVLink time_boot_ms <-> seconds (and relative_alt mm -> m)"),
]


@dataclass
class Finding:
    file: str
    line: int
    value: str
    rule: str

    def __str__(self) -> str:
        return f"{self.file}:{self.line}: {self.value!s} — {self.rule}"


def _assign_target_names(tree: ast.AST) -> dict[int, str]:
    """Map line -> names being assigned/keyworded on that line (context for PARAM_LITERALS)."""
    out: dict[int, str] = {}
    for node in ast.walk(tree):
        names = []
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            tgts = node.targets if isinstance(node, ast.Assign) else [node.target]
            for t in tgts:
                names += [n.id for n in ast.walk(t) if isinstance(n, ast.Name)]
                names += [n.attr for n in ast.walk(t) if isinstance(n, ast.Attribute)]
        elif isinstance(node, ast.keyword) and node.arg:
            names.append(node.arg)
        elif isinstance(node, ast.Compare):
            names += [n.id for n in ast.walk(node) if isinstance(n, ast.Name)]
            names += [n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)]
        if names and hasattr(node, "lineno"):
            out[node.lineno] = out.get(node.lineno, "") + " " + " ".join(names)
    return out


def hardcode_findings(path: Path, rel: str | None = None) -> list[Finding]:
    rel = rel or path.relative_to(ROOT).as_posix()
    src = path.read_text(encoding="utf-8")
    tree = ast.parse(src)
    ctx = _assign_target_names(tree)
    out = []
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.body and isinstance(node.body[0], ast.Expr) and isinstance(getattr(node.body[0], "value", None), ast.Constant):
                docstrings.add(id(node.body[0].value))
    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant) or id(node) in docstrings:
            continue
        v = node.value
        line = getattr(node, "lineno", 0)
        if isinstance(v, bool):
            continue
        if isinstance(v, int):
            if any(a <= v <= b for a, b in PORT_RANGES):
                out.append(Finding(rel, line, repr(v), "looks like a simulator port (S7): read it from the manifest"))
            if v in BOUND_LITERALS:
                out.append(Finding(rel, line, repr(v), "area/GCS bound (S1/S2): use the manifest extent / GCS pose"))
            if v in CAMERA_LITERALS:
                out.append(Finding(rel, line, repr(v), "camera size/FOV (S8): use the CameraModel from config"))
            if v in PARAM_LITERALS and PARAM_NAMES.search(ctx.get(line, "")):
                out.append(Finding(rel, line, repr(v), "evaluator parameter (S22): read params.yaml / LiveParams"))
        elif isinstance(v, float):
            if v in MARKER_FLOATS and MARKER_NAMES.search(ctx.get(line, "")):
                out.append(Finding(rel, line, repr(v), "marker/plate size (S13): use the manifest marker spec"))
            if LATLON.match(repr(v)) and abs(v) <= 180 and abs(v) > 1:
                out.append(Finding(rel, line, repr(v), "latitude/longitude: use the manifest origin (S3)"))
            if v in BOUND_LITERALS:
                out.append(Finding(rel, line, repr(v), "area/GCS bound (S1/S2)"))
        elif isinstance(v, str):
            for pat in BAD_STRINGS:
                if pat.search(v):
                    out.append(Finding(rel, line, repr(v), "endpoint/topic string (S7/S8): read the manifest"))
    return out


def hardcode_scope() -> list[Path]:
    files = []
    for p in sorted(PKG.rglob("*.py")):
        parts = p.relative_to(PKG).parts
        if parts and parts[0] in HARDCODE_SCOPE_EXCLUDE:
            continue
        files.append(p)
    return files


# ---------------------------------------------------------------- fair-play audit
FAIRPLAY_SCOPE = ("autonomy", "comms", "models")        # + any backends/uavsim* when it exists
FORBIDDEN_IMPORT = "cdawn.twin"
FORBIDDEN_STRINGS = [
    (re.compile(r"ground_truth"), "S17: ground truth file is judge-only"),
    (re.compile(r"/world/"), "S17: Gazebo world/scene/pose topics are forbidden"),
    (re.compile(r"roi_forest\.yaml"), "S17: tree-position list (03 §5 Q5 pending) — treated as off limits"),
    (re.compile(r"\.sdf\b"), "S17: no parsing of world description files"),
    (re.compile(r"uavsim_runs"), "S17: no reading run archives during a run"),
    (re.compile(r"poselog|roi_schedule"), "S17: simulator truth sources"),
]
RTL_PATTERNS = [
    (re.compile(r"MAV_CMD_NAV_RETURN_TO_LAUNCH"), "S6: RTL flies into the forest; fly to the own pad"),
    (re.compile(r"^RTL$"), "S6: RTL mode string"),          # matched against the string constant's value
]


def fairplay_scope() -> list[Path]:
    files = []
    for p in sorted(PKG.rglob("*.py")):
        parts = p.relative_to(PKG).parts
        if not parts:
            continue
        if parts[0] in FAIRPLAY_SCOPE or (parts[0] == "backends" and len(parts) > 1 and parts[1].startswith("uavsim")):
            files.append(p)
    return files


def fairplay_findings(path: Path, rel: str | None = None) -> list[Finding]:
    rel = rel or path.relative_to(ROOT).as_posix()
    src = path.read_text(encoding="utf-8")
    tree = ast.parse(src)
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            level = node.level
            resolved = mod
            if level:
                pkg_parts = list(path.relative_to(ROOT).with_suffix("").parts[:-1])
                base = pkg_parts[: len(pkg_parts) - (level - 1)]
                resolved = ".".join(base + ([mod] if mod else []))
            if resolved.startswith(FORBIDDEN_IMPORT):
                out.append(Finding(rel, node.lineno, resolved, "S17: decision code must never import the twin (truth)"))
        elif isinstance(node, ast.Import):
            for a in node.names:
                if a.name.startswith(FORBIDDEN_IMPORT):
                    out.append(Finding(rel, node.lineno, a.name, "S17: decision code must never import the twin"))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            for pat, why in FORBIDDEN_STRINGS + RTL_PATTERNS:
                if pat.search(node.value):
                    out.append(Finding(rel, node.lineno, node.value[:40], why))
    for i, line in enumerate(src.splitlines(), 1):
        if re.search(r"command_long\w*\([^)]*\b20\b", line):
            out.append(Finding(rel, i, line.strip()[:60], "S6: MAV_CMD 20 is RETURN_TO_LAUNCH"))
    return out
