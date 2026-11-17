"""B02 fifth review: a run recomputed from its raw logs with no cdawn code (CLAUDE.md §8): connectivity
(airborne drone-ticks with a route to the GCS / airborne drone-ticks, topology rows), closest airborne pair
(1 s state rows, 3D: coarser than the twin's own every-tick figure), every marker's appearance, first
detection, GCS report and whether the report came inside 10 s of detection, the line's reach in x (the
easternmost/westernmost x of any drone WORKING), and the longest sortie.

    python eval_results/b02_review5_20261118/recompute_raw.py <run folder> [...]
"""
import gzip
import itertools
import json
import math
import sys
from pathlib import Path

def _rows(d: Path, name: str) -> list:
    f = d / name
    fh = open(f) if f.exists() else gzip.open(str(f) + ".gz", "rt")
    return [json.loads(x) for x in fh]


for d in map(Path, sys.argv[1:]):
    ev = _rows(d, "events.jsonl")
    jd = _rows(d, "judge.jsonl")
    air = con = 0
    for e in ev:
        if e.get("ev") == "topology":
            air += len(e["airborne"])
            con += len([x for x in e["connected"] if x in e["airborne"]])
    best, xs = (1e9, None), []
    for e in ev:
        if e.get("ev") == "state" and "drones" in e:
            fl = {n: v for n, v in e["drones"].items() if v.get("state") not in ("CHARGING", "PAD_READY", "LOST", "DEAD")
                  and v.get("pos") and v["pos"][2] > 1.0}
            for (a, p), (b, q) in itertools.combinations(fl.items(), 2):
                dd = math.dist(p["pos"], q["pos"])
                if dd < best[0]:
                    best = (dd, (e["t"], a, b, p["state"], q["state"]))
            xs += [v["pos"][0] for v in fl.values() if v["state"] == "WORKING"]
    spawn = {r["marker_id"]: r for r in jd if r.get("ev") == "site_spawned"}
    det, rep = {}, {}
    for e in ev:
        if e.get("ev") == "detection":
            det.setdefault(e["marker_id"], e["t"])
        if e.get("ev") == "gcs_report":
            mid = e.get("marker_id", e.get("id"))
            rep.setdefault(mid, e["t"])
    sorties = [r["duration_s"] for r in jd if r.get("ev") == "sortie"]
    print(f"== {d.name}")
    print(f"connectivity {con / max(air, 1):.4f}; closest airborne pair {best[0]:.2f} m at {best[1]}; "
          f"line reach x {min(xs):.1f} .. {max(xs):.1f} m; longest sortie {max(sorties):.1f} s; sorties {len(sorties)}")
    inside = 0
    for m, r in sorted(spawn.items()):
        dt = det.get(m)
        rt = rep.get(m)
        ok = dt is not None and rt is not None and rt - dt <= 10.0
        inside += ok
        print(f"  marker {m}: xy ({r['xy'][0]:7.1f}, {r['xy'][1]:7.1f}) appears {r['t']:7.1f}  detected "
              f"{'-' if dt is None else f'{dt:7.1f}'}  reported {'-' if rt is None else f'{rt:7.1f}'}  inside 10 s {ok}")
    print(f"  reports inside 10 s: {inside} of {len(spawn)}")
