"""Issue 3 (07 D199 follow-up): the route to the mast the schedule itself gives, with every drone exactly on its
setpoint (`Schedule.where`): no tracking error, no radio loss. A link is any pair within R_COMM (and the mast, at
`comms.gcs_antenna_m`, within R_COMM of a drone); airborne = setpoint above 1 m. Sampled every DT_S from the first
take-off to the last landing; airborne drone-seconds without a route are split by schedule phase. If this falls with
R_SAFE as the flights do, the cause is the plan's geometry, not tracking slack. `uavsim_forest_500`, seed 1's manifest,
fleet = fleet_needed + 1, T_MAX_BATTERY from params.yaml. Twin code, not a flight.
    python eval_results/rsafe_loose_20261122/schedule_route.py [--fallback 0.81,0.82,...] [R_COMM] [R_SAFE ...]
With --fallback the scenario's `policy.relay_spacing_fallback` is replaced by that list (to price a finer grid)."""
import math
import sys
from collections import defaultdict
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
from cdawn.autonomy import conveyor as cv  # noqa: E402
from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

DT_S = 1.0
args = sys.argv[1:]
if args[:1] == ["--fallback"]:
    _grid = tuple(float(x) for x in args[1].split(","))
    fm.spacing_fallback = lambda sc_: _grid
    args = args[2:]
sc = load_scenario("uavsim_forest_500")
ep = load_params()
w = build_world(sc, 1)
rc = float(args[0]) if args else 50.0
rss = [float(x) for x in args[1:]] or [20.0, 21.0, 22.0, 23.0, 24.0, 25.0, 26.0]
man0 = parse_manifest(make_manifest(sc, w, len(w.pads)), "<route>")
ant = sc.num("comms.gcs_antenna_m")
for rs in rss:
    ch0 = fm.design(fm.inputs_from_scenario(sc, man0, rc, rs, ep.t_max_battery_s))
    man = parse_manifest(make_manifest(sc, w, min(ch0.fleet_needed + 1, len(w.pads))), "<route>")
    s = cv.schedule_from_scenario(sc, man, rc, rs, ep.t_max_battery_s)
    mast = (*s.inp.gcs_xy, ant)
    end = s.last_landing_s()
    ents = []
    j = 1
    while s.clock.step_time(j) < end:
        if s.launches_on(j):
            ents.append((j, s.pads[s.roster.owner(j)]))
        j += 1
    air = 0.0
    off = defaultdict(float)
    by_ph = defaultdict(float)
    t = 0.0
    while t <= end:
        pts = []
        for e, pad in ents:
            sp = s.where(t, e, pad)
            if sp.phase != cv.PAD and sp.pos[2] > 1.0:
                pts.append((sp.pos, cv.PHASE_NAME[sp.phase]))
        reach = {i for i, (p, _) in enumerate(pts) if math.dist(p, mast) <= rc}
        frontier = list(reach)
        while frontier:
            i = frontier.pop()
            for k, (q, _) in enumerate(pts):
                if k not in reach and math.dist(pts[i][0], q) <= rc:
                    reach.add(k)
                    frontier.append(k)
        for i, (p, ph) in enumerate(pts):
            air += DT_S
            by_ph[ph] += DT_S
            if i not in reach:
                off[ph] += DT_S
        t += DT_S
    tot = sum(off.values())
    print(f"## R_SAFE {rs:g} m, spacing {s.inp.spacing_fraction:g} (hop {s.inp.hop_m:g} m), separation "
          f"{s.inp.min_sep_m:g} m, {s.ch.n_slots} slots: route to the mast on the schedule {1 - tot / air:.3f} "
          f"({tot:.0f} of {air:.0f} airborne drone-s without)")
    for ph in cv.PHASE_NAME:
        if by_ph.get(ph):
            print(f"  {ph:8s} airborne {by_ph[ph]:7.0f} s, without a route {off.get(ph, 0.0):6.0f} s "
                  f"({off.get(ph, 0.0) / air:.3f} of all airborne)")
    print(flush=True)
