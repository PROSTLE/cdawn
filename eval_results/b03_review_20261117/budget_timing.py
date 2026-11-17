"""Reviewer (B03): the analyser's line AND its own timing check for apron budgets, changing only
`landing_budget_s` and `takeoff_cycle_s` (`landing_reserve_s` stays the scenario's).

    python eval_results/b03_review_20261117/budget_timing.py
"""
import dataclasses
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

sc = load_scenario("uavsim_forest_500")
ep = load_params()
w = build_world(sc, 1)
man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<review>")
base = fm.inputs_from_scenario(sc, man, 100, ep.r_safe_m, ep.t_max_battery_s)
print(f"pads {len(base.pads_xy)}, R_SAFE {ep.r_safe_m}, T_MAX {ep.t_max_battery_s}, scenario: landing {base.landing_budget_s}, "
      f"take-off {base.takeoff_cycle_s}, landing reserve {base.landing_reserve_s} (unchanged below)")
for r in (50, 75, 100):
    print("R_COMM", r)
    for lnd, tko in ((45, 19), (40, 19), (38, 19), (36, 19), (34, 19), (45, 27), (36, 27), (34, 27)):
        inp = dataclasses.replace(fm.inputs_from_scenario(sc, man, r, ep.r_safe_m, ep.t_max_battery_s),
                                  landing_budget_s=float(lnd), takeoff_cycle_s=float(tko))
        ch = fm.design(inp)
        tm = fm.step_timing(ch, inp)
        print(f"   landing {lnd} s, take-off {tko} s: slots {ch.n_slots} (link {ch.n_link}), covered {100 * ch.covered_fraction:.1f} %, "
              f"fleet {ch.fleet_needed}, period {ch.period_s:.1f} s, fill {tm.fill_period_s:.1f} s, timing ok {tm.ok}"
              + ("" if tm.ok else f" ({tm.reason})"))

print("where a step's time goes (scenario values): fill = climb + slide + enter + take-off - the entrant's own climb")
for r in (50, 75, 100):
    inp = fm.inputs_from_scenario(sc, man, r, ep.r_safe_m, ep.t_max_battery_s)
    ch = fm.design(inp)
    tm = fm.step_timing(ch, inp)
    own = fm.leg_time(inp.search_agl_m, inp.climb_max_mps, inp.a_max_mps2)
    print(f"   R_COMM {r}: climb {tm.climb_s:.1f} s, slide {tm.slide_s:.1f} s, enter {tm.enter_s:.1f} s, take-off {tm.takeoff_s:.1f} s "
          f"(floor apron.takeoff_cycle_s {inp.takeoff_cycle_s:.0f}), own climb {own:.1f} s -> fill {tm.fill_period_s:.1f} s; "
          f"period {ch.period_s:.1f} s; slots {ch.n_slots}")
