"""B05 (Flight 1's twin dry run): the apron at the switch-off with Flight 1's blackout before it. As `apron_gaps.py`
(08 I35), with the bit-error windows of `inject_flight1.jsonl` flown first, and each column listed twice: against the
scheduled drones only, and also against the routes already ordered (the rejoins, 07 D195). Original docstring:
08 I35: why the spare does not bridge B05's switch-off case (twin; the job of
`../uavsim_b05_20261119/switchoff/bridge_probe.py`: seed 1, fleet 20, R_COMM 50, T_MAX_BATTERY 20 min, conveyor;
entry 17 switched off at 700 s). Flies to 712 s, then lists, by `bridge._Check` (the planner's own separation check),
when the spare's take-off column and its descent column over its pad are clear of every scheduled drone.
    python eval_results/i35_20261121/apron_gaps.py > eval_results/i35_20261121/apron_gaps.txt"""
import itertools
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from cdawn.autonomy import bridge as br, formation as fm  # noqa: E402
from cdawn.eval import batch  # noqa: E402

job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "baseline", "schedule": [], "fleet": 20,
       "params": {"R_COMM": 50.0, "T_MAX_BATTERY": 20.0},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": 3600.0}}, "log_dir": None,
       "use_tuned": False}
sim = batch.make_sim(job)
done = False
BER = [(86.2, 1e-5), (127.6, 1.0), (256.6, 1e-2), (298.8, 0.0)]
while sim.t < 712.0:
    while BER and sim.t >= BER[0][0]:
        sim.set_param("ber", BER.pop(0)[1])
    if not done and sim.t >= 700.0:
        sid = sim.conveyor.roster.owner(17)
        sim.fail_uav(next(n for n, a in sim.agents.items() if a.sysid == sid))
        done = True
    sim.step()
g = sim.gcs; s = g.turns.s; view = g.turns.view(s); t = sim.t
spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]; x = spares[0]; e = 17
t_order = t + g.bridge_lead
chk = br._Check(s, e, x, t_order, view.owner, (), spares, g.bridge_slack)       # scheduled drones only
chk2 = br._Check(s, e, x, t_order, view.owner, tuple(g.bridges.values()), spares, g.bridge_slack)   # + ordered routes
print("routes ordered:", [(k, r.sysid, round(r.t0), round(r.t_desc), round(r.t_land), r.rejoin) for k, r in g.bridges.items()])
inp = s.inp; m = inp.min_sep_m; a = inp.a_max_mps2; pad = s.pads[x]
z_hi = s.zs + 2 * m
climb_s = inp.arm_to_air_s + g.bridge_slack + fm.leg_time(z_hi - inp.takeoff_handoff_m, inp.climb_max_mps, a)
descent_s = fm.leg_time(z_hi, s.descent, a)
land_hold_s = s.landing_budget + (z_hi - s.zr) / max(s.descent, 1e-6)
t_end = s.clock.step_time(s.exit_step(e) - 1)
nxt = [(j, round(s.takeoff_at(j), 1)) for j in itertools.islice(
    (j for j in view.turns(x, 0) if s.launches_on(j)), 3)]
print(f"t {t:.1f} s, spare sysid {x} on pad {pad}, order lead to {t_order:.1f} s; climb {climb_s:.1f} s, "
      f"descent column {land_hold_s:.1f} s; hole reaches the last slot at {t_end:.1f} s; "
      f"battery limit {inp.t_max_s - inp.landing_reserve_s:.0f} s; landing budget {s.landing_budget} s, "
      f"swap {s.swap} s; the spare's next turns (step, take-off s): {nxt}")


def route(t0, td):
    return br.Route(e, x, pad, t0, t0 + climb_s, z_hi, t0 + climb_s, t0 + climb_s, t0 + climb_s, pad, pad, 0.0, td,
                    descent_s, land_hold_s, 0.0, (), 0.0)


def runs(flags):
    out = []
    for v, grp in itertools.groupby(flags, key=lambda z: z[1]):
        grp = list(grp)
        if v:
            out.append((grp[0][0], grp[-1][0]))
    return out


T0 = int(math.ceil(t_order))
up = [(t0, chk.clear_span(route(t0, math.inf), t0, t0 + climb_s)) for t0 in range(T0, 2600)]
print("take-off column clear for launches at (s, runs):", runs(up))
down = [(td, chk.clear_span(route(td - 1000, td), td, td + land_hold_s)) for td in range(T0, 2600)]
print("descent column clear for descents at (s, runs), scheduled drones only:", runs(down))
down2 = [(td, chk2.clear_span(route(td - 1000, td), td, td + land_hold_s)) for td in range(T0, 2600)]
print("descent column clear for descents at (s, runs), with the ordered routes:", runs(down2))
