"""B05: pose-log and event checks of the combined uavsim flight (flight_9c1bffc/).
    python combined_checks.py <tools dir of 9c1bffc> <archive> <events.jsonl.gz> > flight_9c1bffc/combined_checks.txt
Fence (B10 review's box, every pose and airborne only), the T_MAX_BATTERY drop (sorties over the dropped limit, the
land-outs on their own spots and their spacing, the bridge recall as the spare and the GCS logged it), every landing's
descent from pose (last sample above 1 m below cruise to the first within 0.5 m of the ground), the radio-off drone, and
the runner's gaps (no `state` record)."""
import gzip, itertools, json, math, sys, tempfile
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import uavsim_bag_check as b  # noqa: E402

with tempfile.TemporaryDirectory() as td:
    s = b.read_poses(b.find_bag(Path(sys.argv[2]), Path(td)))
ev = [json.loads(x) for x in gzip.open(sys.argv[3], "rt")]
t0 = next(e["t_start"] for e in ev if e.get("ev") == "conveyor_schedule" and "t_start" in e)
POSE_MINUS_RUNNER = -0.11            # conveyor_check_flight.json "clock"
short = lambda n: n.rsplit("_", 1)[-1]

# fence: B10 review's box x -399..250, y -250..250
for lab, keep in (("every pose", lambda z: True), ("airborne (z > 1 m)", lambda z: z > 1.0)):
    xs = [(p[0], t, n) for t, ps in s for n, p in ps.items() if keep(p[2])]
    ys = [(p[1], t, n) for t, ps in s for n, p in ps.items() if keep(p[2])]
    print("fence, %s: west %.2f east %.2f south %.2f north %.2f m inside" % (
        lab, min(xs)[0] + 399, 250 - max(xs)[0], min(ys)[0] + 250, 250 - max(ys)[0]))

# sorties from pose (airborne z > 1 m), as bag_check
names = sorted({n for _, ps in s for n in ps})
sorties = []
for n in names:
    up = None
    for t, ps in s:
        if n not in ps:
            continue
        a = ps[n][2] > 1.0
        if a and up is None:
            up = t
        elif not a and up is not None:
            sorties.append((n, up, t)); up = None
    if up is not None:
        sorties.append((n, up, s[-1][0]))

drop = next(e for e in ev if e.get("ev") == "disturbance" and e.get("name") == "T_MAX_BATTERY")
t_drop = drop["t"] + POSE_MINUS_RUNNER
print(f"\nT_MAX_BATTERY drop to {drop['value']} min: mission time {drop['mission_t']} s, pose time {t_drop:.1f} s")
lim = drop["value"] * 60.0
print("airborne at the drop: drone, take-off, flown at the drop, touchdown, sortie, over the dropped limit")
for n, up, dn in sorties:
    if up <= t_drop <= dn:
        print(f"  {short(n):>3} {up:8.1f} {t_drop - up:7.1f} {dn:8.1f} {dn - up:7.1f}  {'OVER by %.1f s' % (dn - up - lim) if dn - up > lim else '-'}")
print("longest sortie overall %.1f s (%s)" % max((dn - up, short(n)) for n, up, dn in sorties))

# land-outs: own spot, spacing
outs = {e["drone"]: tuple(e["xy"]) for e in ev if e.get("ev") == "conveyor_landed_out"}
last = s[-1][1]
print("\nland-outs (planned spot, final pose, offset):")
for n, xy in sorted(outs.items()):
    p = last[n]
    print(f"  {short(n):>3} spot {xy} final ({p[0]:.2f}, {p[1]:.2f}, {p[2]:.2f}) offset {math.dist(xy, p[:2]):.3f} m")
pairs = [(math.dist(outs[a], outs[c]), short(a), short(c)) for a, c in itertools.combinations(sorted(outs), 2)]
print("closest two land-out spots %.1f m (%s / %s)" % min(pairs) if pairs else "no land-outs")
print("closest two final land-out poses %.2f m" % min(math.dist(last[a][:2], last[c][:2])
                                                      for a, c in itertools.combinations(sorted(outs), 2)))
home = [math.dist(last[n][:2], s[0][1][n][:2]) for n in names if n not in outs]
print(f"the other {len(home)}: home within {max(home):.2f} m of their start")

# bridge: order, launch, recall (spare and GCS), down
print("\nbridge events (runner time, mission time = runner - %.3f):" % t0)
for e in ev:
    if e.get("ev", "").startswith("bridge"):
        print("  %8.1f %8.1f %s" % (e["t"], e["t"] - t0, json.dumps({k: v for k, v in e.items() if k != "t"})))
rs = [e for e in ev if e.get("ev") == "bridge_recalled"]; rg = [e for e in ev if e.get("ev") == "bridge_recalled_gcs"]
for a, g in zip(rs, rg):
    same = all(a.get(k) == g.get(k) for k in ("entry", "dropped", "clear", "spot"))
    print(f"  recall: spare and GCS agree on entry, dropped, clear, spot: {same}")

# landings from pose: descent = last sample with z within 1 m of the sortie's last cruise height -> first z < 0.5 m
print("\nlandings from pose (descent start -> within 0.5 m of the ground):")
rows = []
for n, up, dn in sorties:
    tr = [(t, ps[n][2]) for t, ps in s if n in ps and up <= t <= dn + 5]
    zc = max(z for t, z in tr if t >= dn - 120) if any(t >= dn - 120 for t, z in tr) else 0
    ts = max(t for t, z in tr if z >= zc - 1.0)
    tg = next((t for t, z in tr if t > ts and z < 0.5), dn)
    rows.append((tg - ts, short(n), round(zc, 1), round(ts, 1), "out" if n in outs and dn == max(d for m, u, d in sorties if m == n) else "pad"))
rows.sort(reverse=True)
print("  %d landings; longest five: %s" % (len(rows), [(round(r[0], 1),) + r[1:] for r in rows[:5]]))
print("  over 34.5 s: %s" % [r for r in rows if r[0] > 34.5])

# radio-off drone
off = [e for e in ev if e.get("ev") == "disturbance" and e.get("kind") in ("radio_out", "radio_on")]
for e in off:
    print(f"\n{e['kind']} {e.get('drone', '')} runner {e['t']:.1f} mission {e['mission_t']:.1f}")
if len(off) == 2:
    n = off[0]["drone"]
    tr = [(t, ps[n]) for t, ps in s if n in ps and off[0]["t"] <= t <= off[1]["t"]]
    print(f"  {short(n)} while silent: moved {math.dist(tr[0][1][:2], tr[-1][1][:2]):.1f} m, height {min(p[2] for _, p in tr):.1f}-{max(p[2] for _, p in tr):.1f} m")

# runner gaps
st = [e["t"] for e in ev if e.get("ev") == "state"]
gaps = sorted(((c - a, a) for a, c in zip(st, st[1:])), reverse=True)
print("\nrunner: %d state records, %.1f-%.1f s; largest gaps %s; over 3 s: %d" % (
    len(st), st[0], st[-1], [(round(g, 2), round(a, 1)) for g, a in gaps[:5]], sum(g > 3 for g, _ in gaps)))
print("runner_slow_step events: %d (9c1bffc predates 07 D178's log)" % sum(e.get("ev") == "runner_slow_step" for e in ev))
