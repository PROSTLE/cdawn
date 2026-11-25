"""B14-6 (07 D234): which spares the outer search (07 D223, D226) gives a piece to, and how many spares are free while
its first round flies, in the reference flights on `5439ba7` (twin, fleet 24). Standard library only; reads the raw
events.jsonl. Every drone named here is a spare (the line's roster is uav_0-17 at R_COMM 50 and uav_0-13 at
100 on this layout); "first round" = pieces launched before the first piece is down.

    python3 outer_spares.py <root holding runs/> [<root> ...]
"""
import collections, glob, json, sys
from pathlib import Path

roots = [Path(a) for a in sys.argv[1:]]
rows = collections.defaultdict(list)
for root in roots:
    for d in sorted(glob.glob(str(root / "runs/km1000/conveyor_*"))):
        tag = Path(d).name
        if tag.endswith("_to") or "_n" in tag.split("_s")[-1]:
            continue
        f = glob.glob(d + "/**/events.jsonl", recursive=True)
        if not f:
            continue
        rc = tag.split("_r")[-1].split("_")[0]
        ev = [json.loads(l) for l in open(f[0])]
        exc = sorted((e["t0"], e["t_land"], e["drone"]) for e in ev if e.get("ev") == "excursion_ordered")
        if not exc:
            continue
        drones = sorted({x[2] for x in exc}, key=lambda n: int(n.split("_")[1]))
        first = [x for x in exc if x[0] < exc[0][1]]          # launched before the first piece is down: round one
        rows[rc].append((tag, len(exc), drones, len(first)))
for rc, rs in sorted(rows.items(), key=lambda kv: int(kv[0])):
    sets = collections.Counter(tuple(r[2]) for r in rs)
    print(f"R_COMM {rc}: {len(rs)} flights; drones given a piece: " +
          "; ".join(f"{', '.join(k)} ({n} flights)" for k, n in sets.most_common(4)))
    print(f"  pieces flown per flight {min(r[1] for r in rs)}-{max(r[1] for r in rs)}, "
          f"first-round pieces {min(r[3] for r in rs)}-{max(r[3] for r in rs)}")
