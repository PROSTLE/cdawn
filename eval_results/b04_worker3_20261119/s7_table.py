"""B04 S7: before / after table from `s7_fly.py`'s result files (twin, B10's case).

    python eval_results/b04_worker3_20261119/s7_table.py eval_results/b04_worker3_20261119/s7/before_5d96b44 \
        eval_results/b04_worker3_20261119/s7/after_a6e25fe
"""
import json
import sys
from pathlib import Path

b, a = Path(sys.argv[1]), Path(sys.argv[2])
K = ("acting", "connectivity", "sites_found", "in_deadline", "min_sep_m", "separation_violations", "collisions",
     "geofence_exits", "out_of_charge", "sortie_overtime", "longest_sortie_s", "turns_missed", "wall_s")
print(f"| flight | beacon error sigma, rate | " + " | ".join(f"{k} before / after" for k in K) + " |")
print("|" + "---|" * (len(K) + 2))
for f in sorted(b.glob("*.json")):
    x, y = json.loads(f.read_text()), json.loads((a / f.name).read_text())
    print(f"| {f.stem} | {x['beacon_track_error']} | " + " | ".join(f"{x.get(k)} / {y.get(k)}" for k in K) + " |")
print("\nacting interventions before, by kind:")
for f in sorted(b.glob("*.json")):
    x = json.loads(f.read_text())
    print(f"  {f.stem}: {x['acting_by_kind']}  by tag {x['acting_by_tag']}")
    for r in x["acting_list"]:
        print(f"    t {r['t']:7.1f} {r['drone']} <- {r['other']} entries {r['entries']} phases {r['phases']} "
              f"dv {r['dv']} cpa {r['min_cpa_m']}")
