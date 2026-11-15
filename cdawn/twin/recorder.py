"""Run recorder: provenance + JSONL logs (docs/04 §4, docs/02 §4).

events.jsonl   autonomy-side and operator events (what the system knew and did)
judge.jsonl    ground-truth events (site spawns, collisions, separation) — judge side only
Both are append-only, flushed every write, so a crash keeps everything up to that point.
"""

from __future__ import annotations

import json
import os
import platform
import subprocess
import time
from collections import deque
from pathlib import Path

import numpy as np

from .. import __version__


def _default(o):
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (set, tuple)):
        return list(o)
    return str(o)


def code_version() -> str:
    """`git describe` of the checkout; without git (the Docker image) the version stamped at build
    time in $CDAWN_CODE_VERSION (05 W3.0)."""
    try:
        out = subprocess.run(["git", "describe", "--always", "--dirty"], capture_output=True, text=True,
                             timeout=5, cwd=Path(__file__).resolve().parents[2])
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    except OSError:
        pass
    stamped = os.environ.get("CDAWN_CODE_VERSION", "")
    if stamped and stamped != "unknown":
        return stamped
    return f"cdawn-{__version__}-nogit"


class Recorder:
    def __init__(self, run_dir: Path | None, ring: int = 400):
        self.dir = run_dir
        self.recent: deque = deque(maxlen=ring)
        self.events: list[dict] = []
        self.judge: list[dict] = []
        self._ev = self._jg = None
        if run_dir is not None:
            run_dir.mkdir(parents=True, exist_ok=True)
            self._ev = open(run_dir / "events.jsonl", "a", encoding="utf-8")
            self._jg = open(run_dir / "judge.jsonl", "a", encoding="utf-8")

    def provenance(self, **kw) -> dict:
        rec = {"ev": "provenance", "code_version": code_version(), "python": platform.python_version(),
               "numpy": np.__version__, "platform": platform.platform(),
               "wall_start_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **kw}
        self.event(rec)
        return rec

    def event(self, rec: dict, keep: bool = True) -> None:
        if keep:
            self.events.append(rec)
        if rec.get("ev") not in ("state", "topology", "plan_status"):
            self.recent.append(rec)
        if self._ev:
            self._ev.write(json.dumps(rec, default=_default) + "\n")
            self._ev.flush()

    def truth(self, rec: dict) -> None:
        self.judge.append(rec)
        if self._jg:
            self._jg.write(json.dumps(rec, default=_default) + "\n")
            self._jg.flush()

    def close(self) -> None:
        for f in (self._ev, self._jg):
            if f:
                f.close()
        self._ev = self._jg = None
