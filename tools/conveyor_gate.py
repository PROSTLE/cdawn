"""Run gate item 2 of brief B02 (07 D88) for a conveyor protocol and write the scores.

    python tools/conveyor_gate.py --fleet cdawn.autonomy.conveyor:harness_fleet --rcomm 50 \
        --out eval_results/<dir>/<name> [--workers N] [--cases lost_slot_3,fill] [--rates 0,0.3]

`--fleet module:function` (or path/to/file.py:function) names a function World -> Fleet
(cdawn/eval/conveyor_harness.py). Writes `<out>.jsonl` (one row per run) and `<out>.md` (cases passed
at each loss rate, the closest pair, the worst runs, and how fast a disturbed chain was whole again).
Exit code 0 only if every run passed.
"""
from __future__ import annotations

import argparse
import importlib
import importlib.util
import json
import math
import os
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _load(spec: str):
    mod, fn = spec.rsplit(":", 1)
    if mod.endswith(".py"):
        s = importlib.util.spec_from_file_location(Path(mod).stem, mod)
        m = importlib.util.module_from_spec(s)
        sys.modules[Path(mod).stem] = m
        s.loader.exec_module(m)
    else:
        m = importlib.import_module(mod)
    return getattr(m, fn)


_W = {}


def _world(scenario: str, r_comm: float):
    key = (scenario, r_comm)
    if key not in _W:
        from cdawn.config import load_params, load_scenario, parse_manifest
        from cdawn.eval.conveyor_harness import World
        from cdawn.twin.sim import make_manifest
        from cdawn.twin.world import build_world
        sc = load_scenario(scenario)
        ep = load_params()
        wd = build_world(sc, 1)
        man = parse_manifest(make_manifest(sc, wd, len(wd.pads)), "<conveyor_gate>")
        _W[key] = World.build(sc, man, r_comm, ep.r_safe_m, ep.t_max_battery_s)
    return _W[key]


def _one(args):
    scenario, r_comm, fleet_spec, case, drop, seed = args
    from cdawn.eval.conveyor_harness import run_case
    w = _world(scenario, r_comm)
    fill_limit = 3.0 * w.ch.n_slots * w.ch.period_s
    t0 = time.time()
    r = run_case(w, _load(fleet_spec), case, drop, seed, fill_limit)
    d = asdict(r)
    d["wall_s"] = round(time.time() - t0, 1)
    return d


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fleet", required=True)
    ap.add_argument("--scenario", default="uavsim_forest_500")
    ap.add_argument("--rcomm", type=float, default=None, help="default: params.yaml")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=max((os.cpu_count() or 4) - 2, 1))
    ap.add_argument("--cases", default="")
    ap.add_argument("--rates", default="")
    ap.add_argument("--seeds", default="", help="lossy-rate seeds, comma list (default: the gate's five)")
    a = ap.parse_args(argv)
    from cdawn.config import load_params
    from cdawn.eval.conveyor_harness import matrix, LOSS_RATES
    r_comm = a.rcomm if a.rcomm is not None else load_params().r_comm_m
    w = _world(a.scenario, r_comm)
    if not w.timing.ok:
        print("step timing infeasible:", w.timing.reason)
        return 2
    rates = tuple(float(x) for x in a.rates.split(",")) if a.rates else LOSS_RATES
    seeds = tuple(int(x) for x in a.seeds.split(",")) if a.seeds else None
    runs = matrix(w.ch.n_slots, rates) if seeds is None else matrix(w.ch.n_slots, rates, seeds)
    if a.cases:
        keep = set(a.cases.split(","))
        runs = [r for r in runs if r[0] in keep]
    jobs = [(a.scenario, r_comm, a.fleet, c, d, s) for c, d, s in runs]
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    rows = []
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for d in ex.map(_one, jobs):
            rows.append(d)
            print(f"{d['case']:>18} drop {d['drop']:.1f} seed {d['seed']}: {'pass' if d['passed'] else 'FAIL'} "
                  f"min {d['min_pair_m']:.2f} m, breach ticks {d['breach_ticks']} ({d['wall_s']} s)", flush=True)
    with open(out.with_suffix(".jsonl"), "w", encoding="utf-8") as f:
        for d in rows:
            f.write(json.dumps(d, default=str) + "\n")
    out.with_suffix(".md").write_text(summarise(rows, a, r_comm, w, time.time() - t0), encoding="utf-8")
    print(out.with_suffix(".md").read_text(encoding="utf-8"))
    return 0 if all(d["passed"] for d in rows) else 1


