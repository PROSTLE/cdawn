"""B02 fifth review: does `Schedule.shifted(dt)` (what the uavsim runner flies, 9451622/ec6cdba) give exactly the
twin's schedule moved by dt, on HEAD (fill of step 4, entry lead of step 3, sweep ramp of step 6, end rule)?
Also the planned sortie of every entry against T_MAX_BATTERY at the three ranges and B09's fleets.

    python eval_results/b02_review5_20261118/shifted_check.py
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import conveyor as cv  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

sc = load_scenario("uavsim_forest_500")
ep = load_params()
w = build_world(sc, 1)
man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<chk>")
rng = random.Random(7)
for r_comm, tmax_min, fleet in ((50, 20, None), (75, 20, None), (100, 20, None), (100, 10, 8), (100, 20, 16)):
    s = cv.schedule_from_scenario(sc, man, r_comm, ep.r_safe_m, tmax_min * 60.0, fleet)
    dt = 137.25
    z = s.shifted(dt)
    worst = 0.0
    last = s.last_landing_s()
    n_e = s.last_entry if s.last_entry is not None else 40
    for _ in range(4000):
        e = rng.randint(1, n_e)
        t = rng.uniform(0, last or 3000)
        pad = s.pads[man.vehicles[e % len(man.vehicles)].sysid]
        a = s.where(t, e, pad)
        b = z.where(t + dt, e, pad)
        worst = max(worst, math.dist(a.pos, b.pos))
    ent = abs(z.enter_start(5) - s.enter_start(5) - dt)
    sort = max(s.sortie_s(e) for e in range(1, n_e + 1))
    print(f"R_COMM {r_comm} T_MAX {tmax_min} min fleet {fleet}: slots {s.ch.n_slots}, period {s.ch.period_s:.1f} s, "
          f"fill {s.tm.fill_period_s:.1f} s, last entry {s.last_entry}, last down {last:.1f} s; "
          f"shifted vs base: worst {worst:.6f} m, enter_start off {ent:.6f} s, last_landing off "
          f"{abs(z.last_landing_s() - last - dt):.6f} s; longest planned sortie {sort:.1f} s of {tmax_min*60} s")
