"""Pair the land-out and pad-only flights (twin). Usage: python compare.py [R_COMM ...]"""
import json, sys
from pathlib import Path
H = Path(__file__).parent
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")

def ev_counts(rec):
    f = next(Path(rec["run_dir"]).rglob("events.jsonl"))
    c = {}
    for line in f.open():
        e = json.loads(line).get("ev")
        if e in ("excursion_launch", "excursion_to_spot", "excursion_down"):
            c[e] = c.get(e, 0) + 1
    return c

rcs = [int(x) for x in sys.argv[1:]] or [50, 100]
print("| R_COMM | seed | sites (out / pad) | inside 10 s | route to GCS | pieces flown | on open ground | closest pair m | hard events |")
print("|---|---|---|---|---|---|---|---|---|")
tot = {}
for rc in rcs:
    for s in range(1, 6):
        a, b = H / f"landout/conveyor_baseline_r{rc}_s{s}.json", H / f"padonly/conveyor_baseline_r{rc}_s{s}_padonly.json"
        if not (a.exists() and b.exists()):
            continue
        ra, rb = json.loads(a.read_text()), json.loads(b.read_text())
        ma, mb = ra["metrics"], rb["metrics"]
        ca, cb = ev_counts(ra), ev_counts(rb)
        ha, hb = sum(ma[k] or 0 for k in HARD), sum(mb[k] or 0 for k in HARD)
        print(f"| {rc} | {s} | {ma['sites_found']} / {mb['sites_found']} | {ma['in_deadline']} / {mb['in_deadline']} | "
              f"{ma['connectivity']:.3f} / {mb['connectivity']:.3f} | {ca.get('excursion_launch',0)} / {cb.get('excursion_launch',0)} | "
              f"{ca.get('excursion_to_spot',0)} / {cb.get('excursion_to_spot',0)} | {ma['min_sep_m']} / {mb['min_sep_m']} | {ha} / {hb} |")
        t = tot.setdefault(rc, [0, 0, 0, 0, 0])
        t[0] += 1; t[1] += ma["sites_found"]; t[2] += mb["sites_found"]; t[3] += ma["in_deadline"]; t[4] += mb["in_deadline"]
for rc, t in tot.items():
    n = t[0]
    print(f"\nR_COMM {rc}, {n} seeds: sites {t[1]/n:.2f} land-out -> {t[2]/n:.2f} pad-only; inside 10 s {t[3]/n:.2f} -> {t[4]/n:.2f}")
