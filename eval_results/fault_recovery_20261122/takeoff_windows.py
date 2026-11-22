"""When can each pad launch a bridge? (twin, schedule only, no flight). For the undisturbed schedule of a case, for every
drone's pad and every launch second from --t0 to --t1: is the take-off column (launch command to the cruise layer, as
`bridge.plan` checks it) clear of all scheduled traffic, by `bridge._Check`? Prints, per pad, the clear seconds and the
longest wait from any second to the next clear launch, and which traffic blocks the spare's pad.

    python eval_results/fault_recovery_20261122/takeoff_windows.py --rcomm 50 --seed 1
"""
import argparse
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cdawn.autonomy import bridge as br  # noqa: E402
from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.eval import batch  # noqa: E402
import fly_switchoff as fs  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--rcomm", type=float, default=50.0); ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--t0", type=float, default=400.0); ap.add_argument("--t1", type=float, default=2400.0)
ap.add_argument("--entry", type=int, default=None, help="the lost entry the check is for (default: the line's middle)")
a = ap.parse_args()
job = {"scenario": "uavsim_forest_500", "seed": a.seed, "profile": "baseline", "schedule": [],
       "fleet": fs.fleet_for(a.rcomm, 1), "params": {"R_COMM": a.rcomm}, "overrides": {"policy": {"mode": "conveyor"}},
       "log_dir": False, "use_tuned": False, "vary": True}
sim = batch.make_sim(job)
while sim.gcs.turns is None or sim.t < 2.0:
    sim.step()
g = sim.gcs
s = g.turns.s
view = g.turns.view(s)
inp = s.inp
m = inp.min_sep_m
z_hi = s.zs + 2.0 * m
climb_s = inp.arm_to_air_s + g.bridge_slack + fm.leg_time(z_hi - inp.takeoff_handoff_m, inp.climb_max_mps, inp.a_max_mps2)
spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
print(f"R_COMM {a.rcomm:g}, seed {a.seed}: {len(s.fleet_sysids)} drones, spare(s) {spares}, n_slots {s.ch.n_slots}, "
      f"period {s.ch.period_s:.1f} s, climb to the cruise layer {climb_s:.1f} s, separation {m:g} m")
e_mid = a.entry or s.clock.last_step((a.t0 + a.t1) / 2)
rows = []
for x in s.fleet_sysids:
    pad = s.pads[x]
    chk = br._Check(s, e_mid, x, a.t0, view.owner, (), [y for y in spares if y != x], g.bridge_slack)
    clear, why = [], Counter()
    for t0 in range(int(a.t0), int(a.t1)):
        r = br.Route(e_mid, x, pad, t0, t0 + climb_s, z_hi, t0 + climb_s, math.inf, math.inf, pad, (0, 0), 0,
                     math.inf, 0, 0)
        ok = chk.clear_span(r, t0, t0 + climb_s)
        if ok:
            clear.append(t0)
    waits = []
    for t in range(int(a.t0), int(a.t1)):
        nxt = next((c for c in clear if c >= t), None)
        waits.append(math.inf if nxt is None else nxt - t)
    near = sum(1 for y, p in s.pads.items() if y != x and math.dist(p, pad) < m)
    rows.append((x, pad, near, len(clear), max(waits), sum(w for w in waits if w < math.inf) / max(1, len(waits)),
                 clear[:1], x in spares))
print("| sysid | pad (x, y) | pads within one separation | clear launch seconds | longest wait (s) | mean wait (s) | first | spare |")
print("|---|---|---|---|---|---|---|---|")
for x, pad, near, n, mx, mean, first, sp in rows:
    print(f"| {x} | ({pad[0]:.1f}, {pad[1]:.1f}) | {near} | {n} | {mx} | {mean:.1f} | {first} | {'yes' if sp else ''} |")
for x in spares:
    pad = s.pads[x]
    chk = br._Check(s, e_mid, x, a.t0, view.owner, (), [], g.bridge_slack)
    clear = [t0 for t0 in range(int(a.t0), int(a.t1))
             if chk.clear_span(br.Route(e_mid, x, pad, t0, t0 + climb_s, z_hi, t0 + climb_s, math.inf, math.inf, pad,
                                        (0, 0), 0, math.inf, 0, 0), t0, t0 + climb_s)]
    runs = []
    for c in clear:
        if runs and c == runs[-1][1] + 1:
            runs[-1][1] = c
        else:
            runs.append([c, c])
    print(f"spare {x}: clear launch seconds, as ranges:", ", ".join(f"{p}-{q}" for p, q in runs))
