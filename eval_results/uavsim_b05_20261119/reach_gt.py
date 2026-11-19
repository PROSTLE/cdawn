"""B05 step 0: is each site inside the split chain's reach at its row? Pattern: eval_results/b09_review_20261118/reach.py,
but the markers are read from the flight's ground_truth.json (after the run, S17) and the chain from its manifest.
Usage: python reach_gt.py <ground_truth.json> <manifest.json> [fleet] [r_comm] [r_safe] [t_max_s]. Arithmetic on the plan."""
import json, sys
from pathlib import Path
ROOT = Path.cwd(); sys.path.insert(0, str(ROOT))
from cdawn.autonomy import formation as fm
from cdawn.config import load_scenario, parse_manifest
gt, man = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
fleet = int(sys.argv[3]) if len(sys.argv) > 3 else len(man["vehicles"])
rc, rs, tm = (float(x) for x in (sys.argv[4:7] if len(sys.argv) > 6 else (50, 20, 1200)))
man["vehicles"] = man["vehicles"][:fleet]
sc = load_scenario("uavsim_forest_500")
inp = fm.inputs_from_scenario(sc, parse_manifest(man, "<b05>"), rc, rs, tm); ch = fm.design(inp)
half = inp.footprint_across_m / 2
print(f"roi_seed {gt['roi_seed']}; fleet {fleet}, R_COMM {rc}: axis {ch.axis}, sweep w {ch.w_lo:.1f}..{ch.w_hi:.1f}, "
      f"{ch.n_slots} slots, split {ch.split}, footprint across {inp.footprint_across_m:.1f} m")
inside = 0
for r in gt["rois"]:
    m = r["marker"]; x, y = m["enu"]
    w = min(max(y, ch.w_lo), ch.w_hi)   # as reach.py: at R_COMM 50 the sweep runs along y (axis 0, printed above)
    pts = [(q, fm.slot_point(ch, w, q), fm.is_link(ch, w, q)) for q in range(1, ch.n_slots + 1)]
    srch = [p for q, p, l in pts if not l]
    near = min(((p[0] - x) ** 2 + (p[1] - y) ** 2) ** 0.5 for p in srch)
    ok = near <= half
    inside += ok
    print(f"marker {m['aruco_id']} ({x:7.2f}, {y:7.2f}) appear {r['appear_s']:6.1f} s: at w {w:7.1f} {len(srch)} search slots, "
          f"x {min(p[0] for p in srch):6.1f}..{max(p[0] for p in srch):6.1f}; nearest search slot {near:5.1f} m -> "
          f"{'inside' if ok else 'BEYOND'} a half footprint ({half:.1f} m)")
print(f"inside the plan's reach: {inside} of {len(gt['rois'])}")
