"""B05 step 0, estimate: how often is every site inside the split chain's reach at R_COMM 50? Draws site layouts with the
organisers' own placement code (uavsim/world.py place_rois, imported read-only from the pinned upstream clone; analysis
only, nothing in cdawn/autonomy reads it) for N random seeds, and applies reach_gt.py's rule (nearest search slot at the
site's row within half the footprint across). Checks itself first: the two flown seeds must reproduce their
ground_truth.json plates. Spatial reach only: whether the line passes the row after the site appears is not modelled.
Usage (repo root): python reach_layouts.py <upstream uavsim pkg parent> <manifest.json> <gt1.json> [<gt2.json> ...]"""
import json, sys, random, collections
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, sys.argv[1])
import types; [sys.modules.setdefault(m, types.ModuleType(m)) for m in ("jinja2", "jsonschema")]  # SDF rendering and schema checks only, not used by place_rois
from uavsim import world as uw
from cdawn.autonomy import formation as fm
from cdawn.config import load_scenario, parse_manifest
man = json.load(open(sys.argv[2])); man["vehicles"] = man["vehicles"][:19]
inp = fm.inputs_from_scenario(load_scenario("uavsim_forest_500"), parse_manifest(man, "<b05>"), 50.0, 20.0, 1200.0)
ch = fm.design(inp); half = inp.footprint_across_m / 2
roi = uw.load_roi("roi_forest")

def plates(seed):
    return [(round(p.marker_x, 2), round(p.y + p.marker_offset_m * __import__("math").sin(p.yaw), 2))
            for p in uw.place_rois(roi, uw.TargetSpec(roi_count=10, roi_seed=seed, roi_staggered=True))]

def inside(x, y):
    w = min(max(y, ch.w_lo), ch.w_hi)
    srch = [fm.slot_point(ch, w, q) for q in range(1, ch.n_slots + 1) if not fm.is_link(ch, w, q)]
    return min(((p[0] - x) ** 2 + (p[1] - y) ** 2) ** 0.5 for p in srch) <= half

for g in sys.argv[3:]:
    gt = json.load(open(g)); want = [tuple(r["marker"]["enu"]) for r in gt["rois"]]
    got = plates(gt["roi_seed"])
    err = max(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(got, want))
    print(f"self-check seed {gt['roi_seed']}: plates reproduced to {err:.2f} m; inside {sum(inside(*p) for p in got)} of 10")
rng = random.Random(20261119); N = 2000
hist = collections.Counter(sum(inside(*p) for p in plates(rng.randrange(2 ** 31))) for _ in range(N))
mean = sum(k * v for k, v in hist.items()) / N
print(f"{N} layouts (seeds from random.Random(20261119)): sites inside the plan's reach, mean {mean:.2f} of 10")
for k in sorted(hist, reverse=True):
    print(f"  {k:2d} of 10: {hist[k] / N * 100:5.1f} %")
