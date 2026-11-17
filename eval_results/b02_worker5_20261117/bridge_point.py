"""Brief B02 fifth session, step 3, option B: is there a waiting point that bridges the mast and the gate drone?

Among the points `formation.entry_point` accepts (clear of every pad, every slot at rest and every drone
during a step over a whole sweep, with clear paths in and on to the gate), those within R_COMM (3D, the
mast at `comms.gcs_antenna_m`, the entrant on the search layer) of the mast and of the gate drone at every
instant of its slide and at its next slot afterwards, over a whole sweep. Prints, per R_COMM, how many
there are and the one with the largest radio margin (R_COMM minus the longer of the two links).

    python eval_results/b02_worker5_20261117/bridge_point.py --rcomm 50 75 100
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rcomm", type=float, nargs="+", required=True)
    a = ap.parse_args()
    sc = load_scenario("uavsim_forest_500")
    ep = load_params()
    w = build_world(sc, 1)
    mast_z = sc.num("comms.gcs_antenna_m")
    for r in a.rcomm:
        man0 = parse_manifest(make_manifest(sc, w, len(w.pads)), "<b>")
        ch0 = fm.design(fm.inputs_from_scenario(sc, man0, r, ep.r_safe_m, ep.t_max_battery_s))
        fleet = min(ch0.fleet_needed, len(w.pads))
        man = parse_manifest(make_manifest(sc, w, fleet), "<b>")
        inp = fm.inputs_from_scenario(sc, man, r, ep.r_safe_m, ep.t_max_battery_s)
        ch = fm.design(inp)
        tm = fm.step_timing(ch, inp)
        sep = inp.min_sep_m + fm.ENTRY_MARGIN_M
        ws = np.array(fm._sweep_samples(ch))
        fr = np.arange(fm.STEP_SAMPLES + 1) / fm.STEP_SAMPLES
        grid = fm._grid(ch, ws, fr)                                       # (W, F, n, 2)
        every = np.concatenate([grid[:, 0].reshape(-1, 2), grid[:, 1:, :ch.n_slots - 1].reshape(-1, 2)])
        beyond = grid[:, 0, 1:].reshape(-1, 2)
        gate_track = np.concatenate([grid[:, :, 0].reshape(-1, 2), grid[:, 0, 1].reshape(-1, 2)])
        pads = np.array(inp.pads_xy)
        gate = np.array(ch.gate_xy)
        mast = np.array(inp.gcs_xy)
        dz = inp.search_agl_m - mast_z
        xs = np.arange(mast[0] - r, mast[0] + r + 1e-9, fm.ENTRY_GRID_M)
        ys = np.arange(mast[1] - r, mast[1] + r + 1e-9, fm.ENTRY_GRID_M)
        cand = np.stack(np.meshgrid(xs, ys), axis=-1).reshape(-1, 2)
        x0, x1, y0, y1 = inp.fence
        cand = cand[(cand[:, 0] >= x0) & (cand[:, 0] <= x1) & (cand[:, 1] >= y0) & (cand[:, 1] <= y1)]
        d_mast = np.sqrt(np.linalg.norm(cand - mast, axis=-1) ** 2 + dz * dz)
        cand, d_mast = cand[d_mast <= r], d_mast[d_mast <= r]
        ok = np.linalg.norm(cand[:, None] - pads[None], axis=-1).min(-1) >= sep
        ok &= np.linalg.norm(cand[:, None] - every[None], axis=-1).min(-1) >= sep
        d_gate = np.linalg.norm(cand[:, None] - gate_track[None], axis=-1).max(-1)
        n_clear = int(ok.sum())
        if n_clear:
            i_b = np.flatnonzero(ok)[np.argmin(d_gate[ok])]
            print(f"   closest to bridging: {tuple(cand[i_b])}, to mast {d_mast[i_b]:.1f} m, farthest gate-drone sample {d_gate[i_b]:.1f} m")
        ok &= d_gate <= r
        good = []
        for i in np.flatnonzero(ok):
            p = cand[i]
            if fm._clear_of(pads, p[None, :], gate).min() < sep:
                continue
            if fm._clear_of(beyond, p[None, :], gate).min() < sep:
                continue
            if fm._clear_of(every, pads, p).min() < sep:
                continue
            good.append((r - max(d_mast[i], d_gate[i]), tuple(p), d_mast[i], d_gate[i]))
        good.sort(reverse=True)
        print(f"R_COMM {r:g}: fleet {fleet}, {ch.n_slots} slots, gate {tuple(round(x, 1) for x in ch.gate_xy)}, "
              f"today's waiting point {tm.entry_xy}, {math.dist(tm.entry_xy, inp.gcs_xy):.1f} m from the mast")
        print(f"   in the mast's range and clear of pads and slots: {n_clear}; also in range of the gate drone "
              f"all the slide with clear paths: {len(good)}")
        for g in good[:3]:
            print(f"   margin {g[0]:5.1f} m at {g[1]}: to mast {g[2]:.1f} m, farthest gate-drone sample {g[3]:.1f} m, "
                  f"to the gate {math.dist(g[1], ch.gate_xy):.1f} m")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
