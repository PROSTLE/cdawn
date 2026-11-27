import json, sys, glob, os
for w in sys.argv[1:]:
    for d in sorted(glob.glob(w + "/runs/km1000/conveyor_*_r50_*/*/")) + sorted(glob.glob(w + "/runs/km1000/conveyor_*_r100_*/*/")):
        ev = os.path.join(d, "events.jsonl")
        if not os.path.exists(ev): continue
        eff = ordered = none = 0; left = None; early = 0
        for l in open(ev, encoding="utf-8"):
            if "excursion" not in l and "residual_early" not in l: continue
            try: e = json.loads(l)
            except ValueError: continue
            k = e.get("ev")
            if k == "excursion_effort": eff += 1
            elif k == "excursion_ordered":
                ordered += 1; early += e.get("part", 0) >= 10000
            elif k == "excursion_none": none += 1
            elif k == "residual_early": left = e.get("late_lanes_left")
        tag = os.path.basename(os.path.dirname(os.path.dirname(d)))
        print(f"{os.path.basename(w):14s} {tag:28s} effort_hits {eff:4d} ordered {ordered:2d} (early {early}) none {none:4d} late_lanes_left {left}")
