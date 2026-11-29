"""Paired table of the long twin set (to 3500 s): `main` (baseL_*) against D262 (fixD_*), from each run's own
events.jsonl. python summarise.py <main flights dir> <fix flights dir> [fix prefix, default fixD] > table.md

Route to the mast is computed as `metrics.py` does over the whole run and again over 0-2400 s only (the share of
airborne drone-samples in the `topology` events that are `connected`); identical = every event but `provenance`
equal."""
import json, sys
from pathlib import Path

TAGS = [("q4", "Q4: R_COMM 100, R_SAFE 15 (overlap apron)"), ("r100", "R_COMM 100, R_SAFE 20 (undisturbed)"),
        ("q3", "Q3: R_COMM 100, two switch-offs"), ("r50", "R_COMM 50, R_SAFE 20 (Q7's settings)"),
        ("q1", "Q1: R_COMM 50, outage + BER + region"), ("q5", "Q5: R_COMM 50, T_MAX 10 -> 20 at 300 s"),
        ("q6", "Q6: R_COMM 50, R_SAFE 25"), ("r75", "R_COMM 75, R_SAFE 20")]


def load(d: Path, pre: str, tag: str):
    t = (d / f"{pre}_{tag}.out").read_text()
    r = json.loads(t[t.index("{"):])
    ev = [json.loads(l) for l in (d / r["run_dir"] / "events.jsonl").open()]
    air = con = air24 = con24 = 0
    for e in ev:
        if e.get("ev") == "topology":
            a, c = len(e["airborne"]), len(e.get("connected", []))
            air += a; con += c
            if e["t"] <= 2400.0:
                air24 += a; con24 += c
    end = next(e for e in ev if e.get("ev") == "mission_end")
    return r, [e for e in ev if e.get("ev") != "provenance"], con / max(air, 1), con24 / max(air24, 1), end


md, fx = Path(sys.argv[1]), Path(sys.argv[2])
FIX = sys.argv[3] if len(sys.argv) > 3 else "fixD"
print("| run | code | sites | inside 10 s | route to the mast (all / to 2400 s) | closest pair (m), pair, t | longest sortie (s) | hard-constraint events | identical to `main` |")
print("|---|---|---|---|---|---|---|---|---|")
for tag, name in TAGS:
    rm, em, cm, cm24, endm = load(md, "baseL", tag)
    rf, ef, cf, cf24, endf = load(fx, FIX, tag)
    same = "yes" if em == ef else "no"
    for code, r, c, c24, end in (("`main`", rm, cm, cm24, endm), ("D262", rf, cf, cf24, endf)):
        p = end.get("min_sep_pair")
        print(f"| {name if code == '`main`' else ''} | {code} | {r['sites_found']} | {r['in_deadline']} | {c:.4f} / {c24:.4f} | "
              f"{r['min_sep_m']}, {p[0]}/{p[1]}, {p[2]} | {r['longest_sortie_s']} | {r['hard_constraint_events']} | "
              f"{same if code == 'D262' else ''} |")
