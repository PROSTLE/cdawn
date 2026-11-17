"""Brief B02 fifth session, step 5's harness gate (07 D99, D118): launch turns handed over by the GCS with an
effect time. Cases (`cdawn.eval.conveyor_harness.HANDOVER_CASES`): a chain drone truly lost; a pad drone lost
just before its turn; a chain drone flying on with its radio off; one deaf to the GCS only; one with its radio
off that comes back and is handed its turns again; the GCS silent from mid-fill, silent after a loss, down for
600 s, restarted after a loss. Each at beacon loss 0, 30, 60 and 100 % (the GCS's messages too; one seed at 0 %,
five at the others), at R_COMM 50, 75 and 100. With `--no-gcs` the same cases with no hand-over (the floor).

    python eval_results/b02_worker5_20261117/step5_gate.py [--workers N] [--out <stem>] [--no-gcs]

Pass: never two launches on one step; no tick below R_SAFE + buffer. Reported: turns nobody flew after the
disturbance, the time the line is short of a drone, hand-overs, withheld turns. Exit 0 only if every run passed.
"""
import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.eval.conveyor_harness import (GEOMETRY_CHANGES, HANDOVER_CASES, LOSS_RATES, LOSSY_SEEDS, World,  # noqa: E402
                                         clock_fleet, run_geometry_case, run_handover_case)
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402


def one(job):
    r, case, drop, seed, no_gcs, t_eff = job
    sc = load_scenario("uavsim_forest_500")
    ep = load_params()
    w = build_world(sc, 1)
    man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<step5>")
    W = World.build(sc, man, r, ep.r_safe_m, ep.t_max_battery_s)
    if no_gcs:
        W = replace(W, t_eff_s=None)
    elif t_eff is not None:
        W = replace(W, t_eff_s=t_eff)
    t = time.time()
    lim = 3 * W.ch.n_slots * W.ch.period_s
    if case in GEOMETRY_CHANGES:
        res = run_geometry_case(W, clock_fleet, case, drop, seed, lim, W.t_eff_s)
    else:
        res = run_handover_case(W, clock_fleet, case, drop, seed, lim)
    d = asdict(res)
    d.update(r_comm=r, no_gcs=no_gcs, t_eff_s=W.t_eff_s, wall_s=round(time.time() - t, 1))
    return d


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "step5_gate"))
    ap.add_argument("--no-gcs", action="store_true")
    ap.add_argument("--rates", default=None)
    ap.add_argument("--t-eff", type=float, default=None, help="T_eff instead of the scenario's (a sweep)")
    ap.add_argument("--cases", default=None)
    ap.add_argument("--ranges", default="50,75,100")
    a = ap.parse_args()
    rates = LOSS_RATES if a.rates is None else tuple(float(x) for x in a.rates.split(","))
    cases = HANDOVER_CASES if a.cases is None else tuple(a.cases.split(","))
    jobs = [(r, c, d, s, a.no_gcs, a.t_eff) for r in (float(x) for x in a.ranges.split(",")) for c in cases
            for d in rates for s in ((1,) if d == 0.0 else LOSSY_SEEDS)]
    if a.cases is None and not a.no_gcs:
        # R_COMM 100 -> 75 and R_SAFE 20 -> 25 announced in the GCS's rosters, one pad drone deaf to it (07 D111,
        # D99): at 100 % loss no drone hears the change at all, which no protocol can act on, so 0-60 %
        jobs += [(100.0, c, d, s, False, a.t_eff) for c in ("rcomm_100_to_75_gcs", "rsafe_20_to_25_gcs")
                 for d in rates if d < 1.0 for s in ((1,) if d == 0.0 else LOSSY_SEEDS)]
    with ProcessPoolExecutor(a.workers) as ex:
        rows = list(ex.map(one, jobs))
    Path(a.out + ".jsonl").write_text("".join(json.dumps(x, default=str) + "\n" for x in rows), encoding="utf-8")
    title = "no hand-over (the floor)" if a.no_gcs else f"hand-over with T_eff {rows[0]['t_eff_s']:g} s"
    lines = [f"# Step 5 in the harness: {title} (brief B02 fifth session, 07 D99, D118)", "",
             "Clock slots in metres (`cdawn/eval/conveyor_harness.py`, `run_handover_case`), `uavsim_forest_500`, "
             "a GCS at the mast (`HarnessGCS`) hearing and sending with the beacons' loss rate. Pass: never two "
             "launches on one step, no tick below R_SAFE + buffer. Turns unflown: launch steps after the "
             "disturbance on which nobody launched (mean over seeds). Short: seconds after the disturbance in "
             "periods with a slot never held (mean).", "",
             "| `R_COMM` | case | loss | runs passed | double launches | closest pair (m) | turns unflown / after | short (s) | hand-overs | withheld |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    groups = {}
    for x in rows:
        groups.setdefault((x["r_comm"], x["case"], x["drop"]), []).append(x)
    for (r, case, drop), xs in groups.items():
        ok = sum(1 for x in xs if x["passed"])
        m = len(xs)
        if "turns_unflown" not in xs[0]:                    # a geometry change (`run_geometry_case`)
            lines.append(f"| {r:g} | {case} | {int(drop * 100)} % | {ok} / {m} | {sum(len(x['double_launches']) for x in xs)} | "
                         f"{min(x['min_pair_m'] for x in xs):.2f} | new line first launch {xs[0]['gap_s']} s after | "
                         f"whole {xs[0]['new_line_whole_s']} s after | | {sum(x['withheld'] for x in xs) / m:.1f} |")
            continue
        lines.append(f"| {r:g} | {case} | {int(drop * 100)} % | {ok} / {m} | {sum(len(x['double_launches']) for x in xs)} | "
                     f"{min(x['min_pair_m'] for x in xs):.2f} | {sum(x['turns_unflown'] for x in xs) / m:.1f} / "
                     f"{sum(x['turns_after'] for x in xs) / m:.0f} | {sum(x['short_s'] for x in xs) / m:.0f} | "
                     f"{sum(x['handovers'] for x in xs) / m:.1f} | {sum(x['withheld'] for x in xs) / m:.1f} |")
    bad = [x for x in rows if not x["passed"]]
    lines += ["", f"Runs: {len(rows)}; failed: {len(bad)}."]
    for x in bad[:10]:
        lines.append(f"- FAIL {x['r_comm']} {x['case']} {x['drop']} seed {x['seed']}: breach {x['first_breach']}, "
                     f"double {x['double_launches'][:3]}")
    Path(a.out + ".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
