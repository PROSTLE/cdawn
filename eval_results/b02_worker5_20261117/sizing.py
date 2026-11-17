"""B02 fifth session, take-off item: the analyser on `uavsim_forest_500` (24 pads, the twin's manifest)
at the three ranges, with and without ArduCopter's arm-to-air time (`vehicle.takeoff`). Estimates.

    python eval_results/b02_worker5_20261117/sizing.py
"""
import dataclasses
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

sc = load_scenario("uavsim_forest_500"); ep = load_params(); w = build_world(sc, 1)
man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<sizing>")
for tmax, fleets in ((ep.t_max_battery_s, (None,)), (600.0, (8, 16)), (1200.0, (16,))):
    for r in (50, 75, 100):
        for fleet in fleets:
            for arm in (0.0, None):
                inp = fm.inputs_from_scenario(sc, man, r, ep.r_safe_m, tmax, fleet)
                if arm is not None:
                    inp = dataclasses.replace(inp, arm_to_air_s=arm, takeoff_handoff_m=0.0)
                ch = fm.design(inp)
                tm = fm.step_timing(ch, inp)
                tag = "no delay" if arm is not None else f"arm {inp.arm_to_air_s:g} s"
                if not ch.feasible:
                    print(f"T_MAX {tmax:g} R_COMM {r} fleet {fleet or len(inp.pads_xy)} {tag}: no line ({ch.reason})")
                    continue
                print(f"T_MAX {tmax:g} R_COMM {r} fleet {fleet or len(inp.pads_xy)} {tag}: slots {ch.n_slots}, "
                      f"covered {100 * ch.covered_fraction:.1f} %, fleet needed {ch.fleet_needed}, period {ch.period_s:.1f} s, "
                      f"apron hold {fm.takeoff_apron_s(inp, tm.entry_xy if tm.fill_period_s else None):.1f} s, take-off {tm.takeoff_s:.1f} s, fill {tm.fill_period_s:.1f} s, "
                      f"sortie {ch.sortie_s:.1f} s, landing start {ch.landing_start_s:.1f} s, reason '{ch.reason}', "
                      f"timing ok {tm.ok}" + ("" if tm.ok else f" ({tm.reason})"))
