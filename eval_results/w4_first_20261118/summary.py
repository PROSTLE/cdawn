"""B04 step 1: per profile and R_COMM over the three varied seeds, from flights.jsonl (every flight's JSON from B02's
flight driver): hard-constraint events, closest pair, connectivity, reports inside 10 s, sites found, losses by slot
kind, 07 D121 recovery, the GCS's loss alarms.

    python eval_results/w4_first_20261118/summary.py eval_results/w4_first_20261118/flights.jsonl
"""
import json
import sys
from collections import defaultdict

rows = [json.loads(line) for line in open(sys.argv[1], encoding="utf-8")]
g = defaultdict(list)
for r in rows:
    g[(r["profile"], r["r_comm"])].append(r)
print("| profile | `R_COMM` | runs | coll / sep / fence / flat / overtime (tolerated) | closest pair (m) | "
      "connectivity % (min–max) | inside 10 s (mean) | found (mean) | losses: link / search / off station | "
      "D121: recovered (s) / never | loss alarms (min–max) |")
print("|" + "---|" * 11)
for (p, rc), rs in sorted(g.items()):
    m = [r["metrics"] for r in rs]
    hard = [sum(x[k] for x in m) for k in ("collisions", "separation_violations", "geofence_exits", "out_of_charge",
                                           "sortie_overtime")]
    tol = sum(x.get("sortie_overtime_tolerated", 0) for x in m)
    cov = [100 * x["connectivity"] for x in m if x.get("connectivity") is not None]
    ls = [x for y in m for x in (y.get("conveyor_losses") or [])]
    link = sum(1 for x in ls if x.get("slot_kind") == "link")
    search = sum(1 for x in ls if x.get("slot_kind") == "search")
    rec = sorted(x["recovery_s"] for x in ls if x.get("recovery_s") is not None)
    nev = sum(1 for x in ls if x.get("never"))
    al = [r["drone_lost_alarms"] for r in rs]
    print(f"| `{p}` | {rc:g} | {len(rs)} | {' / '.join(map(str, hard))} ({tol}) | {min(x['min_sep_m'] for x in m)} | "
          f"{min(cov):.1f}–{max(cov):.1f} | {sum(x['in_deadline'] for x in m) / len(m):.2f} of "
          f"{sum(x['sites_spawned'] for x in m) / len(m):.1f} | {sum(x['sites_found'] for x in m) / len(m):.2f} | "
          f"{link} / {search} / {len(ls) - link - search} | {', '.join(f'{v:g}' for v in rec) or '–'} / {nev} | "
          f"{min(al)}–{max(al)} |")
