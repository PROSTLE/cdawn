"""B02 seventh review: the paired R_COMM 50 table (pair50.txt) and gate item 4 (gate4.md, read as 07 D126) recomputed
from the runs.jsonl files alone, no cdawn import and none of the worker's scripts. Recovery is given both ways: the
flight driver's `recovery_whole_again_s` (what gate4.md prints) and the batch metric `conveyor_recovery_s` (07 D121).

    python recompute_tables.py
"""
import collections
import json
import statistics as st

B = "eval_results/"
rd = lambda p: [json.loads(l) for l in open(B + p)]
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
P5 = ("baseline", "ber_1e-4", "combined", "fail1", "fail3")


def idx(rows, r_comm, seeds=range(1, 6), profiles=P5):
    return {(r["job"]["seed"], r["profile"]): r for r in rows
            if float(r["job"]["params"]["R_COMM"]) == r_comm and r["profile"] in profiles and r["job"]["seed"] in seeds}


old, line = rd("w33cal_20261116/runs.jsonl"), rd("w33_20261118/runs.jsonl")
b50, f6 = rd("b02_worker7_20261118/batch50/runs.jsonl"), rd("w33f6_20261118/runs.jsonl")
print("== 1. pair50: R_COMM 50, seeds 1-5, Part 1's five profiles, paired")
sets = [("old planner", idx(old, 50)), ("16-slot line", idx(line, 50)), ("split, batch50", idx(b50, 50)),
        ("split, w33f6 seeds 1-5", idx(f6, 50))]
keys = sorted(set.intersection(*(set(d) for _n, d in sets)))
print(f"paired runs: {len(keys)}")
print("| | " + " | ".join(n for n, _d in sets) + " |")
print("|---" * (len(sets) + 1) + "|")
for name, k, f in (("sites found", "sites_found", 1), ("reports inside 10 s", "in_deadline", 1),
                   ("connectivity %", "connectivity", 100), ("appearance -> detection s", "spawn_to_detect_mean_s", 1)):
    print(f"| {name} | " + " | ".join(f"{st.mean(d[x]['metrics'][k] * f for x in keys if d[x]['metrics'].get(k) is not None):.2f}"
                                      for _n, d in sets) + " |")
for h in HARD:
    print(f"| {h} (sum) | " + " | ".join(str(sum(d[x]["metrics"][h] for x in keys)) for _n, d in sets) + " |")
print("| closest pair m | " + " | ".join(f"{min(d[x]['metrics']['min_sep_m'] for x in keys):.2f}" for _n, d in sets) + " |")
same = all(json.dumps(sets[2][1][x]["metrics"], sort_keys=True) == json.dumps(sets[3][1][x]["metrics"], sort_keys=True) for x in keys)
print(f"batch50 and w33f6 (seeds 1-5) metrics identical run for run: {same}")
print("\nper profile, found / inside 10 s / connectivity %:")
for p in P5:
    ks = [x for x in keys if x[1] == p]
    print(f"  {p:9s} " + " | ".join(f"{st.mean(d[x]['metrics']['sites_found'] for x in ks):.1f} / "
                                     f"{st.mean(d[x]['metrics']['in_deadline'] for x in ks):.1f} / "
                                     f"{100 * st.mean(d[x]['metrics']['connectivity'] for x in ks):.1f}" for _n, d in sets))
print("\n== 2. gate item 4 from w33f6_20261118/runs.jsonl")
g = collections.defaultdict(list)
for r in f6:
    g[(float(r["job"]["params"]["R_COMM"]), r["profile"])].append(r)
dup = [k for k, v in collections.Counter((float(r["job"]["params"]["R_COMM"]), r["profile"], r["job"]["seed"]) for r in f6).items() if v > 1]
print(f"runs {len(f6)}, groups {len(g)}, seeds per group {sorted({len(v) for v in g.values()})}, duplicates {dup}")
bad = [(k, r["job"]["seed"]) for k, rs in g.items() for r in rs if any(r["metrics"][h] for h in HARD) or not r["metrics"]["all_home"]]
print(f"runs with a hard-constraint event or not all home: {bad}")
print(f"tolerated overtime (sum): {sum(r['metrics'].get('sortie_overtime_tolerated', 0) for r in f6)}")
print(f"closest pair {min(r['metrics']['min_sep_m'] for r in f6):.2f} m; longest sortie {max(r['metrics']['longest_sortie_s'] for r in f6):.1f} s")
for p in ("baseline", "ber_1e-4"):
    m = [r["metrics"] for r in g[(100.0, p)]]
    c, d = min(x["connectivity"] for x in m), min(x["in_deadline"] for x in m)
    print(f"R_COMM 100 {p}: worst seed connectivity {100 * c:.2f} %, inside 10 s {d} -> {'PASS' if c >= 0.9 and d >= 9 else 'FAIL'}")
print("distinct flights per group (connectivity, closest pair, longest sortie identical across seeds?):",
      sorted({len({(r['metrics']['connectivity'], r['metrics']['min_sep_m'], r['metrics']['longest_sortie_s']) for r in rs}) for rs in g.values()}))
print("\n== 3. recovery, both measures, seed 1 (every seed is the same flight)")
print("| R_COMM | profile | failed | 16-slot line: whole again (gate4.md) / conveyor_recovery_s (D121) | split: same |")
print("|---|---|---|---|---|")
for rc in (100.0, 75.0, 50.0):
    for p in ("fail1", "fail3", "combined"):
        a = next(r for r in line if float(r["job"]["params"]["R_COMM"]) == rc and r["profile"] == p and r["job"]["seed"] == 1)
        b = next(r for r in f6 if float(r["job"]["params"]["R_COMM"]) == rc and r["profile"] == p and r["job"]["seed"] == 1)
        print(f"| {rc:.0f} | {p} | {a['conveyor']['failed_drone']} / {b['conveyor']['failed_drone']} | "
              f"{a['conveyor']['recovery_whole_again_s']} / {a['metrics']['conveyor_recovery_s']} | "
              f"{b['conveyor']['recovery_whole_again_s']} / {b['metrics']['conveyor_recovery_s']} |")
