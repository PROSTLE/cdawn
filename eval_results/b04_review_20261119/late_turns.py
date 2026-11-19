"""B04 review finding 1: when each drone applied the sweep turn (D154), from the raw final-batch logs.

    python eval_results/b04_review_20261119/late_turns.py <runs/w4_final/logs>
"""
import json, sys
from pathlib import Path
for d in sorted(Path(sys.argv[1]).iterdir()):
    if "emergency" not in d.name and "combined" not in d.name:
        continue
    turn, heard, st, late = None, 0, {}, []
    topo = {}
    for l in open(d / "events.jsonl"):
        e = json.loads(l)
        ev = e.get("ev")
        if ev == "state" and "drone" in e:
            st[e["drone"]] = e["to"]
        elif ev == "sweep_turn":
            turn = e
        elif ev == "conveyor_turn_heard":
            heard += 1
            if e["late_s"] > 0:
                late.append((e["drone"], e["late_s"], st.get(e["drone"])))
        elif ev == "topology" and turn and turn.get("turn") and abs(e["t"] - turn["t_c"]) < 0.11:
            topo = {"airborne": len(e["airborne"]), "connected": len(e["connected"])}
    name = d.name.replace("uavsim_forest_500_", "").split("_2026")[0]
    if not turn or not turn.get("turn"):
        print(f"{name}: no turn ({'no sweep_turn event' if not turn else 'turn not sooner'})")
        continue
    print(f"{name}: turn at {turn['t_c']} s; at the turn {topo}; heard by {heard}; late {len(late)}"
          + (f", max {max(x[1] for x in late):.3f} s; states {sorted(set(x[2] for x in late))}" if late else ""))
