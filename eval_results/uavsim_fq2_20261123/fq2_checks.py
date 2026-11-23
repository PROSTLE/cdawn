"""FLIGHTS_PENDING row 2 in `uavsim` (07 D209, D206, D197, D211), from the runner's events and the archive's pose log.
    python fq2_checks.py <archive.tar.gz> <events.jsonl[.gz]> > fq2_checks.txt
Events: the live changes and the GCS's answers, the drones' adoption, take-offs per line, reports and latency, loss
judgements, runner gaps, mission end. Poses (`tools/uavsim_bag_check.py`'s reader; airborne = more than 1 m above the
drone's own lowest point, 07 S47): the closest airborne pair before 300 s, 300-900 s and after 900 s (mission time) against
the live R_SAFE; every landing timed from leaving 40 m above the pad to below 1 m (the apron tool rebuilds only the first
line, so it pairs the successor's entries with the old line's: its FAIL line is that mismatch); and every take-off from a
pad within 25 m whose climb (lift-off to 20 m) overlaps a landing's descent (40 m to below 1 m)."""
import collections, gzip, itertools, json, math, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from uavsim_bag_check import find_bag, read_poses  # noqa: E402

A, p = Path(sys.argv[1]), sys.argv[2]
ev = [json.loads(l) for l in (gzip.open(p, "rt") if p.endswith(".gz") else open(p))]
c = collections.Counter(e.get("ev") for e in ev)
t0 = next(e["t_start"] for e in ev if e.get("ev") == "conveyor_schedule" and "t_start" in e)
m = lambda t: round(t - t0, 2)  # noqa: E731
print(f"events {len(ev)}; conveyor t_start (runner) {t0}; mission = runner - t_start")
print("\n== live changes and the GCS's answers")
for e in ev:
    if e.get("ev") in ("inject_schedule", "param_set", "conveyor_change_kept", "conveyor_change_announced",
                       "conveyor_schedule") or e.get("ev", "").startswith("inject_"):
        print(f"  runner {e['t']:.3f} (mission {m(e['t'])}) {e['ev']}",
              json.dumps({k: e[k] for k in e if k not in ('t', 'ev', 'roster', 'turns')})[:260])
ad = [e for e in ev if e.get("ev") == "conveyor_change"]
print(f"\n== drones that adopted the announced change: {len({e['drone'] for e in ad})}, runner "
      f"{min(e['t'] for e in ad):.2f}-{max(e['t'] for e in ad):.2f}" if ad else "\n== no conveyor_change")
ent = [e for e in ev if e.get("ev") == "conveyor_entry"]
first = [e for e in ent if m(e["t"]) < 2000]
succ = [e for e in ent if m(e["t"]) >= 2000]
print(f"\n== take-offs: {len(ent)}; first line {len(first)} (last mission {max(m(e['t']) for e in first)}), "
      f"successor {len(succ)}")
for e in succ:
    print(f"  mission {m(e['t'])} {e['drone']} entry {e['entry']}")
for k in ("conveyor_turn_missed", "conveyor_turn_withheld", "conveyor_launch_held", "conveyor_landed_out",
          "drone_lost_detected", "battery_fault_detected", "runner_error", "runner_slow_step", "bridge_ordered"):
    print(f"{k} {c.get(k, 0)}")
st = [e["t"] for e in ev if e.get("ev") == "state"]
g = sorted(((b - a, a) for a, b in zip(st, st[1:])), reverse=True)
print(f"\n== runner: {len(st)} state records; gaps over 1.5 s: {sum(x > 1.5 for x, _ in g)}; largest "
      f"{[(round(x, 2), round(a, 1)) for x, a in g[:3]]}")
reps = {}
for e in ev:
    if e.get("ev") == "gcs_report" and e["marker_id"] not in reps:
        reps[e["marker_id"]] = (round(e["t"], 1), e["latency_s"], e.get("t_detect"))
print(f"\n== reports: {len(reps)} markers {sorted(reps)}; inside 10 s: {sum(v[1] <= 10 for v in reps.values())}")
for k, v in sorted(reps.items()):
    print(f"  marker {k}: detected mission {m(v[2]) if v[2] else None}, reported mission {m(v[0])}, latency {v[1]} s")
for e in ev:
    if e.get("ev") == "mission_end":
        print(f"\nmission_end runner {e['t']} (mission {m(e['t'])}) why {e['why']}")

with tempfile.TemporaryDirectory() as tmp:
    S = read_poses(find_bag(A, Path(tmp)))
names = sorted({n for _, d in S for n in d})
low = {n: min(d[n][2] for _, d in S if n in d) for n in names}
start = {n: next(d[n] for _, d in S if n in d) for n in names}
h = lambda n, xyz: xyz[2] - low[n]  # noqa: E731
print(f"\n== poses: {len(S)} samples, sim {S[0][0]:.1f}-{S[-1][0]:.1f} s; mission = pose time - {t0} (runner clock; "
      f"conveyor_check: pose - runner = -0.09 s)")
WIN = [("before 300 s", -1e9, 300, 20.0), ("300-900 s", 300, 900, 20.0), ("after 900 s", 900, 1e9, 21.0)]
best = {w[0]: (math.inf, None) for w in WIN}
below = collections.Counter()
for t, d in S:
    mt = t - t0
    air = [(n, d[n]) for n in d if h(n, d[n]) > 1.0]
    for (a, pa), (b, pb) in itertools.combinations(air, 2):
        dd = math.dist(pa, pb)
        for w, lo, hi, rs in WIN:
            if lo <= mt < hi:
                if dd < best[w][0]:
                    best[w] = (dd, (a, b, round(mt, 1)))
                if dd < rs:
                    below[w] += 1
print("\n== closest airborne pair by window (mission time), against the live R_SAFE")
for w, lo, hi, rs in WIN:
    print(f"  {w}: {best[w][0]:.2f} m {best[w][1]}; R_SAFE {rs:g} m; samples below: {below[w]}")
# landings and climbs
land, climb = [], []
for n in names:
    tr = [(t, h(n, d[n])) for t, d in S if n in d]
    for i in range(1, len(tr)):
        if tr[i - 1][1] >= 1.0 > tr[i][1]:                      # touchdown
            j = i
            while j > 0 and tr[j][1] < 40.0:
                j -= 1
            land.append((n, tr[j][0], tr[i][0]))
        if tr[i - 1][1] <= 1.0 < tr[i][1]:                      # lift-off
            j = i
            while j < len(tr) - 1 and tr[j][1] < 20.0:
                j += 1
            climb.append((n, tr[i][0], tr[j][0]))
dur = [b - a for _, a, b in land]
print(f"\n== landings from pose: {len(land)}; 40 m -> below 1 m: median {sorted(dur)[len(dur)//2]:.2f} s, "
      f"max {max(dur):.2f} s ({max(land, key=lambda x: x[2]-x[1])[0]})")
print(f"   successor's landings (mission after 2414 s take-offs): "
      f"{[(n, round(a - t0, 1), round(b - a, 2)) for n, a, b in land if a - t0 > 2900]}")
ov = []
for n, a, b in land:
    for k, ca, cb in climb:
        if k != n and math.dist(start[n][:2], start[k][:2]) <= 25.0 and ca < b and cb > a:
            ov.append((n, k, round(math.dist(start[n][:2], start[k][:2]), 1), round(a - t0, 1), round(ca - t0, 1)))
print(f"   climbs within 25 m overlapping a descent: {len(ov)} {ov[:10]}")
