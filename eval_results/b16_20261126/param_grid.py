"""B16: does the spine planner give a plan that passes its own check across the evaluators' parameters? Analyser only
(the schedule, no flight). Fleet, R_COMM, R_SAFE, T_MAX_BATTERY varied on the 1 km mirror.

    python param_grid.py
"""
import itertools, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.twin.sim import Simulation
from cdawn.autonomy import spine

print("| fleet | R_COMM | R_SAFE | T_MAX (min) | plan | spine + bar | cover | t_form | closest pair (m) | most energy (hover s) | wall (s) |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for fleet, rc, rs, tm in itertools.chain(
        [(24, rc, 20, 20) for rc in (40, 50, 60, 75, 100)],
        [(24, 50, rs, 20) for rs in (22, 25, 30)], [(24, 100, rs, 20) for rs in (25, 30)],
        [(24, 50, 20, tm) for tm in (10, 15)], [(24, 100, 20, tm) for tm in (10, 15)],
        [(f, rc, 20, 20) for f in (12, 18, 20) for rc in (50, 100)]):
    sim = Simulation("uavsim_forest_1000", seed=1, fleet=fleet, log_dir=False,
                     params_override={"R_COMM": float(rc), "R_SAFE": float(rs), "T_MAX_BATTERY": float(tm)})
    t0 = time.time()
    p, why = spine.plan_from_scenario(sim.sc, sim.manifest, sim.live.r_comm_m, sim.live.r_safe_m,
                                      sim.live.t_max_battery_s, sim.air.fence_box())
    w = round(time.time() - t0, 1)
    if p is None:
        print(f"| {fleet} | {rc} | {rs} | {tm} | **none**: {why[:80]} | | | | | | {w} |", flush=True)
    else:
        m = p.meta
        print(f"| {fleet} | {rc} | {rs} | {tm} | yes | {m['k']} + {m['n']} | {m['cover']:.3f} | {m['t_form']:.0f} | "
              f"{m['min_pair_m']:.2f} | {m['most_energy_hover_s']:.0f} | {w} |", flush=True)
