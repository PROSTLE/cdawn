#!/usr/bin/env python3
"""What the conveyor line needs, from the analyser in cdawn/autonomy/formation.py (docs/00 §4).

    python tools/conveyor_estimate.py [scenario] [--fleet N] [--t-max-min M] [--landing S] [--takeoff S]
                                      [--r-comm A,B,...] [--manifest FILE] [--needs]

NOT a simulation and not a result: it prints what `formation.design` derives from the scenario, the
manifest and the parameters. For each R_COMM (the params file's value, the ceiling, and the value
half-way, or the list given) it prints the slots, the rotation period, the fleet needed, and what
limits the line when the full width cannot be held. The same function runs in the autonomy, so this
table and the code cannot disagree. `--landing` and `--takeoff` override the scenario's `apron`
values to show how much the apron's speed matters; `--needs` adds, per R_COMM, the slowest landing
that still holds the widest line this fleet can hold. `--manifest` reads the pad positions from a
real manifest (for example a copy of the organisers' `manifest.json`) instead of the twin's.
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cdawn.autonomy.formation import design, fit_band, inputs_from_scenario, step_timing  # noqa: E402
from cdawn.config import load_manifest_file, load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

FASTEST_LANDING_S = 1.0     # lower end of the --needs search: an apron that costs nothing
SEARCH_STEPS = 24           # halvings of the --needs search (resolution well under a second)


def slowest_landing(inp, widest: int) -> float | None:
    """Largest apron.landing_budget_s at which `design` still holds `widest` search slots."""
    hi = inp.landing_budget_s
    if design(inp).n_search >= widest:
        while design(replace(inp, landing_budget_s=2.0 * hi)).n_search >= widest and hi < inp.t_max_s:
            hi *= 2.0
        lo, hi = hi, 2.0 * hi
    else:
        lo = FASTEST_LANDING_S
        if design(replace(inp, landing_budget_s=lo)).n_search < widest:
            return None
    for _ in range(SEARCH_STEPS):
        mid = (lo + hi) / 2.0
        lo, hi = (mid, hi) if design(replace(inp, landing_budget_s=mid)).n_search >= widest else (lo, mid)
    return lo


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("scenario", nargs="?", default="uavsim_forest_1000")
    ap.add_argument("--fleet", type=int, help="fleet size (default: one drone per pad the scenario allows)")
    ap.add_argument("--t-max-min", type=float, help="T_MAX_BATTERY in minutes (default: params file)")
    ap.add_argument("--landing", type=float, help="apron.landing_budget_s override")
    ap.add_argument("--takeoff", type=float, help="apron.takeoff_cycle_s override")
    ap.add_argument("--r-comm", help="comma-separated R_COMM values (default: params value, half-way, ceiling)")
    ap.add_argument("--manifest", help="manifest JSON to take the area, mast and pads from (default: the twin's)")
    ap.add_argument("--needs", action="store_true", help="also print the slowest landing that holds the widest line")
    a = ap.parse_args()
    sc = load_scenario(a.scenario)
    ep = load_params()
    if a.manifest:
        man = load_manifest_file(a.manifest)
        pads = min(a.fleet or len(man.vehicles), len(man.vehicles))
        man = replace(man, vehicles=man.vehicles[:pads])
    else:
        world = build_world(sc, 1)
        pads = a.fleet or int(sc.get("fleet.count"))
        man = parse_manifest(make_manifest(sc, world, pads), "<estimate>")
    t_max = (a.t_max_min * 60.0) if a.t_max_min else ep.t_max_battery_s
    ceiling = sc.num("comms.r_comm_ceiling_m")
    ranges = ([float(x) for x in a.r_comm.split(",")] if a.r_comm
              else [ep.r_comm_m, (ep.r_comm_m + ceiling) / 2.0, ceiling])
    rows = []
    for r in ranges:
        inp = inputs_from_scenario(sc, man, r, ep.r_safe_m, t_max, pads)
        if a.landing is not None:
            inp = replace(inp, landing_budget_s=a.landing)
        if a.takeoff is not None:
            inp = replace(inp, takeoff_cycle_s=a.takeoff)
        ch = design(inp)
        if not (ch.feasible and step_timing(ch, inp).ok):           # 07 D222: the sweep band the drones fall back to
            banded = fit_band(inp)
            if banded is not inp:
                inp, ch = banded, design(banded)
        rows.append((r, inp, ch))
    first = rows[0][1]
    print(f"scenario {sc.get('name')} · fleet {pads} · R_SAFE {ep.r_safe_m:.0f} m · T_MAX {t_max / 60:.0f} min · "
          f"landing {first.landing_budget_s:.0f} s · take-off {first.takeoff_cycle_s:.0f} s · swap {first.swap_s:.0f} s · "
          f"analyser output, not a simulation")
    print("R_COMM | link + search = slots | full line | covered | period_s | hold_s | sortie_s | apron      | fleet | "
          "pass_s | mean wait_s | closest rest / step_m | longest hop_m | timed | limited by")
    for r, inp, ch in rows:
        if not ch.feasible:
            print(f"{r:6.0f} | no conveyor line: {ch.reason} (a full line needs {ch.n_search_full} search slots)")
            continue
        hold = ch.landing_start_s - ch.time_home_s
        tm = step_timing(ch, inp)                   # B03 review: say whether the line's step can be timed
        print(f"{r:6.0f} | {ch.n_link:4d} + {ch.n_search:6d} = {ch.n_slots:5d} | {ch.n_search_full:9d} | "
              f"{ch.covered_fraction:7.1%} | {ch.period_s:8.0f} | {hold:6.0f} | {ch.sortie_s:8.0f} | {ch.apron_mode:10s} | "
              f"{ch.fleet_needed:5d} | {ch.pass_s:6.0f} | {ch.mean_wait_s:11.0f} | "
              f"{ch.min_pair_m:12.1f} / {ch.min_pair_step_m:5.1f} | {ch.max_hop_m:13.1f} | "
              f"{'yes' if tm.ok else 'NO: ' + tm.reason} | {ch.reason or '-'}")
    if a.needs:
        print("\nR_COMM | widest line this fleet could hold (search slots, covered) | slowest landing that holds it, "
              f"take-off {first.takeoff_cycle_s:.0f} s")
        for r, inp, _ch in rows:
            best = design(replace(inp, landing_budget_s=FASTEST_LANDING_S))
            if not best.feasible:
                print(f"{r:6.0f} | none: {best.reason}")
                continue
            need = slowest_landing(inp, best.n_search)
            print(f"{r:6.0f} | {best.n_search} of {best.n_search_full}, {best.covered_fraction:.1%}, "
                  f"{best.n_slots} slots, fleet {best.fleet_needed}"
                  f"{'' if best.n_search == best.n_search_full else ' (limited by ' + best.reason + ')'} | "
                  f"{'-' if need is None else f'{need:.0f} s'}")


if __name__ == "__main__":
    main()
