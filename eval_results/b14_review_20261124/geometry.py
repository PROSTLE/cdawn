"""B14 review: the chosen pivot lines' geometry, checked by sampling slot positions (analyser; twin-free).

The project code is used only to build the two chosen lines from their shape keys (as chosen_checks.py does) and to
read slot positions (`pivot.points`). Every check below is computed here by finite differences, not read from the
Chain's own fields:
  1. no slot moves faster than the tip along the sweep (|d slot / d w| <= 1; w is the tip's path length);
  2. the tip and every slot stay inside the mission area (the tip at least a half lane inside);
  3. a slide, flown as the schedule flies it (q = i + smoothstep(tau / slide_s) while the tip moves at the search
     speed), peaks at no more than v_max / SLIDE_MARGIN, at every start position of the sweep, for every slot;
  4. closest pair at rest and during a slide (slots i -> i + 1 together) over the whole sweep, against R_SAFE + buffer.
"""
import math, sys
from dataclasses import replace
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm, pivot as pv
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

sc = load_scenario("uavsim_forest_1000"); ep = load_params()
man = parse_manifest(make_manifest(sc, build_world(sc, 1), 24), "<b14 review>")
for r, key in ((50.0, (0, 0, 0, 1.0)), (100.0, (0, 0, 0, 0.7))):
    inp = replace(fm.inputs_from_scenario(sc, man, r, ep.r_safe_m, ep.t_max_battery_s, 24), spacing_fraction=0.95, pivot=key)
    ch = fm.design(inp); tm = fm.step_timing(ch, inp)
    n = ch.n_slots
    ws = np.linspace(ch.w_lo, ch.w_hi, 20001)
    qs = np.arange(1, n + 1, dtype=float)
    P = pv.points(ch, ws, pv.chain_dist(ch, qs))                           # (W, n, 2)
    dw = ws[1] - ws[0]
    speed_ratio = np.linalg.norm(np.diff(P, axis=0), axis=-1) / dw          # slot speed / tip speed
    x0, x1, y0, y1 = inp.extent
    lane = inp.footprint_across_m * (1.0 - inp.lane_overlap)
    tip = P[:, -1]
    tip_in = np.minimum.reduce([tip[:, 0] - x0, x1 - tip[:, 0], tip[:, 1] - y0, y1 - tip[:, 1]]).min()
    ray = P[:, ch.n_link:]
    ray_in = np.minimum.reduce([ray[..., 0] - x0, x1 - ray[..., 0], ray[..., 1] - y0, y1 - ray[..., 1]]).min()
    # pairs at rest
    d = np.linalg.norm(P[:, :, None, :] - P[:, None, :, :], axis=-1)
    iu = np.triu_indices(n, 1)
    rest_min = d[:, iu[0], iu[1]].min()
    # slides flown on the clock: tip at the search speed, every slot but the last sliding together
    v = inp.search_speed_mps
    slide = tm.slide_s
    taus = np.linspace(0.0, slide, 401)
    fr = 3 * (taus / slide) ** 2 - 2 * (taus / slide) ** 3
    peak, step_min = 0.0, math.inf
    for w0 in np.linspace(ch.w_lo, ch.w_hi - v * slide, 300):
        wt = w0 + v * taus
        q = qs[None, :n - 1] + fr[:, None]                                    # (T, n-1)
        cd = pv.chain_dist(ch, q)
        pts = np.stack([pv.points(ch, np.array([wt[k]]), cd[k])[0] for k in range(len(taus))])   # (T, n-1, 2)
        vel = np.linalg.norm(np.diff(pts, axis=0), axis=-1) / (taus[1] - taus[0])
        peak = max(peak, float(vel.max()))
        dd = np.linalg.norm(pts[:, :, None, :] - pts[:, None, :, :], axis=-1)
        ju = np.triu_indices(n - 1, 1)
        step_min = min(step_min, float(dd[:, ju[0], ju[1]].min()))
    lim = inp.v_max_mps / fm.SLIDE_MARGIN
    print(f"R_COMM {r:g}: slots {ch.n_link}+{ch.n_search}, ray {ch.pivot_ray_m:.1f} m, half-angle "
          f"{math.degrees(ch.pivot_theta):.1f} deg, slide {slide:.1f} s, search speed {v:g} m/s")
    print(f"  1. fastest slot / tip speed along the sweep: {speed_ratio.max():.4f} (slot {int(speed_ratio.max(axis=0).argmax()) + 1}); "
          f"tip's own {speed_ratio[:, -1].max():.4f}  -> {'PASS' if speed_ratio.max() <= 1.0 + 1e-3 else 'FAIL'}")
    print(f"  2. tip inside the area by at least {tip_in:.2f} m (half lane {lane / 2:.2f}); every ray slot by {ray_in:.2f} m "
          f"-> {'PASS' if tip_in >= lane / 2 - 0.05 and ray_in >= 0 else 'FAIL'}")
    print(f"  3. simulated slide peak {peak:.3f} m/s against the limit {lim:.3f} (formation's bound {tm.max_slide_speed_mps:.3f}) "
          f"-> {'PASS' if peak <= lim + 1e-3 else 'FAIL'}")
    print(f"  4. closest pair at rest {rest_min:.2f} m, during a slide {step_min:.2f} m (R_SAFE + buffer {inp.min_sep_m:g}) "
          f"-> {'PASS' if min(rest_min, step_min) >= inp.min_sep_m else 'FAIL'}", flush=True)
