"""Issue 1 (07 D199 follow-up): one row per flight of `fly_loss.py`, from its result file and its event log (for the
`mission_end` record's home list: every drone not lost is home). Hard-constraint columns as `../rsafe_start_20261121/
start_table.py`; then the bridges (ordered / launched / searches that found none), each loss (drone, slot, kind,
07 D121 recovery: seconds or "never"), route to the mast and sites. Twin only.
    python eval_results/rsafe_loose_20261122/loss_table.py <out dir> [<repo root the run_dir paths are relative to>]"""
import json
import sys
from pathlib import Path

out = Path(sys.argv[1])
root = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parents[2]
print("| profile | R_SAFE | seed | spacing | fleet | sites | route to the mast | in 10 s | closest pair m | sep. viol. | "
      "collisions | fence exits | flat | overtime | not lost, not home | bridges ordered / launched / none found | "
      "losses: drone slot kind, 07 D121 recovery |")
print("|" + "---|" * 17)
hard = 0
rows = []
for f in sorted(out.glob("*.json")):
    r = json.loads(f.read_text())
    rows.append((r["profile"], r["start"]["R_SAFE"], r.get("fleet"), r["seed"], f, r))
for p, rs, fl, s, f, r in sorted(rows, key=lambda x: (x[0], x[1], x[2], x[3])):
    ev = [json.loads(line) for line in (root / r["run_dir"] / "events.jsonl").read_text().splitlines()]
    end = next(e for e in ev if e.get("ev") == "mission_end")
    lost = {e["drone"] for e in ev if e.get("ev") == "disturbance" and e.get("kind") == "uav_failure"}
    home = end.get("home") or {}
    not_home = sorted(k for k, v in home.items() if not v)
    h = [r["separation_violations"], r["collisions"], r["geofence_exits"], r["out_of_charge"], r["sortie_overtime"]]
    hard += sum(int(x or 0) for x in h) + len(not_home)
    b = r["bridges"]
    ls = "; ".join(f'{x["drone"]} {x.get("slot")} {x.get("slot_kind")}, '
                   + ("never" if x.get("never") else "after line end" if x.get("after_line_end")
                      else f'{x.get("recovery_s")} s') for x in (r["losses"] or []))
    print(f'| {p} | {rs:g} | {s} | {r["relay_spacing_fraction"]:g} | {r["fleet"]} | {r["sites_found"]}/{r["sites_spawned"]} | '
          f'{r["connectivity"]:.3f} | {r["in_deadline"]} | {r["min_sep_m"]} | ' + " | ".join(str(x) for x in h)
          + f' | {", ".join(not_home) or "none"} | {b["bridge_ordered"]} / {b["bridge_launch"]} / {b["bridge_none"]} | {ls} |')
print(f"\n{len(rows)} flights; hard-constraint events (incl. a drone not lost and not home): {hard}")
