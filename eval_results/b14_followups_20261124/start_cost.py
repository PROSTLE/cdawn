"""B14 follow-up F3: what the conveyor start costs in wall time, called as the uavsim runner calls it (the GCS in
`Runner.__init__`, before any drone connects; then `_attach_conveyor` after `t_start` is taken). Analyser; twin-free.

    python start_cost.py <R_COMM> [fleet]
"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy.conveyor import schedule_from_scenario
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

r = float(sys.argv[1]); n = int(sys.argv[2]) if len(sys.argv) > 2 else 24
sc = load_scenario("uavsim_forest_1000"); ep = load_params()
man = parse_manifest(make_manifest(sc, build_world(sc, 1), n), "<f3>")
for call in ("first (the GCS, before connect)", "second (_attach_conveyor, after t_start)"):
    w = time.perf_counter()
    s = schedule_from_scenario(sc, man, r, ep.r_safe_m, ep.t_max_battery_s)
    print(f"R_COMM {r:g} fleet {n}: {call}: {time.perf_counter() - w:.2f} s wall; pivot {s.ch.pivot}, "
          f"{s.ch.n_link}+{s.ch.n_search} slots, cover {s.ch.covered_fraction:.3f}", flush=True)
