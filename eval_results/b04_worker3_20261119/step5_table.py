"""B04 step 5: emergency response before (the turn switched off) and after (the turn), from fly_gate.py's result files
and the run logs' `sweep_turn` events.

    python eval_results/b04_worker3_20261119/step5_table.py <before dir> <after dir>
"""
import gzip
import json
import sys
from pathlib import Path


def turn_of(res):
    d = Path(res["run_dir"])
    for name in ("events.jsonl.gz", "events.jsonl"):
        f = d / name
        if f.exists():
            op = gzip.open if name.endswith(".gz") else open
            with op(f, "rt") as fh:
                for line in fh:
                    if '"sweep_turn"' in line:
                        return json.loads(line)
    return None


b, a = Path(sys.argv[1]), Path(sys.argv[2])
H = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
print("| flight | response s (02) before / after | GCS: over without / with turn, turned | hard events before / after "
      "| all home before / after | connectivity before / after | finds in 10 s before / after |")
print("|---|---|---|---|---|---|---|")
rows = []
for f in sorted(b.glob("*.json")):
    x, y = json.loads(f.read_text()), json.loads((a / f.name).read_text())
    mx, my = x["metrics"], y["metrics"]
    tv = turn_of(y) or {}
    hx, hy = "/".join(str(mx.get(k)) for k in H), "/".join(str(my.get(k)) for k in H)
    print(f"| {f.stem} | {mx.get('emergency_response_s')} / {my.get('emergency_response_s')} | "
          f"{tv.get('over_s')} / {tv.get('over_turned_s')}, {tv.get('turn')} | {hx} / {hy} | {x['all_home']} / "
          f"{y['all_home']} | {mx.get('connectivity')} / {my.get('connectivity')} | {mx.get('in_deadline')} / "
          f"{my.get('in_deadline')} |")
    rows.append((mx.get("emergency_response_s"), my.get("emergency_response_s")))
ok = [r for r in rows if None not in r]
if ok:
    print(f"\nmean response: before {sum(r[0] for r in ok) / len(ok):.1f} s, after {sum(r[1] for r in ok) / len(ok):.1f} s "
          f"over {len(ok)} flights; within 60 s: before {sum(r[0] <= 60 for r in ok)}, after {sum(r[1] <= 60 for r in ok)}")
