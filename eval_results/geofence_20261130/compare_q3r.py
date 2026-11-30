"""Twin only. Does each disturbance react the same inside the combined run ('all') as on its own?
caused(X) = reactions of run X not in the baseline run 'none' (same kind/drone/turn, time within 0.5 s).
The two switch-offs use 'ab' (both together, as the Q3 re-fly already flies them).
Expected in 'all' = baseline + caused(outage) + caused(ab) + caused(loss) + caused(emerg)."""
import json, sys
from pathlib import Path

T = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "q3r"
R = {p.stem[5:]: json.loads(p.read_text()) for p in T.glob("twin_*.json")}


def key(e):
    return (e["ev"], e.get("drone"), e.get("kind"), e.get("turn"), e.get("name"))


def items(run):
    return [(round(e["t"], 1), key(e)) for e in R[run]["reactions"] if e["ev"] != "residual_resized"]


def minus(xs, ys):
    left, pool = [], list(ys)
    for x in xs:
        j = next((i for i, y in enumerate(pool) if y[1] == x[1] and abs(y[0] - x[0]) <= 0.5), None)
        if j is None:
            left.append(x)
        else:
            pool.pop(j)
    return left


base = items("none")
caused = {x: minus(items(x), base) for x in ("outage", "ab", "loss", "emerg")}
for x, c in caused.items():
    print(f"{x}: {len(c)} reactions beyond the baseline")
expected = base + [e for c in caused.values() for e in c]
got = items("all")
missing, extra = minus(expected, got), minus(got, expected)
print(f"\nall: {len(got)} reactions, expected {len(expected)}; missing {len(missing)}, extra {len(extra)}")
for name, xs in (("missing", missing), ("extra", extra)):
    for e in xs[:25]:
        print(f"  {name}: {e}")
cols = ("sites_found", "in_deadline", "connectivity", "min_sep_m", "longest_sortie_s", "hard_constraint_events",
        "line_takeoffs", "outer_launches", "conveyor_recovery_s", "all_home")
print("\n| run | " + " | ".join(cols) + " |\n|---|" + "---|" * len(cols))
for k in ("none", "outage", "a", "b", "ab", "loss", "emerg", "all"):
    if k in R:
        print(f"| {k} | " + " | ".join(str(R[k].get(c)) for c in cols) + " |")
print("\napplied (all):", [(a.get("t"), a.get("cmd"), a.get("name") or a.get("victim")) for a in R["all"]["applied"]])
print("\n| run | fence: drones ever outside the organisers' geofence | drone-s outside | deepest (m) | twin geofence_exit events |")
print("|---|---|---|---|---|")
for k in ("none", "outage", "a", "b", "ab", "loss", "emerg", "all"):
    f = T / f"fence_{k}.json"
    if k in R and f.exists():
        fw = json.loads(f.read_text())
        print(f"| {k} | {fw['drones_outside']} | {fw['drone_s_outside']} | {fw['max_depth_m']} | {R[k].get('geofence_exits')} |")
OLD = Path(__file__).resolve().parent.parent / "q3r_combined_20261130" / "twin"
if OLD.exists():
    print("\nAgainst the hand-in code 81beeb5 (`../q3r_combined_20261130/twin/`), same runs:")
    print("| run | sites old → new | inside 10 s | route to the mast | closest pair (m) | outer launches | recovery (s) |")
    print("|---|---|---|---|---|---|---|")
    for k in ("none", "outage", "a", "b", "ab", "loss", "emerg", "all"):
        o = OLD / f"twin_{k}.json"
        if k in R and o.exists():
            o = json.loads(o.read_text()); n = R[k]
            print(f"| {k} | {o['sites_found']} → {n['sites_found']} | {o['in_deadline']} → {n['in_deadline']} | "
                  f"{o['connectivity']} → {n['connectivity']} | {o['min_sep_m']} → {n['min_sep_m']} | "
                  f"{o['outer_launches']} → {n['outer_launches']} | {o['conveyor_recovery_s']} → {n['conveyor_recovery_s']} |")
