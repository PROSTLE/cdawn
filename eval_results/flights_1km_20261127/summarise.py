"""Table of the twin dry runs in twin/ (twin only), and per combined flight whether each behaviour's reactions in the
combined run match its solo run (same event kinds at the same times, to 0.5 s) inside its own window.
    python summarise.py > twin_table.md"""
import json, sys
from pathlib import Path
T = Path(__file__).resolve().parent / "twin"
COLS = ("sites_found", "in_deadline", "inside_10s_by_2400", "connectivity", "min_sep_m", "longest_sortie_s",
        "hard_constraint_events", "line_takeoffs", "outer_launches", "conveyor_recovery_s")
runs = {p.stem[5:]: json.loads(p.read_text()) for p in sorted(T.glob("twin_*.json"))}
print("| run | R_COMM | inject | " + " | ".join(COLS) + " |")
print("|---|---|---|" + "---|" * len(COLS))
for k, r in runs.items():
    inj = "; ".join(f"{c['t']:g} {c['cmd']}" + (f" {c.get('name', '')}={c.get('value', '')}" if c['cmd'] == 'set_param' else
                    f" e{c['entry']}" if 'entry' in c else f" {c.get('on', '')}" if c['cmd'] == 'gcs_outage' else
                    f" ({c.get('x')}, {c.get('y')})" if c['cmd'] == 'emergency' else "") for c in r["inject"]) or "none"
    print(f"| {k} | {r['params']['R_COMM']:g} | {inj} | " + " | ".join(str(r.get(c)) for c in COLS) + " |")
WIN = {"q1_all": {"q1_outage": (600, 900), "q1_ber": (900, 1300), "q1_emerg": (1300, 2400)},
       "q3_ab": {"q3_a": (900, 1500), "q3_b": (1500, 2400)}}
def key(e):
    return (e["ev"], e.get("drone"), e.get("kind"), e.get("turn"), e.get("name"))
for comb, solos in WIN.items():
    if comb not in runs:
        continue
    print(f"\n**{comb}**: reactions inside each solo's window, combined against solo (twin)\n")
    for solo, (a, b) in solos.items():
        if solo not in runs:
            continue
        pick = lambda r: [(round(e["t"], 1), key(e)) for e in r["reactions"] if a <= e["t"] < b and e["ev"] != "residual_resized"]
        c, s = pick(runs[comb]), pick(runs[solo])
        same = len(c) == len(s) and all(abs(x[0] - y[0]) <= 0.5 and x[1] == y[1] for x, y in zip(c, s))
        print(f"- {solo} window {a}-{b} s: solo {len(s)} reactions, combined {len(c)}, **{'same' if same else 'DIFFERENT'}**")
        if not same:
            print(f"  - solo: {s[:12]}\n  - combined: {c[:12]}")
