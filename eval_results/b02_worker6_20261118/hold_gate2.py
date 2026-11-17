"""B02 sixth session: gate item 2's `rotations` case (clock fleet, no loss, seed 1) at chosen (landing budget, R_COMM,
T_MAX_BATTERY min) points, with the analyser's planned hold over the pad. Does a planned hold break R_SAFE on the apron?

    python eval_results/b02_worker6_20261118/hold_gate2.py 45:80:20 45:100:15 ...
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def one(spec: str) -> str:
    from cdawn.config import load_params, load_scenario, parse_manifest
    from cdawn.eval.conveyor_harness import World, clock_fleet, run_case
    from cdawn.twin.sim import make_manifest
    from cdawn.twin.world import build_world
    b, r, tm = (float(x) for x in spec.split(":"))
    ep = load_params()
    sc = load_scenario("uavsim_forest_500").with_overrides({"apron": {"landing_budget_s": b}})
    wd = build_world(sc, 1)
    man = parse_manifest(make_manifest(sc, wd, len(wd.pads)), "<p>")
    w = World.build(sc, man, r, ep.r_safe_m, tm * 60.0)
    ch = w.ch
    if not ch.feasible:
        return f"budget {b:g} R_COMM {r:g} T_MAX {tm:g}: infeasible ({ch.reason})"
    hold = ch.landing_start_s - ch.time_home_s
    res = run_case(w, clock_fleet, "rotations", 0.0, 1, 3.0 * ch.n_slots * ch.period_s)
    return (f"budget {b:g} R_COMM {r:g} T_MAX {tm:g}: slots {ch.n_slots}, period {ch.period_s:.2f}, hold {hold:.1f} s; "
            f"closest {res.min_pair_m:.2f} m, breach ticks {res.breach_ticks}"
            + (f" ({res.breach_kind} at {res.first_breach.t:.1f} s)" if res.breach_ticks else ""))


if __name__ == "__main__":
    with ProcessPoolExecutor(8) as ex:
        for line in ex.map(one, sys.argv[1:]):
            print(line, flush=True)
