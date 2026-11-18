"""B10 gate self-check (review of B09, 2026-11-18): the analyser for the split chain at R_COMM 50, from flight 3's `uavsim`
manifest cut to N drones. Arithmetic, not a flight. Run from a checkout of the commit to check:
    python eval_results/b09_review_20261118/gate_check_b10.py eval_results/uavsim_conveyor2_20261118/b09_flight3_20261118T041357Z_manifest.json 19 20
"""
import json, math, sys, copy
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from cdawn.autonomy import formation as fm
from cdawn.autonomy.conveyor import schedule_from_scenario
from cdawn.config import load_params, load_scenario, parse_manifest
sc = load_scenario("uavsim_forest_500")
raw = json.load(open(sys.argv[1]))
for N in (int(a) for a in sys.argv[2:]):
    r = copy.deepcopy(raw); key = 'vehicles' if 'vehicles' in r else None
    r[key] = r[key][:N]
    man = parse_manifest(r, "<b10>")
    for rc in (50,):
        inp = fm.inputs_from_scenario(sc, man, rc, 20.0, 1200.0)
        ch = fm.design(inp); tm = fm.step_timing(ch, inp)
        s = schedule_from_scenario(sc, man, rc, 20.0, 1200.0)
        k = len(s.roster.sysids)
        sorties = [s.sortie_s(e) for e in range(1, 200) if s.launches_on(e)] if hasattr(s, 'launches_on') else []
        print(f"manifest {N} drones, R_COMM {rc}: feasible {ch.feasible} reason '{ch.reason}' split {ch.split}; slots {ch.n_slots} "
              f"(link {ch.n_link} at the ends), fleet_needed {ch.fleet_needed}, roster {k}")
        print(f"  covered {100*ch.covered_fraction:.1f} %, sweep {ch.sweep_mps:.2f} m/s, pass {ch.pass_s:.1f} s, period {ch.period_s:.2f} s, "
              f"takeoff {tm.takeoff_s:.2f} s, fill {tm.fill_period_s:.2f} s; step ok {tm.ok}")
        print(f"  planned: min pair at rest {ch.min_pair_m:.2f} m, in a step {ch.min_pair_step_m:.2f} m, max hop {ch.max_hop_m:.2f} m "
              f"(R_COMM {rc}), min pad {ch.min_pad_m:.2f} m, max slot speed {ch.max_slot_speed_mps:.2f} m/s, sortie {ch.sortie_s:.1f} s "
              f"(T_MAX 1200), landing budget {s.landing_budget} s, line end {s.line_end_s if hasattr(s,'line_end_s') else '?'}")
        fx = inp.fence; print(f"  inp.fence box x {fx[0]:.1f}..{fx[1]:.1f}, y {fx[2]:.1f}..{fx[3]:.1f}; return layer {inp.return_agl_m} m, search {inp.search_agl_m} m")
        # furthest east a slot reaches on the line over the sweep
        xs = []
        for i in range(201):
            w = ch.w_lo + (ch.w_hi - ch.w_lo) * i / 200
            for q in range(1, ch.n_slots + 1):
                xs.append(fm.slot_point(ch, w, q))
        print(f"  slots over a sweep: x {min(p[0] for p in xs):.1f}..{max(p[0] for p in xs):.1f}, y {min(p[1] for p in xs):.1f}..{max(p[1] for p in xs):.1f}")
        last = s.last_landing_s() if hasattr(s, 'last_landing_s') else None
        sor = [s.sortie_s(e) for e in range(1, 60)]
        print(f"  scheduled sorties (entries 1-59): max {max(sor):.1f} s; last landing {last}")
