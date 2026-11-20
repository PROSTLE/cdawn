"""Reviewer's recompute (no project code): runner liveness from the periodic `state` snapshots only, all-event gaps,
and the closest airborne pair from the snapshots' positions (1 Hz, coarser than the pose log), for one events log.
usage: python -I recompute.py <events.jsonl.gz> <t_from_runner|loss>"""
import json, gzip, math, sys, itertools
ev = [json.loads(l) for l in gzip.open(sys.argv[1], "rt")]
loss = next((e["t"] for e in ev if e.get("ev") == "disturbance" and e.get("kind") == "uav_failure"), None)
drop = next((e["t"] for e in ev if e.get("ev") == "disturbance" and "t_max" in json.dumps(e).lower()), None)
dist = [(e["t"], e.get("kind"), e.get("mission_t")) for e in ev if e.get("ev") == "disturbance"]
print("disturbances (runner t, kind, mission t):", dist)
snap = [e for e in ev if e.get("ev") == "state" and "drones" in e]
ts = [e["t"] for e in snap]
gaps = sorted(((b - a, a) for a, b in zip(ts, ts[1:])), reverse=True)
print("periodic snapshots", len(snap), "first", ts[0], "last", ts[-1])
print("largest snapshot gaps (s, starting at runner t):", [(round(g, 2), round(a, 1)) for g, a in gaps[:8]])
for name, t0 in (("loss", loss), ("drop", drop)):
    if t0 is not None:
        print(f"largest after the {name} ({t0}):", [(round(g, 2), round(a, 1)) for g, a in gaps if a >= t0][:4])
allt = sorted(e["t"] for e in ev if "t" in e)
ag = sorted(((b - a, a) for a, b in zip(allt, allt[1:])), reverse=True)
print("largest gaps between any two events:", [(round(g, 2), round(a, 1)) for g, a in ag[:5]])
slow = [e for e in ev if e.get("ev") == "runner_slow_step"]
if slow:
    print("runner_slow_step", len(slow), "max wall", max(e["wall_s"] for e in slow), "max sim", max(e["sim_s"] for e in slow))
best = (math.inf,)
for e in snap:
    air = [(n, d["pos"]) for n, d in e["drones"].items() if d.get("phase") == "AIR" and d.get("pos") and d["pos"][2] > 1.0]
    for (a, p), (b, q) in itertools.combinations(air, 2):
        d = math.dist(p, q)
        if d < best[0]:
            best = (d, e["t"], a, b, p, q)
print("closest airborne pair in the 1 Hz snapshots: %.2f m at runner t %.1f, %s / %s" % best[:4], best[4:])
