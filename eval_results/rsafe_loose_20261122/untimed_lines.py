"""07 D200, issue 2: lines that `design` accepts but whose step cannot be timed (`step_timing` not ok), which New run
accepted before (it checked `design` only) and the run then refused. Grid: R_COMM 50/75/100, R_SAFE 20-32 m, T_MAX 6-20
min, fleet 6/9/12/all, `uavsim_forest_500`, seed 1's manifest. Prints one line per such case and a count. Twin code.
    python eval_results/rsafe_loose_20261122/untimed_lines.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

sc = load_scenario("uavsim_forest_500")
w = build_world(sc, 1)
man = parse_manifest(make_manifest(sc, w, len(w.pads)), "x")
n = k = 0
for rc in (50, 75, 100):
    for rs in (20, 22, 24, 26, 27, 28, 30, 32):
        for tm in (6, 8, 9, 10, 12, 15, 20):
            for fl in (None, 6, 9, 12):
                inp = fm.inputs_from_scenario(sc, man, float(rc), float(rs), tm * 60.0, fl)
                ch = fm.design(inp)
                n += 1
                if ch.feasible and not fm.flies(inp):
                    k += 1
                    print(rc, rs, tm, fl, inp.spacing_fraction, fm.step_timing(ch, inp).reason, flush=True)
print(f"{n} cases; designed but not timed: {k}")
