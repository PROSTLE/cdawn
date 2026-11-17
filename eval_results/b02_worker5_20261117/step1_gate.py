"""Brief B02 fifth session, the harness gates of steps 1 and 2 (07 D111, D114): the end rule, and a T_MAX_BATTERY drop to 75 % during
the fill and during rotation, R_COMM 100 -> 75 and R_SAFE 20 -> 25, each at beacon loss 0, 30, 60 and
100 % (one seed at 0 %, five at the others), at R_COMM 50, 75 and 100 (the R_COMM change from 100 only).

    python eval_results/b02_worker5_20261117/step1_gate.py [--workers N] [--out <stem>]

Writes <stem>.jsonl and <stem>.md. Exit 0 only if every run passed.
"""
import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.eval.conveyor_harness import (CHANGE_CASES, GEOMETRY_CHANGES, LOSS_RATES, LOSSY_SEEDS, World,  # noqa: E402
                                         clock_fleet, run_change_case, run_end_case, run_geometry_case)
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402


def one(job):
    r, case, drop, seed = job
    sc = load_scenario("uavsim_forest_500")
    ep = load_params()
    w = build_world(sc, 1)
    man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<step1>")
    W = World.build(sc, man, r, ep.r_safe_m, ep.t_max_battery_s)
    lim = 3 * W.ch.n_slots * W.ch.period_s
    t = time.time()
    if case == "end_rule":
        res = run_end_case(W, clock_fleet, case, drop, seed, lim)
    elif case in GEOMETRY_CHANGES:
        res = run_geometry_case(W, clock_fleet, case, drop, seed, lim, sc.num("policy.change_effect_s"))
    else:
        res = run_change_case(W, clock_fleet, case, drop, seed, lim)
    d = asdict(res)
    d.update(r_comm=r, wall_s=round(time.time() - t, 1))
    return d


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "step1_gate"))
    a = ap.parse_args()
    jobs = []
    for r in (50.0, 75.0, 100.0):
        for case in CHANGE_CASES + ("end_rule",):
            if case == "rcomm_100_to_75" and r != 100.0:
                continue
            for drop in LOSS_RATES:
                for seed in ((1,) if drop == 0.0 else LOSSY_SEEDS):
                    jobs.append((r, case, drop, seed))
    with ProcessPoolExecutor(a.workers) as ex:
        rows = list(ex.map(one, jobs))
    Path(a.out + ".jsonl").write_text("".join(json.dumps(x, default=str) + "\n" for x in rows), encoding="utf-8")
    lines = ["# Steps 1 and 2 in the harness (brief B02 fifth session, 07 D111, D114)", "",
             "Clock slots in metres (`cdawn/eval/conveyor_harness.py`), `uavsim_forest_500`. Pass: no tick below "
             "R_SAFE + buffer in force (for a geometry change: the old line held to the old value and to the new "
             "R_SAFE until the new line's first launch, the new line to the new value); no sortie over the limit "
             "in force except one launched before a drop whose plan overruns it, and none of those longer than "
             "its plan before the drop.", "",
             "| `R_COMM` | case | loss | runs passed | closest pair (m) | slots after | pause steps | overrunning sorties (tolerated) | longest sortie (s) | new line: first launch / whole after the change (s) |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    groups = {}
    for x in rows:
        groups.setdefault((x["r_comm"], x["case"], x["drop"]), []).append(x)
    for (r, case, drop), xs in groups.items():
        ok = sum(1 for x in xs if x["passed"])
        x0 = xs[0]
        gap = "" if x0.get("gap_s") is None else f"{x0['gap_s']} / {x0['new_line_whole_s']}"
        lines.append(f"| {r:g} | {case} | {int(drop * 100)} % | {ok} / {len(xs)} | {min(x['min_pair_m'] for x in xs):.2f} | "
                     f"{x0['n_line']} | {x0['pauses']} | {max(x['tolerated'] for x in xs)} | "
                     f"{max(x['longest_sortie_s'] for x in xs):.1f} | {gap} |")
    bad = [x for x in rows if not x["passed"]]
    lines += ["", f"Runs: {len(rows)}; failed: {len(bad)}."]
    for x in bad[:10]:
        lines.append(f"- FAIL {x['r_comm']} {x['case']} {x['drop']} seed {x['seed']}: breach {x['first_breach']}, "
                     f"over {x['over_limit'][:3]}, longer {x['longer_than_planned'][:3]}")
    Path(a.out + ".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
