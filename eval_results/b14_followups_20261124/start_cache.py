"""F3: the start schedule from a cold process (searches, writes the cache) and from a warm one (reads it), on the 1 km
mirror; prints wall time and the line, which must be the same. Analyser; twin-free.

    CDAWN_DESIGN_CACHE=<empty dir> python start_cache.py <R_COMM>     # run twice
"""
import sys, time, hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy.conveyor import schedule_from_scenario
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world
r = float(sys.argv[1])
sc = load_scenario("uavsim_forest_1000"); ep = load_params()
man = parse_manifest(make_manifest(sc, build_world(sc, 1), 24), "<f3>")
w = time.perf_counter()
s = schedule_from_scenario(sc, man, r, ep.r_safe_m, ep.t_max_battery_s)
ch = s.ch
fp = hashlib.sha256(repr((ch, s.tm, s.inp)).encode()).hexdigest()[:16]
print(f"R_COMM {r:g}: {time.perf_counter() - w:.2f} s wall; pivot {ch.pivot} {s.inp.pivot} spacing {s.inp.spacing_fraction}, "
      f"{ch.n_link}+{ch.n_search} slots, cover {ch.covered_fraction:.4f}, period {ch.period_s:.2f}; chain+timing+inputs sha {fp}",
      flush=True)
