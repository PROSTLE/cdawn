"""F3: where `design_start` spends its time on the 1 km mirror (cProfile, top functions by cumulative time)."""
import cProfile, pstats, sys, io
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world
r = float(sys.argv[1])
sc = load_scenario("uavsim_forest_1000"); ep = load_params()
man = parse_manifest(make_manifest(sc, build_world(sc, 1), 24), "<f3>")
inp = fm.inputs_from_scenario(sc, man, r, ep.r_safe_m, ep.t_max_battery_s, 24)
pr = cProfile.Profile(); pr.enable()
fm.design_start(inp, sc.num("comms.r_comm_ceiling_m"), sc.opt("policy.start_range_fallback_step_m", None))
pr.disable()
s = io.StringIO(); pstats.Stats(pr, stream=s).sort_stats("cumulative").print_stats(35); print(s.getvalue())
