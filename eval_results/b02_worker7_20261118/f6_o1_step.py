"""B02 seventh session, F6 option O1 (a shorter step): the analyser at R_COMM 50 with a slower sweep (more speed
left for the slide) and, for comparison, shorter apron figures. Estimate, not flown."""
import sys
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world
ep = load_params(); sc = load_scenario("uavsim_forest_500"); w = build_world(sc, 1)
man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<p>")
base = fm.inputs_from_scenario(sc, man, 50.0, ep.r_safe_m, ep.t_max_battery_s)
for name, kw in [("today", {}), ("sweep 4.5", dict(search_speed_mps=4.5)), ("sweep 3.5", dict(search_speed_mps=3.5)),
                 ("sweep 3.5, take-off cycle 10", dict(search_speed_mps=3.5, takeoff_cycle_s=10.0)),
                 ("sweep 3.5, landing 15", dict(search_speed_mps=3.5, landing_budget_s=15.0))]:
    inp = replace(base, **kw); g = fm.design(inp); tm = fm.step_timing(g, inp)
    print(f"{name}: slots {g.n_slots} search {g.n_search} cov {g.covered_fraction:.3f} period {g.period_s:.1f} step {tm.step_s:.1f} slide {tm.slide_s:.1f} hold {g.apron_hold_s:.1f} reason {g.reason!r}")
