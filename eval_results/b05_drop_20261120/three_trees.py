"""B05 F2/F3: the drop flights of one set on three trees side by side, from each flight's summary `.json`:
`50982ac` alone, + the battery-rescale fix (07 D192), + the land-out turn fix (07 D193). Connectivity (route to the
mast, share of airborne time), sites found, reports inside the deadline, hard-constraint events.

    python eval_results/b05_drop_20261120/three_trees.py <set> <tree a> <tree b> <tree c>     # set: f3 or gate
"""
import json
import sys
from pathlib import Path

HARD = ("separation_violations", "collisions", "geofence_exits", "out_of_charge", "sortie_overtime")


def main(st, *trees):
    names = sorted(p.name for p in (Path(trees[0]) / "runs" / st).glob("*drop*.json"))
    print(f"| case | connectivity a / b / c | found a / b / c | inside 10 s a / b / c | hard a / b / c |")
    print("|---|---|---|---|---|")
    tot = [[0, 0, 0] for _ in trees]
    for n in names:
        r = [json.loads((Path(t) / "runs" / st / n).read_text()) for t in trees]
        hard = [sum(x[k] for k in HARD) for x in r]
        for i, x in enumerate(r):
            tot[i][0] += x["sites_found"]
            tot[i][1] += x["in_deadline"]
            tot[i][2] += hard[i]
        print(f"| {n[:-5]} | {' / '.join(f'{x['connectivity'] * 100:.1f} %' for x in r)} | "
              f"{' / '.join(str(x['sites_found']) for x in r)} | {' / '.join(str(x['in_deadline']) for x in r)} | "
              f"{' / '.join(map(str, hard))} |")
    print(f"\n{len(names)} drop flights; totals (found, inside 10 s, hard): "
          + "; ".join(f"{t}: {a[0]}, {a[1]}, {a[2]}" for t, a in zip("abc", tot)))


if __name__ == "__main__":
    main(sys.argv[1], *sys.argv[2:])
