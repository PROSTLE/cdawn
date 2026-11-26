#!/usr/bin/env python3
"""Check a run's mission log against the organisers' LOGGING.md (03 S71; 07 D241) and print what the judges will read.

    python tools/mission_log_check.py <run dir | run dir/mission_log | mission.jsonl> [--manifest manifest.json]

Exit code 1 on any problem. Reads only our own log; works on any machine (no ROS 2, no simulator)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdawn.eval.mission_log import DIRNAME, FILENAME, validate  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("path", type=Path)
    ap.add_argument("--manifest", type=Path, help="the run's manifest: drone names to check `vehicle` against "
                                                  "(default: the fleet in the mission start record)")
    a = ap.parse_args(argv)
    p = a.path
    if p.name == FILENAME:
        p = p.parent
    names = None
    if a.manifest:
        from cdawn.config import load_manifest_file
        names = {v.name for v in load_manifest_file(str(a.manifest)).vehicles}
    summary, problems = validate(p, names)
    s = dict(summary)
    print(json.dumps({k: s.get(k) for k in ("records", "by_kind", "comms_types", "comms_per_drone_s",
                                             "sim_time_span_s")}, indent=1))
    st, en = s.get("start") or {}, s.get("end") or {}
    print(f"start {st.get('sim_time')} s ({st.get('clock')}); {en.get('event')} {en.get('sim_time')} s: {en.get('note')}")
    for r in s.get("reports", []):
        print(f"  report marker {r['marker_id']:>3} at {r['sim_time']:>9.2f} s by {r['vehicle']} "
              f"via {r['vehicles'] or 'direct'}: {r['image']}")
    for pr in problems:
        print("PROBLEM", pr)
    print("OK" if not problems else f"{len(problems)} problem(s) in {p / DIRNAME if p.name != DIRNAME else p}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
