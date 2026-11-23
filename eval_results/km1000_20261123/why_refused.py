"""Why the conveyor designer refuses the 1 km mirror (brief B13 step 2). Analyser output, not a simulation.

    python eval_results/km1000_20261123/why_refused.py [scenario] [--fleet N]

For R_COMM 50 and 100 at each relay spacing the scenario allows: the frame, the full line's slot count, and for
every gate/arm shape `formation._geometry` tries, the first check (`formation._check`) it fails, with the
fastest slot speed that shape would need. Then the same with the sweep confined to a strip and a fleet with no limit,
to separate what the geometry forbids from what the fleet forbids.
"""
import argparse, math, sys
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
from cdawn.autonomy import formation as fm
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

ap = argparse.ArgumentParser()
ap.add_argument("scenario", nargs="?", default="uavsim_forest_1000")
ap.add_argument("--fleet", type=int, default=24)
a = ap.parse_args()
sc = load_scenario(a.scenario)
ep = load_params()
man = parse_manifest(make_manifest(sc, build_world(sc, 1), a.fleet), "<twin>")

def slot_speed_of(ch, inp):  # noqa (kept for the reader: the measure _check uses)
    """`_check`'s slot-speed measure with the speed check itself skipped."""
    ws = np.array(fm._sweep_samples(ch))
    rest = fm._grid(ch, ws, np.array([0.0]))[:, 0]
    return float(np.linalg.norm(rest[1:] - rest[:-1], axis=-1).max()) / float(ws[1] - ws[0]) * fm.sweep_speed(ch, inp)

for r in (50.0, 100.0):
    # the whole area (no sweep band, 07 D220) at the scenario's own relay spacing: what `design` refused before D220
    base = replace(fm.inputs_from_scenario(sc, man, r, ep.r_safe_m, ep.t_max_battery_s, a.fleet), sweep_band=None,
                   spacing_fraction=sc.num("policy.relay_spacing_fraction"))
    for f in (base.spacing_fraction,) + tuple(base.spacing_fallback):
        inp = replace(base, spacing_fraction=f)
        axis, sign, u_near, width, gap, wmin, wmax = fm._frame(inp)
        lane = inp.footprint_across_m * (1 - inp.lane_overlap)
        print(f"\nR_COMM {r:g}  spacing {f:g} x R_COMM: hop {inp.hop_m:.1f} m, lane {lane:.1f} m, "
              f"R_SAFE+buffer {inp.min_sep_m:g} m, sweep {inp.search_speed_mps:g} m/s, v_max {inp.v_max_mps:g} m/s, "
              f"width {width:g} m, mast to near edge {gap:g} m")
        ch = fm._design_classic(inp)
        print(f"  design: feasible {ch.feasible}, reason: {ch.reason!r}, full line {ch.n_search_full} search slots")
        # every gate/arm candidate of the full line, with what it fails
        edge = lane / 2.0
        span = width - 2 * edge
        n_full = math.ceil(span / min(inp.hop_m, lane)) + 1
        g = fm._geometry(inp, n_full, n_full, span / (n_full - 1), edge)
        if isinstance(g, str):
            print(f"  _geometry(full line): {g}")
        else:
            tm = fm.step_timing(g, inp)
            print(f"  _geometry(full line): passes; fastest slot {g.max_slot_speed_mps:.2f} m/s at the {inp.search_speed_mps:g} m/s "
                  f"sweep (x{g.max_slot_speed_mps / inp.search_speed_mps:.2f}), limit v_max / {fm.SLIDE_MARGIN:g} = "
                  f"{inp.v_max_mps / fm.SLIDE_MARGIN:.2f} m/s; step timing: {tm.reason or 'ok'}; "
                  f"{g.n_link} link + {g.n_search} search = {g.n_slots} slots airborne (fleet {a.fleet})")
        # the arm's reach over the sweep, from the first gate tried
        b = fm.Chain(True, "", axis=axis, sign=sign, u_near=u_near, w_lo=wmin + inp.footprint_along_m / 2,
                     w_hi=wmax - inp.footprint_along_m / 2, search_u=(edge,))
        firsts = [fm._xy(b, edge, w) for w in fm._sweep_samples(b)]
        for gf in fm.GATE_FRACTIONS:
            ga = (inp.gcs_xy[0] + sign * gf * inp.hop_m, inp.gcs_xy[1])
            d = [math.dist(ga, p) for p in firsts]
            clear = min(math.dist(ga, p) for p in inp.pads_xy)
            print(f"    gate at {gf:g} hop ({ga[0]:.1f}, {ga[1]:.1f}), {clear:.1f} m from the nearest pad: arm reach "
                  f"{min(d):.1f} .. {max(d):.1f} m (x{max(d) / min(d):.1f}), {math.ceil(max(d) / inp.hop_m)}+ relays")
