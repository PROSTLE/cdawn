#!/usr/bin/env python3
"""What the conveyor line needs, from the analyser in cdawn/autonomy/formation.py (docs/00 §4).

    python tools/conveyor_estimate.py [scenario] [--fleet N] [--t-max-min M] [--landing S] [--takeoff S]

NOT a simulation and not a result: it prints what `formation.design` derives from the scenario, the
manifest and the parameters. For each R_COMM (the params file's value, the ceiling, and the value
half-way) it prints the slots, the rotation period, the fleet needed, and what limits the line when
the full width cannot be held. The same function runs in the autonomy, so this table and the code
cannot disagree. `--landing` and `--takeoff` override the scenario's `apron` values to show how much
the apron's speed matters.
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cdawn.autonomy.formation import design, inputs_from_scenario  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("scenario", nargs="?", default="uavsim_forest_500")
    ap.add_argument("--fleet", type=int, help="fleet size (default: one drone per pad the scenario allows)")
    ap.add_argument("--t-max-min", type=float, help="T_MAX_BATTERY in minutes (default: params file)")
    ap.add_argument("--landing", type=float, help="apron.landing_budget_s override")
    ap.add_argument("--takeoff", type=float, help="apron.takeoff_cycle_s override")
    a = ap.parse_args()
    sc = load_scenario(a.scenario)
    ep = load_params()
    world = build_world(sc, 1)
    pads = a.fleet or int(sc.get("fleet.count"))
    man = parse_manifest(make_manifest(sc, world, pads), "<estimate>")
    t_max = (a.t_max_min * 60.0) if a.t_max_min else ep.t_max_battery_s
    ceiling = sc.num("comms.r_comm_ceiling_m")
    print(f"scenario {sc.get('name')} · fleet {pads} · R_SAFE {ep.r_safe_m:.0f} m · T_MAX {t_max / 60:.0f} min · "
          f"analyser output, not a simulation")
    print("R_COMM | link search slots | full line | covered | period_s | fleet needed | pass_s | mean wait_s | "
          "closest slots_m | longest hop_m | limited by")
    for r in (ep.r_comm_m, (ep.r_comm_m + ceiling) / 2.0, ceiling):
        inp = inputs_from_scenario(sc, man, r, ep.r_safe_m, t_max, pads)
        if a.landing is not None:
            inp = replace(inp, landing_budget_s=a.landing)
        if a.takeoff is not None:
            inp = replace(inp, takeoff_cycle_s=a.takeoff)
        ch = design(inp)
        if not ch.feasible:
            print(f"{r:6.0f} | no conveyor line: {ch.reason} (a full line needs {ch.n_search_full} search slots)")
            continue
        print(f"{r:6.0f} | {ch.n_link:4d} {ch.n_search:6d} {ch.n_slots:5d} | {ch.n_search_full:9d} | {ch.covered_fraction:7.0%} | "
              f"{ch.period_s:8.0f} | {ch.fleet_needed:12d} | {ch.pass_s:6.0f} | {ch.mean_wait_s:11.0f} | "
              f"{ch.min_pair_m:15.1f} | {ch.max_hop_m:13.1f} | {ch.reason or '-'}")


if __name__ == "__main__":
    main()
