"""B02 sixth review: the kill criterion's comparison (00 §4) recomputed from the two runs.jsonl files alone: Part 1's
calibrated baseline (w33cal_20261116) against the gate batch (w33_20261118), paired on seed, profile and R_COMM."""
import json, statistics as st, sys
def load(p): return {(r["job"]["seed"], r["profile"], float(r["job"]["params"]["R_COMM"])): r["metrics"]
                     for r in map(json.loads, open(p))}
a, b = load(sys.argv[1]), load(sys.argv[2])
keys = sorted(set(a) & set(b))
print(f"paired runs: {len(keys)}; profiles {sorted(set(k[1] for k in keys))}; seeds {sorted(set(k[0] for k in keys))}")
for r in (100.0, 50.0):
    ks = [k for k in keys if k[2] == r]
    f = lambda d, m: st.mean(d[k][m] for k in ks)
    print(f"R_COMM {r:.0f} ({len(ks)} pairs): connectivity {100*f(a,'connectivity'):.1f} % -> {100*f(b,'connectivity'):.1f} %; "
          f"inside 10 s {f(a,'in_deadline'):.2f} -> {f(b,'in_deadline'):.2f}; found {f(a,'sites_found'):.2f} -> "
          f"{f(b,'sites_found'):.2f}; separation violations {sum(a[k]['separation_violations'] for k in ks)} -> "
          f"{sum(b[k]['separation_violations'] for k in ks)}; worst pair {min(a[k]['min_sep_m'] for k in ks):.2f} -> "
          f"{min(b[k]['min_sep_m'] for k in ks):.2f} m")
