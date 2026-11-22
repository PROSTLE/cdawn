import sys; sys.path.insert(0, sys.argv[1])
from cdawn.autonomy import formation as fm
from cdawn.autonomy.conveyor import schedule_from_scenario
from cdawn.config import load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world
sc = load_scenario("uavsim_forest_500"); w = build_world(sc, 1)
man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<t>")
cases = [(50,20,20),(50,25,20),(50,21,20),(50,26,20),(50,27,20),(50,30,20),(50,35,20),(50,40,20),(50,20,10),(50,20,8),(40,20,20),(30,20,20),(30,15,20),(40,20,10),(45,20,20),(100,20,20),(100,25,20),(75,30,20)]
for rc, rs, tm in cases:
    try:
        s = schedule_from_scenario(sc, man, float(rc), float(rs), tm*60.0)
        print(f"R_COMM {rc} R_SAFE {rs} T_MAX {tm}: built for {s.inp.r_comm_m:g} at {s.inp.spacing_fraction:g}, max hop {s.ch.max_hop_m:.2f}, fleet {s.ch.fleet_needed}, covered {s.ch.covered_fraction:.3f}")
    except Exception as e:
        print(f"R_COMM {rc} R_SAFE {rs} T_MAX {tm}: REFUSED {str(e)[:110]}")
