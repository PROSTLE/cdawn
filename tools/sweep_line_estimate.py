#!/usr/bin/env python3
"""Superseded by tools/conveyor_estimate.py, which this now runs (brief B02: one analyser, so the
estimate and the code cannot disagree).

    python tools/sweep_line_estimate.py [same arguments as tools/conveyor_estimate.py]

The first version of this tool counted drones from geometry alone: no lane overlap, no arm between
the gate and the line, no apron limit, an assumed 210 s of every sortie off station. Its numbers
(00 §4 before 2026-11-16) were one search slot short at every range and ignored the apron, which is
what actually limits the line. NOT a simulation and not a result.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from conveyor_estimate import main  # noqa: E402

if __name__ == "__main__":
    main()
