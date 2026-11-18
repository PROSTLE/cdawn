"""B02 seventh review: figures of one twin run recomputed from its raw logs alone (events.jsonl, judge.jsonl), no cdawn
import. Connectivity: airborne drone-time connected to the GCS, from `topology` rows (as the batch defines it). Closest
pair: airborne drones (z > 1 m) at every 1 s state row, 3D. Reports inside 10 s: unique marker ids whose image reached
the GCS within 10 s of the detection (`gcs_image_complete`, else the report's latency). Recovery: from the failure to
the end of the last period-long window before the line's end in which fewer drones were ever on station than slots.

    python recompute_raw.py <run log dir> [...]
"""
import itertools
import json
import math
import sys


def one(d):
    ev = [json.loads(l) for l in open(f"{d}/events.jsonl")]
    jd = [json.loads(l) for l in open(f"{d}/judge.jsonl")]
    sch = next(e for e in ev if e.get("ev") == "conveyor_schedule")
    n, P, end = sch["n_slots"], sch["period_s"], sch["line_end_s"]
    air = conn = 0.0
    last = None
    for e in ev:
        if e.get("ev") == "topology":
            if last is not None:
                dt = e["t"] - last
                a = set(e["airborne"])
                air += dt * len(a)
                conn += dt * len(a & set(e["connected"]))
            last = e["t"]
    rows = [e for e in ev if e.get("ev") == "state" and "drones" in e]
    best = (math.inf, None)
    for r in rows:
        ps = [(k, v["pos"]) for k, v in r["drones"].items() if v["pos"][2] > 1.0 and v.get("status") != "failed"]
        for (a, p), (b, q) in itertools.combinations(ps, 2):
            dd = math.dist(p, q)
            if dd < best[0]:
                best = (dd, (r["t"], a, b))
    held = [(r["t"], sum(1 for v in r["drones"].values() if v["state"] == "WORKING")) for r in rows]
    end = min(end, held[-1][0])
    fails = [e for e in ev if e.get("ev") == "disturbance" and e.get("kind") == "uav_failure"]
    rec = []
    for f in fails:
        tf, a, short = f["t"], f["t"], []
        while a + P <= end + 1e-9:
            if max((k for t, k in held if a <= t < a + P), default=0) < n:
                short.append((a, a + P))
            a += P
        rec.append((f["drone"], tf, 0.0 if not short else (None if short[-1][1] + P > end + 1e-9 else round(short[-1][1] - tf, 1)),
                    [(round(x), round(y)) for x, y in short]))
    img = {e["key"]: e for e in ev if e.get("ev") == "gcs_image_complete"}
    found, inside = set(), set()
    for e in ev:
        if e.get("ev") == "gcs_report" and e.get("marker_id") is not None:
            found.add(e["marker_id"])
            lat = img[e["key"]]["t"] - e["t_detect"] if e["key"] in img else e["latency_s"]
            if lat <= 10.0:
                inside.add(e["marker_id"])
    sorties = [j for j in jd if j["ev"] == "sortie"]
    print(f"== {d.rstrip('/').split('/')[-1]}")
    print(f"slots {n}, period {P:.1f} s; connectivity {conn / air:.4f}; closest airborne pair {best[0]:.2f} m at {best[1]}")
    print(f"sites found {len(found)}, reports inside 10 s {len(inside)}; longest sortie {max(s['duration_s'] for s in sorties):.1f} s "
          f"of {sorties[0]['t_max_s']:.0f}; sorties {len(sorties)}, ended {sorted({s['end'] for s in sorties})}")
    for drone, tf, r, short in rec:
        print(f"failure: {drone} at {tf:.0f} s; recovery {r} s; windows short {short}")


for d in sys.argv[1:]:
    one(d)
