"""Does the split chain's line reach flight 3's four missed sites? For each site: the line's slot x-extent at the sweep
position w = the site's y (the sweep runs along y at R_COMM 50 if axis 0), and the search slots' x there. Arithmetic."""
import json, sys, copy
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from cdawn.autonomy import formation as fm
from cdawn.config import load_scenario, parse_manifest
sc = load_scenario("uavsim_forest_500")
raw = json.load(open(sys.argv[1])); raw["vehicles"] = raw["vehicles"][:19]
inp = fm.inputs_from_scenario(sc, parse_manifest(raw, "<b10>"), 50.0, 20.0, 1200.0); ch = fm.design(inp)
print(f"axis {ch.axis}, sweep w {ch.w_lo:.1f}..{ch.w_hi:.1f}, footprint across {inp.footprint_across_m:.1f} m along {inp.footprint_along_m:.1f} m, split {ch.split}")
for mk, (x, y) in {0: (212.74, 51.39), 1: (218.58, -25.57), 6: (188.03, 204.55), 9: (150.54, 122.0)}.items():
    w = min(max(y, ch.w_lo), ch.w_hi)
    pts = [(q, fm.slot_point(ch, w, q), fm.is_link(ch, w, q)) for q in range(1, ch.n_slots + 1)]
    srch = [p for q, p, l in pts if not l]
    xmax = max(p[0] for p in srch)
    near = min(abs(p[0] - x) + abs(p[1] - y) for p in srch)
    print(f"marker {mk} plate ({x}, {y}): at w {w:.1f} search slots {len(srch)}, x {min(p[0] for p in srch):.1f}..{xmax:.1f}; "
          f"nearest search slot |dx|+|dy| {near:.1f} m -> {'inside' if x <= xmax + inp.footprint_across_m / 2 else 'BEYOND'} the line's x-reach")
