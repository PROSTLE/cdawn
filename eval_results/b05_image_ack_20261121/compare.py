"""B06 item 4 gate: the same flights before and after the image acknowledgement change, per flight: images complete at
the GCS (`gcs_image_complete`, distinct report keys), those inside the deadline (`within_deadline`), reports inside 10 s
(`in_deadline` of the flight's result), sites found, hard-constraint events. Gate: 0 hard-constraint events, images
complete no fewer than before, reports inside 10 s no fewer than before (B06's request, the shared to-do note).

    python eval_results/b05_image_ack_20261121/compare.py <before out dir> <after out dir>
"""
import gzip
import json
import re
import sys
from pathlib import Path

HARD = ("separation_violations", "collisions", "geofence_exits", "out_of_charge", "sortie_overtime")


def images(run_dir):
    p = Path(run_dir) / "events.jsonl"
    if not p.exists():
        p = p.with_suffix(".jsonl.gz")
    op = gzip.open if p.suffix == ".gz" else open
    done, inside = set(), set()
    for line in op(p, "rt"):
        if '"gcs_image_complete"' not in line:
            continue
        e = json.loads(line)
        done.add(e["key"])
        if e.get("within_deadline"):
            inside.add(e["key"])
    return len(done), len(inside)


def flights(d):
    out = {}
    for j in sorted(Path(d).rglob("*.json")):
        r = json.loads(j.read_text())
        if "run_dir" not in r:
            continue
        run = next(Path(d).rglob(Path(r["run_dir"]).name), None)      # the flight's log folder, by its own name
        out[str(j.relative_to(d))] = (r, run)
    return out


def main(a, b):
    fa, fb = flights(a), flights(b)
    keys = sorted(set(fa) & set(fb))
    print(f"{len(fa)} flights before, {len(fb)} after, {len(keys)} in both; only in one: {sorted(set(fa) ^ set(fb))}")
    print("| flight | images complete b / a | images inside deadline b / a | reports inside 10 s b / a | sites b / a | hard b / a |")
    print("|---|---|---|---|---|---|")
    tot = {k: [0, 0] for k in ("img", "imgin", "rep", "sites", "hard")}
    worse = []
    for k in keys:
        (ra, da), (rb, db) = fa[k], fb[k]
        ia, ib = images(da), images(db)
        ha, hb = sum(ra.get(x, 0) for x in HARD), sum(rb.get(x, 0) for x in HARD)
        row = {"img": (ia[0], ib[0]), "imgin": (ia[1], ib[1]), "rep": (ra["in_deadline"], rb["in_deadline"]),
               "sites": (ra["sites_found"], rb["sites_found"]), "hard": (ha, hb)}
        for x, (u, v) in row.items():
            tot[x][0] += u
            tot[x][1] += v
        if ib[0] < ia[0] or rb["in_deadline"] < ra["in_deadline"] or hb > 0:
            worse.append(k)
        if row["img"][0] != row["img"][1] or row["rep"][0] != row["rep"][1] or row["imgin"][0] != row["imgin"][1] or hb:
            print(f"| {re.sub(r'.json$', '', k)} | " + " | ".join(f"{u} / {v}" for u, v in row.values()) + " |")
    print(f"\nflights not shown: the same on every column. Totals before / after: "
          + "; ".join(f"{x} {u} / {v}" for x, (u, v) in tot.items()))
    print(f"flights with fewer images complete, fewer reports inside 10 s, or a hard-constraint event after: {len(worse)} {worse}")
    return 1 if worse else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
