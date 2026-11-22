"""B12 sizing (first written as B11, 07 D203) (the manifest has 19 vehicles, so every row flies 19), estimate: share of sites inside the conveyor plan's spatial reach under several evaluator settings.
B05's reach_layouts.py (eval_results/uavsim_b05_20261119/) with R_COMM, R_SAFE, T_MAX_BATTERY and the fleet looped.
Sites drawn with the organisers' own place_rois (pinned upstream clone, imported read-only; analysis only, nothing in
cdawn/autonomy reads it). Spatial reach only: timing is not modelled.
Usage (repo root): python reach_settings.py <upstream uavsim pkg parent> <manifest.json> [N]"""
import json, sys, random, collections, math
from pathlib import Path
sys.path.insert(0, str(Path.cwd())); sys.path.insert(0, sys.argv[1])
import types; [sys.modules.setdefault(m, types.ModuleType(m)) for m in ("jinja2", "jsonschema")]
from uavsim import world as uw
from cdawn.autonomy import formation as fm
from cdawn.config import load_scenario, parse_manifest
N = int(sys.argv[3]) if len(sys.argv) > 3 else 500
man0 = json.load(open(sys.argv[2])); sc = load_scenario("uavsim_forest_500"); roi = uw.load_roi("roi_forest")
rng = random.Random(20261122); seeds = [rng.randrange(2 ** 31) for _ in range(N)]
layouts = [[(p.marker_x, p.y + p.marker_offset_m * math.sin(p.yaw))
            for p in uw.place_rois(roi, uw.TargetSpec(roi_count=10, roi_seed=s, roi_staggered=True))] for s in seeds]
print(f"{N} layouts, seeds from random.Random(20261122); manifest {len(man0['vehicles'])} vehicles")
for rc, rs, tm, fleet in [(100, 20, 1200, 20), (75, 20, 1200, 20), (50, 20, 1200, 20), (60, 20, 1200, 20),
                          (50, 20, 900, 20), (50, 25, 1200, 20), (40, 20, 1200, 20)]:
    man = dict(man0); man["vehicles"] = man0["vehicles"][:fleet]
    inp = fm.inputs_from_scenario(sc, parse_manifest(man, "<b12>"), float(rc), float(rs), float(tm))
    try:
        ch = fm.design(inp)
    except Exception as e:
        print(f"R_COMM {rc} R_SAFE {rs} T_MAX {tm} fleet {len(man["vehicles"])}: no design ({type(e).__name__}: {e})"[:300]); continue
    half = inp.footprint_across_m / 2
    def inside(x, y):
        w = min(max(y, ch.w_lo), ch.w_hi)
        srch = [fm.slot_point(ch, w, q) for q in range(1, ch.n_slots + 1) if not fm.is_link(ch, w, q)]
        return bool(srch) and min(math.hypot(p[0] - x, p[1] - y) for p in srch) <= half
    hist = collections.Counter(sum(inside(*p) for p in L) for L in layouts)
    mean = sum(k * v for k, v in hist.items()) / N
    print(f"R_COMM {rc:3d} R_SAFE {rs} T_MAX {tm:4d} fleet {len(man["vehicles"])}: covered_fraction {ch.covered_fraction:.3f}, "
          f"sites in reach mean {mean:.2f} of 10, 10/10 in {hist[10] / N * 100:.1f} %, <=8 in "
          f"{sum(v for k, v in hist.items() if k <= 8) / N * 100:.1f} %")
