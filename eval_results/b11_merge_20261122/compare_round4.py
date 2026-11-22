"""B11 merge (07 D210), twin: B11's set flown on the merged tree against B11's round 4 on its branch (`6dcfd9f`).
Per flight: flown or refused on each side, sites found, connectivity, reports inside 10 s, hard-constraint events
(collisions, separation violations, fence exits, flat batteries, sorties over the limit not tolerated), closest pair,
longest sortie, and whether every metric is identical. Usage:
    python compare_round4.py <branch results dir> <merged results dir> > compare_round4.md"""
import glob, json, sys
from pathlib import Path

A, B = Path(sys.argv[1]), Path(sys.argv[2])
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")


def load(p):
    try:
        return json.load(open(p))
    except FileNotFoundError:
        return None


def cell(r):
    if r is None:
        return "not flown", "-", "-", "-", "-", "-", "-"
    if r.get("refused") or r.get("crash"):
        return ("REFUSED" if r.get("refused") else "CRASH"), "-", "-", "-", "-", "-", "-"
    m = r["metrics"]
    hard = sum(int(m.get(k) or 0) for k in HARD) + int(r.get("sep_violations") or 0)
    return ("flown", f"{m['sites_found']}/{m['sites_spawned']}", f"{m['connectivity']:.3f}", str(m.get("in_deadline")),
            str(hard), f"{r.get('min_sep_m')}", f"{m.get('longest_sortie_s')}")


tags = sorted({Path(f).stem for f in glob.glob(str(B / "*.json"))} | {Path(f).stem for f in glob.glob(str(A / "*.json"))})
hdr = ["flight", "branch", "merged", "sites branch -> merged", "connectivity", "inside 10 s", "hard events (merged)",
       "closest pair m (merged)", "longest sortie s (merged)", "metrics identical"]
print("| " + " | ".join(hdr) + " |")
print("|" + "---|" * len(hdr))
tot_hard, flown = 0, 0
for t in tags:
    ra, rb = load(A / f"{t}.json"), load(B / f"{t}.json")
    a, b = cell(ra), cell(rb)
    same = "-"
    if ra and rb and ra.get("metrics") and rb.get("metrics"):
        same = "yes" if ra["metrics"] == rb["metrics"] else "no"
    if b[0] == "flown":
        flown += 1
        tot_hard += int(b[4])
    print(f"| {t} | {a[0]} | {b[0]} | {a[1]} -> {b[1]} | {a[2]} -> {b[2]} | {a[3]} -> {b[3]} | {b[4]} | {b[5]} | {b[6]} | {same} |")
print(f"\nmerged: {flown} flights flown, {tot_hard} hard-constraint events in all")
