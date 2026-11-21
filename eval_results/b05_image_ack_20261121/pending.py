"""B06 item 4's target: markers whose report reached the GCS but none of whose images ever completed there ("image
pending" on the console's report card at the end), summed over every flight log under an out dir.
    python eval_results/b05_image_ack_20261121/pending.py <out dir> [<out dir> ...]"""
import json, sys
from pathlib import Path

for d in sys.argv[1:]:
    n_logs = pend = reported = 0
    where = []
    for p in sorted(Path(d).rglob("events.jsonl")):
        n_logs += 1
        rep, img = set(), set()
        for line in open(p):
            if '"gcs_report"' in line:
                e = json.loads(line); rep.add(e["marker_id"] if e["marker_id"] is not None else e["key"])
            elif '"gcs_image_complete"' in line:
                e = json.loads(line); m = e["key"].split(":")[1]
                img.add(int(m) if m.isdigit() else e["key"])     # a marker by id, a report with no marker by its key
        miss = rep - img
        reported += len(rep); pend += len(miss)
        if miss: where.append((p.parent.name, sorted(map(str, miss))))
    print(f"{d}: {n_logs} flights, {reported} sites reported, {pend} with no complete image: {where}")
