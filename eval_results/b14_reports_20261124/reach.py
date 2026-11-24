"""B14-3 diagnosis: how often an outer-search drone has a route to the GCS while it searches, by distance from the GCS.
Standard library only; reads the per-second `state` snapshots of events.jsonl (position, `connected`). Twin only.

    python3 reach.py '<records glob>' [<root holding runs/> ...]

A drone-second counts when the drone's state is EXCURSION (out on an outer-search piece). Distance is from the apron
centre: the mean position of every drone in the first `state` snapshot, when all stand on their pads beside the mast
(on 1 km it comes out at the mast's own x, y).
"""
import json, sys, glob, math, collections, os


def main():
    pat, roots = sys.argv[1], sys.argv[2:] or ["."]
    bins = collections.defaultdict(lambda: [0, 0])
    n_f = 0
    for f in sorted(glob.glob(pat)):
        r = json.load(open(f))
        E = next((os.path.join(root, r["run_dir"], "events.jsonl") for root in roots
                  if os.path.exists(os.path.join(root, r["run_dir"], "events.jsonl"))), None)
        if E is None:
            print("no raw logs for", f); continue
        n_f += 1
        g = None
        for line in open(E):
            if '"ev": "state", "drones"' not in line:
                continue
            e = json.loads(line)
            if g is None:
                ps = [s["pos"] for s in e["drones"].values()]
                g = (sum(p[0] for p in ps) / len(ps), sum(p[1] for p in ps) / len(ps))
            for d, s in e["drones"].items():
                if s.get("state") != "EXCURSION":
                    continue
                b = int(math.dist(s["pos"][:2], g) // 100) * 100
                bins[b][0] += 1
                bins[b][1] += bool(s.get("connected"))
    print(f"{n_f} flights; apron centre {g}")
    print("| distance from the apron (m) | outer-search drone-s | with a route to the GCS |")
    print("|---|---|---|")
    for b in sorted(bins):
        n, c = bins[b]
        print(f"| {b}-{b + 100} | {n} | {c / n:.3f} |")
    n = sum(v[0] for v in bins.values()); c = sum(v[1] for v in bins.values())
    print(f"| all | {n} | {c / n:.3f} |")


main()
