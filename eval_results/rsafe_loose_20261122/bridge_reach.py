"""Issue 1 (07 D199 follow-up): can a bridge reach both chain neighbours of a hole on the line a start-of-run R_SAFE flies?
From the schedule alone (no flight): for every entry that is ever on station, the layers `bridge.layers` offers (two and
one separation above the search layer) and, for a hole opened at each step the entry is on station, whether
`bridge._reach_ok` holds from then to the entry's last step (what `bridge.plan` asks of a bridge) at
`policy.bridge_reach_fraction` x R_COMM (and at 1.0 x R_COMM for comparison). Also the shortest distance from a layer
point over the hole to its farther on-station neighbour (what the reach must cover). `uavsim_forest_500`, seed 1's
manifest, fleet = fleet_needed + 1, T_MAX_BATTERY from params.yaml. Twin code, not a flight.
    python eval_results/rsafe_loose_20261122/bridge_reach.py [R_COMM] [R_SAFE ...]"""
import math
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
from cdawn.autonomy import bridge as br  # noqa: E402
from cdawn.autonomy import conveyor as cv  # noqa: E402
from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

sc = load_scenario("uavsim_forest_500")
ep = load_params()
w = build_world(sc, 1)
man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<reach>")
rc = float(sys.argv[1]) if len(sys.argv) > 1 else 50.0
rss = [float(x) for x in sys.argv[2:]] or [20.0, 21.0, 22.0, 23.0, 24.0, 25.0, 26.0]
frac = sc.num("policy.bridge_reach_fraction")
print(f"R_COMM {rc:g} m, bridge_reach_fraction {frac:g} ({frac * rc:g} m)\n")
print("| R_SAFE | spacing | hop m | separation m | (entry, loss step) pairs | bridge reaches to the end at 0.95 (any layer) | at 1.0 | "
      "worst farther neighbour from the lower layer, m (median over entries) |")
print("|---|---|---|---|---|---|---|---|")
for rs in rss:
    inp0 = fm.inputs_from_scenario(sc, man, rc, rs, ep.t_max_battery_s)
    ch0 = fm.design(inp0)
    fleet = min(ch0.fleet_needed + 1, len(w.pads))
    man_f = parse_manifest(make_manifest(sc, w, fleet), "<reach>")
    s = cv.schedule_from_scenario(sc, man_f, rc, rs, ep.t_max_battery_s)
    inp = s.inp
    end = s.last_landing_s()
    own = {}
    j = 1
    while s.clock.step_time(j) < end:
        if s.launches_on(j):
            own[j] = s.pads[s.roster.owner(j)]
        j += 1
    m = inp.min_sep_m
    ok95 = ok100 = n = 0
    worst = []
    for e in own:
        t1 = s.clock.step_time(e)
        t2 = s.clock.step_time(s.exit_step(e) - 1)
        if t2 <= t1:
            continue
        for k in range(e, s.exit_step(e)):            # a hole opened at step k: the bridge must reach to the end
            tk = s.clock.step_time(k)
            n += 1
            ok95 += any(br._reach_ok(s, e, z, tk, t2, own, frac * rc) for z in br.layers(s))
            ok100 += any(br._reach_ok(s, e, z, tk, t2, own, rc) for z in br.layers(s))
        z = br.layers(s)[-1]
        far = 0.0
        t = t1
        while t <= t2:
            if s.slot_q(t, e) is not None:
                x, y, _ = s.where(t, e, own[e]).pos
                for nb in (e - 1, e + 1):
                    if nb in own:
                        sp = s.where(t, nb, own[nb])
                        if sp.phase == cv.STATION:
                            far = max(far, math.dist((x, y, z), sp.pos))
            t += br.REACH_DT_S
        worst.append(far)
    worst.sort()
    med = worst[len(worst) // 2] if worst else float("nan")
    print(f"| {rs:g} | {inp.spacing_fraction:g} | {inp.spacing_fraction * rc:g} | {m:g} | {n} | {ok95} | {ok100} | "
          f"{med:.1f} |", flush=True)
