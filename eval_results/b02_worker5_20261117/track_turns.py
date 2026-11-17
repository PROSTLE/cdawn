"""Brief B02 fifth session, step 6(b): how far the drones on station are from their scheduled points around
the sweep's turns, from a kept run's 1 s state log (twin). The schedule is rebuilt as the run flew it
(`schedule_from_scenario`, fleet from the run folder's name; entry steps from the `conveyor_entry` events).

    python eval_results/b02_worker5_20261117/track_turns.py --rcomm 100 <run folder> [...]

Prints, per run: the largest distance from the scheduled point of any drone on station within 20 s after a
turn of the sweep (each turn: the line's rate changes sign), the seconds in which it is above 5 m after each
turn, and the largest away from the turns; and how close any airborne drone came to the geofence
(`ChainInputs.fence`, the box the analyser keeps every slot inside; 1 s samples).
"""
from __future__ import annotations

import argparse
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from cdawn.autonomy import conveyor as cv  # noqa: E402

sys.path.insert(0, str(ROOT / "eval_results" / "b02_review4_20261117"))
from recompute import rows, schedule  # noqa: E402

AFTER_S = 20.0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rcomm", type=float, required=True)
    ap.add_argument("dirs", nargs="+")
    a = ap.parse_args()
    for d in map(Path, a.dirs):
        fleet = int(re.search(r"_n(\d+)_", d.name).group(1))
        s, pads, _ep = schedule(a.rcomm, fleet)
        ev = rows(d, "events.jsonl")
        st = [e for e in ev if e.get("ev") == "state" and "drones" in e]
        entries = defaultdict(list)
        for e in ev:
            if e.get("ev") == "conveyor_entry":
                entries[e["drone"]].append((e["t"], e["entry"]))
        t_end = st[-1]["t"] if st else 0.0
        turns, prev, t = [], None, s.sweep_t0
        while t < t_end:                                  # the sweep's turns (rate changes sign)
            r = s.w_at(t + 0.05) - s.w_at(t)
            sg = (r > 1e-9) - (r < -1e-9)
            if prev is not None and sg != 0 and prev != 0 and sg != prev:
                turns.append(round(t, 1))
            if sg != 0:
                prev = sg
            t += 0.1
        worst_turn, worst_else, above = 0.0, 0.0, []
        x0, x1, y0, y1 = s.inp.fence
        fence_margin = min((min(v["pos"][0] - x0, x1 - v["pos"][0], v["pos"][1] - y0, y1 - v["pos"][1])
                            for e in st for v in e["drones"].values()
                            if v["status"] == "ok" and v["pos"][2] > 0.3), default=float("nan"))
        per_turn = defaultdict(float)
        for e in st:
            near = [x for x in turns if 0.0 <= e["t"] - x <= AFTER_S]
            for k, v in e["drones"].items():
                if v["status"] != "ok" or v["pos"][2] <= 0.3:
                    continue
                en = [x for x in entries.get(k, []) if x[0] <= e["t"]]
                if not en:
                    continue
                sp = s.where(e["t"], en[-1][1], pads[k])
                if sp.phase != cv.STATION:
                    continue
                dd = math.dist(sp.pos, v["pos"])
                if near:
                    worst_turn = max(worst_turn, dd)
                    per_turn[near[-1]] = max(per_turn[near[-1]], dd)
                    if dd > 5.0:
                        above.append((near[-1], e["t"]))
                else:
                    worst_else = max(worst_else, dd)
        secs = defaultdict(set)
        for x, tt in above:
            secs[x].add(tt)
        print(f"{d.name}: {len(turns)} turns; on station within {AFTER_S:.0f} s after a turn: largest "
              f"{worst_turn:.1f} m (per turn max {max(per_turn.values(), default=0.0):.1f}, median "
              f"{sorted(per_turn.values())[len(per_turn) // 2] if per_turn else 0.0:.1f} m), seconds above 5 m per "
              f"turn: max {max((len(v) for v in secs.values()), default=0)}; away from the turns: largest {worst_else:.1f} m; "
              f"closest to the geofence {fence_margin:.1f} m inside")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
