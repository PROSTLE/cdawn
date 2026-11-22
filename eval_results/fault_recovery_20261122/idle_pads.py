"""Which drones could bridge late in the mission? (twin, schedule only). For every drone: its last turn's landing (ready
again), its next turn after --t0 (by the manifest's roster), and its pad's clear take-off seconds in [--t0, --t1] as
`bridge.plan` checks the take-off column.   python eval_results/fault_recovery_20261122/idle_pads.py --rcomm 50 --t0 1500 --t1 2070"""
import argparse, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(Path(__file__).resolve().parent))
from cdawn.autonomy import bridge as br, formation as fm  # noqa: E402
from cdawn.eval import batch  # noqa: E402
import fly_switchoff as fs  # noqa: E402
ap = argparse.ArgumentParser(); ap.add_argument("--rcomm", type=float, default=50.0); ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--t0", type=float, default=1500.0); ap.add_argument("--t1", type=float, default=2070.0); a = ap.parse_args()
job = {"scenario": "uavsim_forest_500", "seed": a.seed, "profile": "baseline", "schedule": [], "fleet": fs.fleet_for(a.rcomm, 1),
       "params": {"R_COMM": a.rcomm}, "overrides": {"policy": {"mode": "conveyor"}}, "log_dir": False, "use_tuned": False, "vary": True}
sim = batch.make_sim(job)
while sim.gcs.turns is None or sim.t < 2.0:
    sim.step()
g = sim.gcs; s = g.turns.s; view = g.turns.view(s); inp = s.inp; m = inp.min_sep_m; z_hi = s.zs + 2 * m
climb_s = inp.arm_to_air_s + g.bridge_slack + fm.leg_time(z_hi - inp.takeoff_handoff_m, inp.climb_max_mps, inp.a_max_mps2)
e_mid = s.clock.last_step(a.t0)
print(f"R_COMM {a.rcomm:g}: last entry {s.last_entry}, its take-off {s.takeoff_at(s.last_entry):.1f} s, line's last landing {s.last_landing_s():.1f} s")
print("| sysid | last turn before t0 (ready at s) | next turn after t0 (take-off s) | clear take-off ranges in window |")
print("|---|---|---|---|")
for x in s.fleet_sysids:
    turns = []
    for j in view.turns(x, 0):                        # an endless generator: stop at the line's last entry
        if s.last_entry is not None and j > s.last_entry:
            break
        turns.append(j)
    prev = [j for j in turns if s.takeoff_at(j) < a.t0]
    nxt = [j for j in turns if s.takeoff_at(j) >= a.t0]
    pad = s.pads[x]
    chk = br._Check(s, e_mid, x, a.t0, view.owner, (), [], g.bridge_slack)
    clear = [t0 for t0 in range(int(a.t0), int(a.t1)) if chk.clear_span(br.Route(e_mid, x, pad, t0, t0 + climb_s, z_hi,
             t0 + climb_s, math.inf, math.inf, pad, (0, 0), 0, math.inf, 0, 0), t0, t0 + climb_s)]
    runs = []
    for c in clear:
        if runs and c == runs[-1][1] + 1: runs[-1][1] = c
        else: runs.append([c, c])
    print(f"| {x} | {(prev[-1], round(s.ready_at(prev[-1]), 1)) if prev else '-'} | {(nxt[0], round(s.takeoff_at(nxt[0]), 1)) if nxt else 'none'} | "
          f"{', '.join(f'{p}-{q}' for p, q in runs) or 'none'} |")
