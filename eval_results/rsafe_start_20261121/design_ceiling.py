"""07 D199: which start-of-run R_SAFE each R_COMM accepts, from the line design alone (no flight), on the tree this file
is run from (`python <tree>/eval_results/rsafe_start_20261121/design_ceiling.py`, or with a tree as first argument).
`uavsim_forest_500`, T_MAX_BATTERY from params.yaml, the manifest of seed 1 (the seed moves only the markers: pads and mast
are the same for every seed). Columns: the relay spacing the line uses (fraction of R_COMM), whether a line flies
(`design` feasible and its step timing ok), the reason or what limits it, slots, link relays, search slots, split chain,
share of the width covered, fleet the analyser asks for. Twin code, not a flight."""
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

sc = load_scenario("uavsim_forest_500")
ep = load_params()
w = build_world(sc, 1)
man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<ceiling>")
print("| R_COMM | R_SAFE | spacing | flies | reason / limit | slots | link | search | split | covered | fleet_needed |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for rc in (50, 75, 100):
    for rs in (20, 21, 22, 23, 24, 25, 26, 27, 28, 30):
        inp = fm.inputs_from_scenario(sc, man, float(rc), float(rs), ep.t_max_battery_s)
        ch = fm.design(inp)
        ok = ch.feasible and fm.step_timing(ch, inp).ok
        print(f"| {rc} | {rs} | {inp.spacing_fraction:g} | {'yes' if ok else 'NO'} | {ch.reason} | {ch.n_slots} | "
              f"{ch.n_link} | {ch.n_search} | {ch.split} | {ch.covered_fraction:.3f} | {ch.fleet_needed} |", flush=True)
