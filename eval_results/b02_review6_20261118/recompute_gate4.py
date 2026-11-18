"""B02 sixth review: gate item 4 recomputed from the batch's runs.jsonl alone (no gate4.py, no cdawn import)."""
import json, sys, collections, statistics as st
rows = [json.loads(l) for l in open(sys.argv[1])]
print(f"runs: {len(rows)}")
key = lambda r: (r["job"]["params"]["R_COMM"], r["profile"])
g = collections.defaultdict(list)
for r in rows: g[key(r)].append(r)
seeds = collections.Counter(key(r) for r in rows)
print("groups:", len(g), "seeds per group:", sorted(set(seeds.values())))
dup = collections.Counter((key(r), r["job"]["seed"]) for r in rows)
print("duplicate (group, seed):", [k for k, v in dup.items() if v > 1])
hard = ["collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime"]
bad = [(key(r), r["job"]["seed"], {h: r["metrics"][h] for h in hard if r["metrics"][h]}) for r in rows
       if any(r["metrics"][h] for h in hard) or not r["metrics"]["all_home"]]
print("runs with a hard-constraint event or not all home:", bad)
print("tolerated overtime (sum):", sum(r["metrics"].get("sortie_overtime_tolerated", 0) for r in rows))
print("min_sep over all runs: %.2f m" % min(r["metrics"]["min_sep_m"] for r in rows))
print("longest sortie over all runs: %.1f s" % max(r["metrics"]["longest_sortie_s"] for r in rows))
print("commit/run_dir sample:", rows[0]["conveyor"]["run_dir"])
print()
print("| R_COMM | profile | n | fleet | connectivity | in 10 s | found | min sep | sep viol | flat | overtime | interventions | last down |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for k in sorted(g, key=lambda k: (-k[0], k[1])):
    rs = g[k]; m = [r["metrics"] for r in rs]
    print(f"| {k[0]:.0f} | {k[1]} | {len(rs)} | {sorted(set(r['job']['fleet'] for r in rs))} | "
          f"{100*st.mean(x['connectivity'] for x in m):.1f} % | {st.mean(x['in_deadline'] for x in m):.1f} | "
          f"{st.mean(x['sites_found'] for x in m):.1f} | {min(x['min_sep_m'] for x in m):.2f} | "
          f"{sum(x['separation_violations'] for x in m)} | {sum(x['out_of_charge'] for x in m)} | "
          f"{sum(x['sortie_overtime'] for x in m)} | {sum(x['safety_interventions'] for x in m)} | "
          f"{min(r['conveyor']['last_down_s'] for r in rs):.0f}-{max(r['conveyor']['last_down_s'] for r in rs):.0f} s |")
print()
print("Asserted at R_COMM 100 (D126): baseline and ber_1e-4, connectivity >= 90 %, reports inside 10 s >= 9 of 10")
for p in ("baseline", "ber_1e-4"):
    m = [r["metrics"] for r in g[(100.0, p)]]
    c = st.mean(x["connectivity"] for x in m); d = st.mean(x["in_deadline"] for x in m)
    lo_c = min(x["connectivity"] for x in m); lo_d = min(x["in_deadline"] for x in m)
    print(f"  {p}: mean {100*c:.2f} % (worst seed {100*lo_c:.2f} %), in 10 s mean {d:.2f} (worst seed {lo_d}) ->",
          "PASS" if c >= 0.9 and d >= 9 else "FAIL")
print()
print("sites spawned per run:", sorted(collections.Counter(r["metrics"]["sites_spawned"] for r in rows).items()))
print("connectivity identical across seeds?")
for k in sorted(g, key=lambda k: (-k[0], k[1])):
    cs = sorted(set(round(r["metrics"]["connectivity"], 4) for r in g[k]))
    print(f"  {k}: {len(cs)} distinct values {cs[:4]}{'...' if len(cs) > 4 else ''}")
