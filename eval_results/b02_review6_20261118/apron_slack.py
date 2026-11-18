"""B02 sixth review: for the analyser's line at each R_COMM and landing budget (fleet from the analyser, T_MAX 20 min,
R_SAFE 20), (1) how long the drone with the farthest trip home holds over its pad before its scheduled descent
(0 = it descends on arrival, B03's "first drone home" case), and (2) the slack in D128's apron condition: the next
leaver's earliest reach of the apron minus the moment this lander is R_SAFE + buffer below the return layer.
Estimate from the analyser's own functions, not a flight.   python eval_results/b02_review6_20261118/apron_slack.py"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

ep = load_params()
print("| budget | R_COMM | slots | covered | fleet | period s | descent start after leaving s | worst trip home s | "
      "hold over pad, worst pad s | D128 slack s | landing+take-off per period s |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for budget in (45.0, 36.5):
    sc = load_scenario("uavsim_forest_500").with_overrides({"apron": {"landing_budget_s": budget}})
    w = build_world(sc, 1)
    man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<s>")
    for r in (50, 60, 70, 75, 80, 90, 100):
        inp = fm.inputs_from_scenario(sc, man, float(r), ep.r_safe_m, ep.t_max_battery_s)
        g = fm.design(inp)
        if not g.feasible:
            print(f"| {budget} | {r} | infeasible: {g.reason} |"); continue
        inp = fm.replace(inp, fleet=g.fleet_needed)
        sep = inp.min_sep_m
        pads = inp.pads_xy or (inp.gcs_xy,)
        far = max(math.dist(p, fm._xy(g, g.search_u[-1], ww)) for p in pads for ww in (g.w_lo, g.w_hi))
        t_home = fm.leg_time(far, inp.v_max_mps, inp.a_max_mps2) + fm.leg_time(sep, inp.climb_max_mps, inp.a_max_mps2)
        tm = fm.step_timing(g, inp)
        lead = tm.takeoff_s - fm.takeoff_apron_s(inp, tm.entry_xy)
        reach, clear = fm._apron_reach(inp, g)
        start = g.landing_start_s + lead              # from the shifted step, as _period sees it
        slack = g.period_s + reach + lead - start - clear
        print(f"| {budget} | {r} | {g.n_slots} | {g.covered_fraction:.3f} | {g.fleet_needed} | {g.period_s:.2f} | "
              f"{g.landing_start_s:.2f} | {t_home:.2f} | {g.landing_start_s - t_home:.2f} | {slack:.2f} | "
              f"{budget + fm.takeoff_apron_s(inp, tm.entry_xy):.1f} |")

# (3) Sequential apron: how much longer than the budget a landing may take before the next take-off from the apron
# begins (both on the step clock shifted by `lead`, as `_period` sees them: take-offs hold the apron for
# `takeoff_apron_s` before each step). Estimate from the analyser's numbers, not a flight.
print()
print("| budget | R_COMM | apron mode | landing starts (mod period) s | landing ends s | next take-off starts s | "
      "a landing may overrun the budget by s |")
print("|---|---|---|---|---|---|---|")
for budget in (45.0, 36.5):
    sc = load_scenario("uavsim_forest_500").with_overrides({"apron": {"landing_budget_s": budget}})
    w = build_world(sc, 1)
    man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<s>")
    for r in (50, 75, 100):
        inp = fm.inputs_from_scenario(sc, man, float(r), ep.r_safe_m, ep.t_max_battery_s)
        g = fm.design(inp)
        tm = fm.step_timing(g, inp)
        hold = fm.takeoff_apron_s(inp, tm.entry_xy)
        lead = tm.takeoff_s - hold
        p = g.period_s
        x = (g.landing_start_s + lead) % p
        end = x + budget
        nxt = min(k * p - hold for k in range(1, 6) if k * p - hold >= x - 1e-9)
        print(f"| {budget} | {r} | {g.apron_mode} | {x:.2f} | {end:.2f} | {nxt:.2f} | {nxt - end:.2f} |")
