"""Why no bridge fills the missed turns of the blackout replay (07 D195): fly the replay to a time after the radio returns,
then run the GCS's bridge candidate checks for every hole it sees and print the first check that rejects each pair.
    python eval_results/blackout_20261121/why_no_bridge.py [--t 330]"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).parent))

from cdawn.autonomy import bridge as br  # noqa: E402
from cdawn.eval.batch import _apply, make_sim  # noqa: E402
from replay import BLACKOUT, job  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--t", type=float, default=330.0)
    a = ap.parse_args()
    j = job(688060743, "blackout", Path("/tmp"))
    j["log_dir"] = False
    sim = make_sim(j)
    k = 0
    while sim.t < a.t:
        while k < len(BLACKOUT) and sim.t >= BLACKOUT[k]["t"]:
            _apply(sim, BLACKOUT[k])
            k += 1
        sim.step()
    g = sim.gcs
    t = sim.t
    s = g.turns.s
    view = g.turns.view(s)
    spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
    by = {f.sysid: f for f in g.fleet.values()}
    heard = {f.sysid for f in g.fleet.values() if f.tel is not None and t - f.t_tel <= g.hb_timeout}
    print(f"t {t:.1f}  spares {spares}  heard {len(heard)}  step {s.clock.last_step(t)}")
    for f in g.fleet.values():
        tel = f.tel
        if tel is None or not tel.get("conv_missed"):
            continue
        for e in tel["conv_missed"]:
            print(f"hole entry {e} (owner {f.name}, lost {f.lost}), slot {s.slot_q(t, e)}, "
                  f"exit step {s.exit_step(e)}, step time now {s.clock.step_time(s.clock.last_step(t)):.1f}")
            for x in [*spares, f.sysid]:
                gx = by.get(x)
                why = None
                if gx is None or gx.tel is None:
                    why = "no telemetry"
                elif not gx.tel["on_ground"] or gx.tel.get("state") != "PAD_READY":
                    why = f"state {gx.tel.get('state')}"
                elif x not in heard:
                    why = "not heard"
                elif (gx.tel.get("roster_h") or -1e9) < t - g.t_eff / 2.0:
                    why = f"roster_h {gx.tel.get('roster_h')}"
                if why is None:
                    r = br.plan(s, e, x, t + g.bridge_lead, view.owner, tuple(g.bridges.values()),
                                spares=spares, reach_fraction=g.bridge_reach, takeoff_slack_s=g.bridge_slack)
                    if r is None:
                        why = "bridge.plan None"
                    else:
                        nxt = next((jj for jj in view.turns(x, 0) if s.launches_on(jj) and s.takeoff_at(jj) >= t), None)
                        ready = r.t_land + s.landing_budget + s.swap
                        if nxt is not None and s.takeoff_at(nxt) < ready:
                            why = f"own next turn {nxt} at {s.takeoff_at(nxt):.0f} s before the bridge is over {ready:.0f} s"
                        else:
                            why = f"OK: launch {r.t0:.0f} s, land {r.t_land:.0f} s"
                print(f"   candidate {by[x].name if x in by else x}: {why}")


if __name__ == "__main__":
    main()
