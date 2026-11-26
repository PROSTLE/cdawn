"""Compare the merge-check flights (07 D241) with main's merge-check records of the same flights
(eval_results/b14_merge_20261126/records/, code c120f9e; main's later commits ef7f680/3fb3d48 touch only the console).
Prints, per flight, whether the metrics dict, the schedule flown and the conveyor schedule are identical."""
import json, sys
from pathlib import Path
D = Path(__file__).parent
REF = D.parent / "b14_merge_20261126" / "records"
KEYS = ("metrics", "schedule_flown", "conveyor_schedule")
bad = 0
for variant in ("off", "on"):
    for p in sorted((D / variant).glob("*.json")):
        a, b = json.loads(p.read_text()), json.loads((REF / p.name).read_text())
        same = {k: a.get(k) == b.get(k) for k in KEYS}
        m = a["metrics"]
        sites = m.get("sites_found", m.get("found"))
        print(f"{variant:3} {p.stem:28} " + "  ".join(f"{k}={'same' if v else 'DIFF'}" for k, v in same.items()))
        bad += not all(same.values())
print("all identical" if bad == 0 else f"{bad} flight(s) differ")
sys.exit(1 if bad else 0)
