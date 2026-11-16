"""Fourth review of brief B02, self-check (07 D101): are the gates the review wrote reachable, and do
they contradict each other? Arithmetic from the analyser, not a flight.

    python eval_results/b02_review4_20261117/gate_check.py
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

sc = load_scenario("uavsim_forest_500")
ep = load_params()
w = build_world(sc, 1)
man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<gate_check>")
dur = sc.num("mission.duration_s")
win = sc.get("sites.timing")["window_s"][1]
lb = sc.num("apron.landing_budget_s")
print(f"mission.duration_s {dur:.0f}, last site appears at {win:.0f} s, apron.landing_budget_s {lb:.0f}")
print("\n1. The end rule against W3.4: unwinding the whole chain, one landing per landing budget")
for r in (50, 75, 100):
    inp = fm.inputs_from_scenario(sc, man, r, ep.r_safe_m, ep.t_max_battery_s)
    ch = fm.design(inp)
    tm = fm.step_timing(ch, inp)
    far = max(math.dist(p, fm.slot_point(ch, wv, ch.n_slots)) for p in inp.pads_xy for wv in (ch.w_lo, ch.w_hi))
    home = fm.leg_time(far, inp.v_max_mps, inp.a_max_mps2) + tm.climb_s
    for per, lab in ((lb, "the budget"), (37.0, "the slowest landing B03 measured")):
        unw = home + ch.n_slots * per
        print(f"   R_COMM {r}: {ch.n_slots} slots, {unw:.0f} s at {per:.0f} s a landing ({lab}): "
              f"must start by {dur - unw:.0f} s; the chain must be whole at {win:.0f} s -> "
              f"{'fits' if dur - unw >= win else f'short by {win - (dur - unw):.0f} s'}")
print("\n2. The schedule after endurance_drop (T_MAX_BATTERY 900 s)")
for r in (50, 75, 100):
    inp = fm.inputs_from_scenario(sc, man, r, ep.r_safe_m, 900.0)
    ch = fm.design(inp)
    tm = fm.step_timing(ch, inp)
    print(f"   R_COMM {r}: design feasible {ch.feasible}, {ch.n_slots} slots, covered {100 * ch.covered_fraction:.1f} %, "
          f"period {ch.period_s:.1f} s; step_timing ok {tm.ok}{': ' + tm.reason if not tm.ok else ''}")
print("\n3. Part 1 baseline, appearance -> detection at R_COMM 100 (eval_results/w33cal_20261116/runs.jsonl)")
for line in open(ROOT / "eval_results" / "w33cal_20261116" / "runs.jsonl", encoding="utf-8"):
    x = json.loads(line)
    if x["profile"] == "baseline" and x["job"].get("params", {}).get("R_COMM") == 100 and x["job"]["seed"] in (1, 2, 3):
        m = x["metrics"]
        print(f"   seed {x['job']['seed']}: {m['spawn_to_detect_mean_s']} s over the {m['sites_found']} of {m['sites_spawned']} found")
