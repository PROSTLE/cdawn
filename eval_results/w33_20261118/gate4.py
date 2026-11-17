"""B02 gate item 4 (the 00 §4 gate) on the batch, read as 07 D126, from the per-run JSON files of the driver.

Asserted: at R_COMM 100, `baseline` and `ber_1e-4`: connectivity >= 90 % and reports inside 10 s >= 9 of 10 (mean
over seeds); in every run at every range: 0 collisions, 0 separation violations, 0 geofence exits, 0 flat batteries,
0 overtime sorties (the twin's tolerated ones counted apart), every drone on its own pad at the end. Reported: the
other profiles, the time the last drone is down, safety-layer command changes, recovery.

    python eval_results/w33_20261118/gate4.py eval_results/w33_20261118/runs.jsonl   (or the local runs/ folder)
"""
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

src = Path(sys.argv[1])
if src.suffix == ".jsonl":                      # runs.jsonl (committed): the driver's record is under "conveyor"
    rows = []
    for line in src.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        rows.append({**r["conveyor"], "metrics": r["metrics"]})
else:                                           # the driver's per-run JSON files (local: `runs/` is not committed)
    rows = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(src.glob("*_s*_r*.json"))]
g = defaultdict(list)
for r in rows:
    g[(r["r_comm"], r["profile"])].append(r)
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
ok_all = True
print(f"{len(rows)} runs\n")
print("| `R_COMM` | profile | runs | fleet | connectivity (mean, min) | inside 10 s (mean of 10) | found (mean) | "
      "closest pair (min, m) | hard-constraint events (coll / sep / fence / flat / overtime) | tolerated overtime | "
      "all home | last drone down (s) | command changes (mean) | recovery (mean, s) | asserted |")
print("|" + "---|" * 15)
for (rc, prof) in sorted(g, key=lambda k: (-k[0], k[1])):
    rs = g[k := (rc, prof)]
    m = [r["metrics"] for r in rs]
    con = [x["connectivity"] for x in m]
    ind = [x["in_deadline"] / max(x["sites_spawned"], 1) * 10.0 for x in m]
    hard = [sum(x[h] or 0 for x in m) for h in HARD]
    home = all(r["all_home"] for r in rs)
    tol = sum(x.get("sortie_overtime_tolerated") or 0 for x in m)
    rec = [r["recovery_whole_again_s"] for r in rs if r.get("recovery_whole_again_s") is not None]
    asserted = []
    good = sum(hard) == 0 and home
    if rc == 100 and prof in ("baseline", "ber_1e-4"):
        asserted.append("conn, 10 s")
        good = good and st.mean(con) >= 0.90 and st.mean(ind) >= 9.0
    asserted.append("hard, home")
    ok_all = ok_all and good
    print(f"| {rc:g} | `{prof}` | {len(rs)} | {rs[0]['fleet']} | {100 * st.mean(con):.1f} %, {100 * min(con):.1f} % | "
          f"{st.mean(ind):.1f} | {st.mean(x['sites_found'] for x in m):.1f} | {min(x['min_sep_m'] for x in m):.2f} | "
          f"{' / '.join(map(str, hard))} | {tol} | {home} | {max(r['last_down_s'] for r in rs):.1f} | "
          f"{st.mean(r['safety_interventions_acting'] for r in rs):.1f} | {st.mean(rec) if rec else '–'} | "
          f"{'PASS' if good else 'FAIL'} ({', '.join(asserted)}) |")
print(f"\nGate item 4 as read by 07 D126: {'PASS' if ok_all else 'FAIL'}")
sys.exit(0 if ok_all else 1)
