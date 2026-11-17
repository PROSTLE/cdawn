"""Brief B02 fifth session, step 3: the link to the mast during a step, from the schedule alone (no flight).

For one rotation step well after the fill, every drone's scheduled position (`Schedule.where`) every
0.5 s; the mesh as the twin builds it (a link where the 3D distance is at most R_COMM, the GCS node at
its mast height; line of sight not modelled here: the 500 m forest is flat); and per instant: the share
of airborne drones with a route to the mast, the gate drone's and the entrant's distance to the mast,
and the distance between them. What the schedule promises if every drone were exactly on it.

    python eval_results/b02_worker5_20261117/mast_gap.py --rcomm 50 [--fleet 19]
"""
from __future__ import annotations

import argparse
import math
import sys
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from cdawn.autonomy import conveyor as cv  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402


def build(r_comm: float, fleet: int | None):
    sc = load_scenario("uavsim_forest_500")
    ep = load_params()
    w = build_world(sc, 1)
    man0 = parse_manifest(make_manifest(sc, w, len(w.pads)), "<gap>")
    if fleet is None:
        from cdawn.autonomy import formation as fm
        ch = fm.design(fm.inputs_from_scenario(sc, man0, r_comm, ep.r_safe_m, ep.t_max_battery_s))
        fleet = min(ch.fleet_needed, len(w.pads))
    man = parse_manifest(make_manifest(sc, w, fleet), "<gap>")
    s = cv.schedule_from_scenario(sc, man, r_comm, ep.r_safe_m, ep.t_max_battery_s)
    pads = {v.sysid: (v.spawn_enu[0], v.spawn_enu[1]) for v in man.vehicles}
    mast = (*man.gcs_pose_enu[:2], sc.num("comms.gcs_antenna_m"))
    return s, pads, mast, fleet


def connected(pos: dict, mast, r: float) -> set:
    seen, q = set(), deque(["gcs"])
    nodes = dict(pos, gcs=mast)
    while q:
        a = q.popleft()
        for b, p in nodes.items():
            if b not in seen and b != a and math.dist(nodes[a], p) <= r:
                seen.add(b)
                q.append(b)
    seen.discard("gcs")
    return seen


def period_share(s, pads, mast, r, J, dt):
    """(mean share of airborne drones with a route, seconds with fewer than half connected) over step J."""
    n = s.ch.n_slots
    entries = range(max(1, J - n - 2), J + 2)
    tJ = s.clock.step_time(J)
    shares, cut, k = [], 0.0, 0
    while k * dt < s.clock.step_time(J + 1) - tJ - 1e-9:
        pos = {}
        for e in entries:
            sp = s.where(tJ + k * dt, e, pads[s.roster.owner(e)])
            if sp.pos[2] > 0.3:
                pos[e] = sp.pos
        sh = len(connected(pos, mast, r)) / max(len(pos), 1)
        shares.append(sh)
        cut += dt if sh < 0.5 else 0.0
        k += 1
    return sum(shares) / len(shares), cut


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rcomm", type=float, required=True)
    ap.add_argument("--fleet", type=int)
    ap.add_argument("--step", type=int, help="rotation step to look at (default: 6 after the fill)")
    ap.add_argument("--dt", type=float, default=0.5)
    ap.add_argument("--steps", type=int, default=1, help="average over this many steps from --step (one line each)")
    a = ap.parse_args()
    if a.steps > 1:
        s, pads, mast, fleet = build(a.rcomm, a.fleet)
        j0 = a.step or s.clock.n_fill + 1
        tot = []
        for j in range(j0, j0 + a.steps):
            m = period_share(s, pads, mast, a.rcomm, j, a.dt)
            tot.append(m)
            print(f"step {j} at {s.clock.step_time(j):7.1f} s: lead {s.clock.step_time(j) + s.tm.climb_s + s.tm.slide_s - getattr(s, "enter_start", lambda e: s.clock.step_time(e) + s.tm.climb_s + s.tm.slide_s)(j):4.1f} s, "
                  f"airborne connected {100 * m[0]:5.1f} %, seconds with no route for the chain {m[1]:4.1f}")
        print(f"R_COMM {a.rcomm:g}: mean over {a.steps} steps {100 * sum(x[0] for x in tot) / len(tot):.1f} %, "
              f"chain cut {sum(x[1] for x in tot) / len(tot):.1f} s a step")
        return 0
    s, pads, mast, fleet = build(a.rcomm, a.fleet)
    n, ck, tm = s.ch.n_slots, s.clock, s.tm
    J = a.step or ck.n_fill + 6
    tJ = ck.step_time(J)
    print(f"R_COMM {a.rcomm:g}, fleet {fleet}, {n} slots, period {s.ch.period_s:.1f} s, step {J} at {tJ:.1f} s; "
          f"step = climb {tm.climb_s:.1f} + slide {tm.slide_s:.1f} + enter {tm.enter_s:.1f} s; "
          f"min sep {s.inp.min_sep_m:g} m")
    print(f"mast {tuple(round(x, 1) for x in mast)}, gate {tuple(round(x, 1) for x in s.ch.gate_xy)} "
          f"({math.dist(mast[:2], s.ch.gate_xy):.1f} m horizontally), waiting point "
          f"{tuple(round(x, 1) for x in tm.entry_xy)} ({math.dist(mast[:2], tm.entry_xy):.1f} m), "
          f"search layer {s.zs:g} m")
    entries = range(max(1, J - n - 2), J + 2)
    owner = {e: s.roster.owner(e) for e in entries}
    print(" t-step | airborne connected | gate drone: phase, to mast | entrant: phase, to mast | entrant-gate drone")
    worst = []
    k = 0
    while k * a.dt <= s.ch.period_s + 1e-9:
        t = tJ + k * a.dt
        pos, ph = {}, {}
        for e in entries:
            sp = s.where(t, e, pads[owner[e]])
            if sp.pos[2] > 0.3:
                pos[e], ph[e] = sp.pos, cv.PHASE_NAME[sp.phase]
        con = connected(pos, mast, a.rcomm)
        g, en = J - 1, J                               # the drone in slot 1 at step J entered at J - 1; J enters
        dg = math.dist(pos[g], mast) if g in pos else float("nan")
        de = math.dist(pos[en], mast) if en in pos else float("nan")
        dge = math.dist(pos[g], pos[en]) if g in pos and en in pos else float("nan")
        share = len(con) / max(len(pos), 1)
        worst.append((share, k * a.dt))
        if k % 4 == 0 or share < 1.0:
            print(f" {k * a.dt:6.1f} | {len(con):2d}/{len(pos):2d} {100 * share:5.1f} % | "
                  f"{ph.get(g, '-'):7s} {dg:6.1f} | {ph.get(en, '-'):7s} {de:6.1f} | {dge:6.1f}")
        k += 1
    print(f"mean share over the period: {100 * sum(x for x, _ in worst) / len(worst):.1f} %")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
