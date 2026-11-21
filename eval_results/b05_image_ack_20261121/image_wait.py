"""B06 item 4: per site, the wait from its first report at the GCS to its first complete image there (any drone's),
over every flight log under each out dir: what the console's "image pending" lasts. Prints the sum, the mean, the
worst, and how many sites waited over 10 s.
    python eval_results/b05_image_ack_20261121/image_wait.py <out dir> [<out dir> ...]"""
import json, sys
from pathlib import Path

for d in sys.argv[1:]:
    waits = []
    for p in sorted(Path(d).rglob("events.jsonl")):
        rep, img = {}, {}
        for line in open(p):
            if '"gcs_report"' in line:
                e = json.loads(line); m = e["marker_id"] if e["marker_id"] is not None else e["key"]
                rep.setdefault(m, e["t"])
            elif '"gcs_image_complete"' in line:
                e = json.loads(line); m = e["key"].split(":")[1]; m = int(m) if m.isdigit() else e["key"]
                img.setdefault(m, e["t"])
        for m, t in rep.items():
            waits.append((round(img[m] - t, 2) if m in img else float("inf"), p.parent.name, m))
    w = sorted(x[0] for x in waits)
    fin = [x for x in w if x != float("inf")]
    print(f"{d}: {len(w)} sites; wait report -> first image: sum {sum(fin):.1f} s, mean {sum(fin) / max(len(fin), 1):.2f} s, "
          f"worst {max(w, default=0)} s, over 10 s {sum(x > 10 for x in w)}, never {len(w) - len(fin)}")
    for x in sorted(waits, reverse=True)[:5]:
        print("   ", x)
