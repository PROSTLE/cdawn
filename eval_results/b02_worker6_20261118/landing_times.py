"""B02 sixth session, F3: how long a conveyor landing takes in the twin, from the scheduled descent start
(`Schedule.descent_start`) to touchdown (the agent's LANDING -> CHARGING), per flight of a check set; `uavsim`
measured 27.3-28.0 s from the scheduled descent start to disarm (B08, B09; 34 landings).

    python eval_results/b02_worker6_20261118/landing_times.py <check set dir with logs/>
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import conveyor as cv  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

root = Path(sys.argv[1])
ep = load_params()
for ev in sorted(root.glob("logs/*baseline_R_COMM*/events.jsonl")):
    r = float(ev.parent.name.split("R_COMM")[1].split("_")[0])
    fleet = int(ev.parent.name.split("_n")[1].split("_")[0])
    sc = load_scenario("uavsim_forest_500").with_overrides({"policy": {"mode": "conveyor"}})
    w = build_world(sc, 1)
    man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<l>")
    s = cv.schedule_from_scenario(sc, man, r, ep.r_safe_m, ep.t_max_battery_s, fleet)
    entries, downs = {}, {}
    for line in ev.open(encoding="utf-8"):
        d = json.loads(line)
        if d.get("ev") == "conveyor_entry":
            entries.setdefault(d["drone"], []).append(d["entry"])
        elif d.get("ev") == "state" and d.get("why") == "touchdown":
            downs.setdefault(d["drone"], []).append(d["t"])
    dts = []
    for n, es in entries.items():
        for e, td in zip(es, downs.get(n, [])):
            dts.append(td - s.descent_start(e))
    dts.sort()
    print(f"R_COMM {r:g}: budget {s.landing_budget:g} s, {len(dts)} landings, descent start -> touchdown "
          f"{dts[0]:.1f}-{dts[-1]:.1f} s (median {dts[len(dts) // 2]:.1f})")