def summarise(rows, a, r_comm, w, wall) -> str:
    by_rate = defaultdict(lambda: [0, 0])
    cases_by_rate = defaultdict(lambda: defaultdict(lambda: True))
    for d in rows:
        by_rate[d["drop"]][0] += d["passed"]
        by_rate[d["drop"]][1] += 1
        cases_by_rate[d["drop"]][d["case"]] &= d["passed"]
    lines = [f"# Gate item 2 (brief B02, 07 D88): `{a.fleet}`", "",
             f"Scenario `{a.scenario}`, `R_COMM` {r_comm:g} m, {w.ch.n_slots} slots, period {w.ch.period_s:.1f} s, "
             f"fill period {w.timing.fill_period_s:.1f} s, minimum separation {w.min_sep:g} m "
             f"(`R_SAFE` + buffer), {len(rows)} runs, {wall / 60:.1f} min wall.", "",
             "| loss | runs passed | cases passed (all seeds) | closest pair (m) | runs with a breach |",
             "|---|---|---|---|---|"]
    for r in sorted(by_rate):
        rr = [d for d in rows if d["drop"] == r]
        cs = cases_by_rate[r]
        lines.append(f"| {r:.0%} | {by_rate[r][0]} / {by_rate[r][1]} | {sum(cs.values())} / {len(cs)} | "
                     f"{min(d['min_pair_m'] for d in rr):.2f} | {sum(1 for d in rr if d['breach_ticks'])} |")
    fails = [d for d in rows if not d["passed"]]
    lines += ["", f"Failed runs: {len(fails)}."]
    if fails:
        lines += ["", "| case | loss | seed | closest (m) | breach ticks | first breach (t, pair, d) | where | doubled |",
                  "|---|---|---|---|---|---|---|---|"]
        for d in sorted(fails, key=lambda d: d["min_pair_m"])[:40]:
            fb = d["first_breach"]
            fbs = f"{fb['t']} s, {fb['a']}-{fb['b']}, {fb['d']:.1f} m" if fb else ""
            lines.append(f"| {d['case']} | {d['drop']:.0%} | {d['seed']} | {d['min_pair_m']:.2f} | {d['breach_ticks']} | "
                         f"{fbs} | {d['breach_kind']} | {d['doubled_after_settling']} |")
    lines += ["", "Chain whole again after the disturbance (s; median over seeds, `never` if not within the run):", "",
              "| case | " + " | ".join(f"{r:.0%}" for r in sorted(by_rate)) + " |",
              "|---|" + "---|" * len(by_rate)]
    for c in dict.fromkeys(d["case"] for d in rows):
        cells = []
        for r in sorted(by_rate):
            v = [d["whole_again_s"] for d in rows if d["case"] == c and d["drop"] == r and d["disturbed_at_s"] is not None]
            if not v:
                cells.append("–")
                continue
            got = sorted(x for x in v if x is not None)
            cells.append("never" if len(got) * 2 < len(v) else f"{got[len(got) // 2]:.0f}"
                         + ("" if len(got) == len(v) else f" ({len(v) - len(got)} never)"))
        lines.append(f"| {c} | " + " | ".join(cells) + " |")
    lines += ["", f"Longest sortie in any run: {max(d['longest_sortie_s'] for d in rows):.0f} s "
              f"(`T_MAX_BATTERY` {w.inp.t_max_s:g} s)."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    sys.exit(main())
