"""B04 step 2's gate table: one row per flight from its JSON and its logs (judge.jsonl, events.jsonl).

    python eval_results/b04_worker2_20261118/gate_table.py <dir with *.json> [<dir> ...] > gate.md

Each dir is `<worktree>/runs/<name>`; a flight's logs are found from its `run_dir` relative to that worktree.

Hard-constraint counts (collisions / separation violations among drones not switched off / fence exits / flat
batteries / non-tolerated overtime), separation violations with a switched-off drone apart (07 D145 reads the
separation rule as counting a switched-off drone while it is airborne, so they are asserted too), closest pair,
connectivity, finds, reports inside 10 s, 07 D121 recovery per loss, loss alarms, bridges flown, switched-off
drones landed on open ground / at home."""
from __future__ import annotations

import json
import sys
from pathlib import Path


def jl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def main() -> int:
    files = sorted((p for a in sys.argv[1:] for p in Path(a).resolve().glob("*.json")),
                   key=lambda p: (p.name.split("_s")[0], p.name))
    rows, tot = [], {"flights": 0, "hard": 0, "sep_off": 0}
    print("| profile | `R_COMM` | seed | coll / sep (not off) / fence / flat / overtime | sep with a switched-off drone | "
          "closest pair m | connectivity % | found | inside 10 s | D121 recovery per loss | loss alarms | bridges | "
          "switched off: open ground / home |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for p in files:
        r = json.loads(p.read_text(encoding="utf-8"))
        m = r["metrics"]
        run = Path(r["run_dir"])
        if not run.is_absolute():
            run = p.parents[2] / run
        ev, judge = jl(run / "events.jsonl"), jl(run / "judge.jsonl")
        off = {e["drone"] for e in ev if e.get("ev") == "disturbance" and e.get("kind") == "uav_failure"
               and e.get("mode") == "switch_off"}
        seps = [e for e in judge if e.get("ev") == "separation_violation"]
        s_off = sum(1 for e in seps if set(e["pair"]) & off)
        s_on = len(seps) - s_off
        hard = (m["collisions"], s_on, m["geofence_exits"], m["out_of_charge"], m["sortie_overtime"])
        out_land = sum(1 for e in ev if e.get("ev") == "conveyor_landed_out" and e.get("drone") in off)
        home = sum(1 for e in ev if e.get("ev") == "switch_off_home")
        bridges = sum(1 for e in ev if e.get("ev") == "bridge_launch")
        losses = m.get("conveyor_losses") or []
        rec = ", ".join("never" if x.get("never") else ("after end" if x.get("after_line_end") else
                                                         f"{x['recovery_s']:.0f}") for x in losses) or "–"
        tot["flights"] += 1
        tot["hard"] += sum(hard)
        tot["sep_off"] += s_off
        print(f"| `{r['profile']}` | {r['r_comm']:g} | {r['seed']} | {' / '.join(map(str, hard))} | {s_off} | "
              f"{r['min_sep_m']} | {100 * r['connectivity']:.1f} | {r['sites_found']} | {r['in_deadline']} | {rec} | "
              f"{r['drone_lost_alarms']} | {bridges} | {out_land} / {home} |")
    print()
    print(f"{tot['flights']} flights; hard-constraint events among drones not switched off: {tot['hard']}; "
          f"separation violations with a switched-off drone: {tot['sep_off']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
