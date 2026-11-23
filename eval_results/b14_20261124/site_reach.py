"""Per site of one twin flight: where it is, when it appears, whether the flown pivot line's cameras pass over it
(`pivot.covered_xy`), when it was first reported and by whom. Reads the flight's own logs and record (twin only).

    python eval_results/b14_20261124/site_reach.py <record.json>
"""
import json, sys
from pathlib import Path
import numpy as np
REPO = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(REPO))
from cdawn.autonomy import formation as fm, pivot as pv
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

rec = json.loads(Path(sys.argv[1]).read_text())
run = REPO / rec["run_dir"]
sites = [json.loads(l) for l in (run / "judge.jsonl").open() if '"site_layout"' in l]
ev = [json.loads(l) for l in (run / "events.jsonl").open()]
kinds = {}
for e in ev:
    kinds[e.get("ev")] = kinds.get(e.get("ev"), 0) + 1
sc = load_scenario(rec["scenario"]); ep = load_params()
man = parse_manifest(make_manifest(sc, build_world(sc, 1), rec["fleet"]), "<b14>")
inp = fm.inputs_from_scenario(sc, man, rec["R_COMM"], ep.r_safe_m, ep.t_max_battery_s, rec["fleet"])
got, ch = fm.design_start(inp, sc.num("comms.r_comm_ceiling_m"), sc.opt("policy.start_range_fallback_step_m", None))
cov = (lambda x, y: bool(pv.covered_xy(ch, got, np.array([x]), np.array([y]))[0])) if ch.pivot else (lambda x, y: None)
judged = [json.loads(l) for l in (run / "judge.jsonl").open()]
first = {}
for j in judged:
    if j.get("ev") in ("report_received", "site_reported", "detection") and j.get("index") is not None:
        first.setdefault((j["ev"], j["index"]), j.get("t"))
print("judge kinds:", sorted({j.get('ev') for j in judged}))
print("line:", "pivot" if ch.pivot else "band", f"cover {ch.covered_fraction:.3f}", f"pass {ch.pass_s:.0f} s")
for s in sites:
    x, y = s["xy"]
    print(f"site {s['index']} {s['type']:9s} ({x:7.1f}, {y:7.1f}) appears {s['appear_s']:7.1f} s  under the line: {cov(x, y)}  "
          + " ".join(f"{k[0]}@{v}" for k, v in first.items() if k[1] == s["index"]))
