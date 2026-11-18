"""B02 sixth review, for the seventh session's F6: what limits the line at R_COMM 50 (analyser estimate, not flown).
For each case: slots, covered share, period, the step time (`step_timing`: a period is never shorter), the fleet,
and the analyser's reason."""
import sys
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402
ep = load_params()
sc = load_scenario("uavsim_forest_500")
w = build_world(sc, 1)
man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<f6>")
base = fm.inputs_from_scenario(sc, man, 50.0, ep.r_safe_m, ep.t_max_battery_s)
cases = [("scenario (36.5 s landing, 19 s take-off cycle, 20 min)", {}),
         ("landing 15 s", dict(landing_budget_s=15.0)),
         ("landing 15 s, take-off cycle 10 s", dict(landing_budget_s=15.0, takeoff_cycle_s=10.0)),
         ("battery 25 min", dict(t_max_s=1500.0)), ("battery 30 min", dict(t_max_s=1800.0)),
         ("battery 40 min", dict(t_max_s=2400.0)), ("battery 60 min", dict(t_max_s=3600.0))]
print("| R_COMM 50 | slots | covered | period s | step s | fleet | reason |")
print("|---|---|---|---|---|---|---|")
for name, kw in cases:
    inp = replace(base, **kw)
    g = fm.design(inp)
    step = fm.step_timing(g, inp).step_s if g.feasible else None
    print(f"| {name} | {g.n_slots if g.feasible else '-'} | {g.covered_fraction if g.feasible else '-'} | "
          f"{round(g.period_s, 2) if g.feasible else '-'} | {round(step, 2) if step else '-'} | "
          f"{g.fleet_needed if g.feasible else '-'} | {g.reason} |")
