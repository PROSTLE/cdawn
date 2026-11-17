"""B02 fifth review: what the analyser returns (07 D110, D121) at each range for every fleet from 8 to all pads,
and what it says limits the line. `relay.conveyor_feasibility`, uavsim_forest_500, T_MAX_BATTERY 20 min.

    python eval_results/b02_review5_20261118/analyser_fleets.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import relay  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

sc = load_scenario("uavsim_forest_500")
ep = load_params()
w = build_world(sc, 1)
man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<a>")
print(f"pads {len(w.pads)}")
for r in (50, 75, 100):
    for fleet in (None, 8, 12, 16, 17, 18, 19, 20, 22, 24):
        f = relay.conveyor_feasibility(sc, man, r, ep.r_safe_m, ep.t_max_battery_s, fleet)
        print(f"R_COMM {r:3d} fleet {str(fleet):>4}: feasible {f['feasible']}, airborne {f.get('airborne')}, "
              f"link {f.get('link_slots')} search {f.get('search_slots')}/{f.get('search_slots_full')}, covered "
              f"{f.get('covered_fraction')}, period {f.get('period_s')}, fill {f.get('fill_period_s')}, fleet needed "
              f"{f.get('fleet_needed')}, reason '{f.get('reason')}'")
