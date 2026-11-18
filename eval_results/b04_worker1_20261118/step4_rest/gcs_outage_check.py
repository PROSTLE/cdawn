"""Brief B04 step 4, `gcs_outage` (W4.3): from the raw logs of step 1's flights (varied seeds 1-3, R_COMM 50 and 100),
does rotation go on from the clock, do launches follow the pad rule, and are the finds made during the outage
delivered after it in priority order? Compares each outage flight with `baseline` of the same seed and range (the same
varied take-offs). No `cdawn` import.

    python eval_results/b04_worker1_20261118/step4_rest/gcs_outage_check.py <logs dir> <scenario yaml> [outage profile]
    [baseline logs dir] [run tag suffix, e.g. _vary]
"""
import glob
import json
import sys
from pathlib import Path

import yaml

logs = Path(sys.argv[1])
prio = yaml.safe_load(open(sys.argv[2]))["scoring"]["priority"]
PROF = sys.argv[3] if len(sys.argv) > 3 else "gcs_outage"
BASE = Path(sys.argv[4]) if len(sys.argv) > 4 else logs
TAG = sys.argv[5] if len(sys.argv) > 5 else "_vary"


def load(d):
    ev = [json.loads(l) for l in open(d / "events.jsonl")]
    ju = [json.loads(l) for l in open(d / "judge.jsonl")]
    return ev, ju


def find(prof, rc, s, where=None):
    m = glob.glob(str((where or logs) / f"uavsim_forest_500_{prof}_R_COMM{rc}_n*{TAG}_s{s}_*"))
    return Path(m[0]) if m else None


print(f"Profile `{PROF}`:\n")
print("| `R_COMM` | seed | outage (s) | launches in outage: outage / baseline | all launches identical to baseline | "
      "turns missed / withheld | finds detected in outage | delivered after restore | delivered in priority order | "
      "delivery after restore (s) |")
print("|" + "---|" * 10)
for rc in (50, 100):
    for s in (1, 2, 3):
        d, b = find(PROF, rc, s), find("baseline", rc, s, BASE)
        if d is None or b is None:
            continue
        ev, ju = load(d)
        evb, _ = load(b)
        t0 = next(e["t"] for e in ev if e.get("kind") == "gcs_outage")
        t1 = next(e["t"] for e in ev if e.get("kind") == "gcs_restored")
        L = [(round(e["t"], 1), e["drone"], e["entry"]) for e in ev if e["ev"] == "conveyor_entry"]
        Lb = [(round(e["t"], 1), e["drone"], e["entry"]) for e in evb if e["ev"] == "conveyor_entry"]
        inw = sum(1 for x in L if t0 <= x[0] < t1)
        inwb = sum(1 for x in Lb if t0 <= x[0] < t1)
        missed = sum(1 for e in ev if e["ev"] == "conveyor_turn_missed")
        withheld = sum(1 for e in ev if e["ev"] == "conveyor_turn_withheld")
        sites = {r["marker_id"]: r["type"] for r in ju if r.get("ev") == "site_layout"}
        rep = [e for e in ev if e["ev"] == "gcs_report"]
        during = [e for e in rep if t0 <= e["t_detect"] < t1]
        after = [e for e in during if e["t"] >= t1]
        order = sorted(after, key=lambda e: e["t"])
        pr = [prio.get(sites.get(e.get("marker_id")), 1.0) for e in order]
        in_order = all(pr[i] >= pr[i + 1] for i in range(len(pr) - 1))
        lat = ", ".join(f"{e['t'] - t1:.1f}" for e in order) or "–"
        print(f"| {rc} | {s} | {t0:.1f}–{t1:.1f} | {inw} / {inwb} | {L == Lb} | {missed} / {withheld} | {len(during)} | "
              f"{len(after)} | {in_order if after else '–'} ({', '.join(f'{p:g}' for p in pr)}) | {lat} |")
