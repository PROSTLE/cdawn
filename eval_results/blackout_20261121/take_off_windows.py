"""07 D195: how many of the replay's four missed turns can be flown late from their pads. Flies the blackout replay to
262 s (the owners heard again), then plans the rejoin of each missed entry (8-11) alone, and all four one after another
in three orders (each planned against the routes already planned), as the GCS would. Prints launch time and the time it
is down on its slot (`t_join + layer_s`); None: no clear route before the slot leaves the line. Also the slot-arrival
times of the two replays' orders from their `bridge_ordered` events.
    python eval_results/blackout_20261121/take_off_windows.py"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).parent))

from cdawn.autonomy import bridge as br  # noqa: E402
from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.eval.batch import _apply, make_sim  # noqa: E402
from replay import BLACKOUT, job  # noqa: E402


def main() -> None:
    j = job(688060743, "blackout", Path("/tmp"))
    j["log_dir"] = False
    sim = make_sim(j)
    k = 0
    while sim.t < 262.0:
        while k < len(BLACKOUT) and sim.t >= BLACKOUT[k]["t"]:
            _apply(sim, BLACKOUT[k])
            k += 1
        sim.step()
    g, t = sim.gcs, sim.t
    s = g.turns.s
    view = g.turns.view(s)
    spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]

    def plan(e, others):
        return br.plan(s, e, view.owner(e), t + g.bridge_lead, view.owner, tuple(others), spares=spares,
                       reach_fraction=g.bridge_reach, takeoff_slack_s=g.bridge_slack)

    def fmt(r):
        return None if r is None else f"launch {r.t0:.1f} s, cruise {r.z:.0f} m, on its slot {r.t_join + r.layer_s:.1f} s"

    print(f"t {t:.1f} s, spares {spares}, step period {s.ch.period_s:.1f} s")
    for e in (8, 9, 10, 11):
        print(f"alone  entry {e} (pad {s.pads[view.owner(e)]}): {fmt(plan(e, ()))}")
    for order in ((11, 10, 9, 8), (8, 9, 10, 11), (10, 11, 9, 8)):
        rs = []
        out = []
        for e in order:
            r = plan(e, rs)
            out.append(f"{e}: {fmt(r)}")
            if r is not None:
                rs.append(r)
        print(f"serial {order}: " + "; ".join(out))
    inp = s.inp
    for tag in ("after2_outward", "after2"):
        for d in (Path(__file__).parent / tag / "logs").glob("*blackout*"):
            for line in open(d / "events.jsonl"):
                ev = json.loads(line)
                if ev["ev"] == "bridge_ordered":
                    lay = fm.leg_time(ev["z"] - s.zs, inp.climb_max_mps, inp.a_max_mps2)
                    print(f"{tag}: entry {ev['entry']} launch {ev['t0']} s, on its slot {ev['t_join'] + lay:.1f} s")


if __name__ == "__main__":
    main()
