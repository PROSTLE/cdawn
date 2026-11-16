"""The twin's recorder: the shared event log plus the truth log `judge.jsonl` (ground truth: site
spawns, collisions, separation) — judge side only, and only the twin can write it (05 W2.1)."""

from __future__ import annotations

import json
from pathlib import Path

from ..eval.recorder import EventRecorder, _default, code_version  # noqa: F401  (code_version re-exported)


class Recorder(EventRecorder):
    def __init__(self, run_dir: Path | None, ring: int = 400):
        super().__init__(run_dir, ring)
        self.judge: list[dict] = []
        self._jg = open(run_dir / "judge.jsonl", "a", encoding="utf-8") if run_dir is not None else None

    def truth(self, rec: dict) -> None:
        self.judge.append(rec)
        if self._jg:
            self._jg.write(json.dumps(rec, default=_default) + "\n")
            self._jg.flush()

    def close(self) -> None:
        super().close()
        if self._jg:
            self._jg.close()
        self._jg = None
