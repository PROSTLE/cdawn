"""Brief B14: a relay line that pivots about a point near the GCS (a radar sweep, a centre-pivot sprinkler). Pure functions.

The chain (slot 1 first):

    slot 1              the gate relay, fixed, at most one radio spacing from the mast and clear of every pad (as today)
    slots 2 .. m        the stem: fixed relays on the straight gate -> pivot (none when the pivot is the gate)
    slots m+1 .. N      the ray: from the pivot outward, one spacing apart, turning about the pivot

The ray turns between the angles -theta_max and +theta_max about the direction that points from the GCS into the area
(`formation._frame`'s u). Its far end (the tip) follows a circle of the ray's full length, cut where it would leave the
area (less one camera lane, so its footprint just reaches the edge): there the whole ray shortens, every ray slot at
the same fraction of its full distance from the pivot. So every ray slot is the tip's position scaled about the pivot
(a homothety): it moves at that fraction of the tip's speed, in the tip's direction, and two ray slots keep their
distance times that fraction. The cut circle is rounded (`ROUND_P`, a soft minimum of the circle and the four edge
distances, never above either) so the tip's path has no corner; the analyser reports its largest acceleration.

The sweep coordinate `w` is the tip's path length from the centre direction (w = 0 straight into the area), so the
existing sweep (`formation.sweep_w`: the search speed between the limits, slowing to rest at each end) moves the tip
at the search speed and every other slot slower. Rotation steps are today's: the drone in the last slot (the tip)
climbs to the return layer and flies home, every other drone slides one slot outward, a new drone enters slot 1.

`formation` builds and checks it as any chain (`_check`: pairs at rest and during a step over a whole sweep, hops,
pads, geofence, slot speed; `step_timing`, `_sizing`: step, apron, battery, fleet); this module only says where the
slots are and how much of the area their cameras pass over. No world value lives here (docs/04): the area, the mast,
the pads, the footprint and every speed come from `formation.ChainInputs`.
"""
from __future__ import annotations

import functools
import math

import numpy as np

TABLE_N = 2001            # samples of the tip's path over the sweep (a resolution)
ROUND_P = (24.0, 16.0, 12.0, 8.0, 6.0)   # soft-minimum exponents tried, sharpest first (a shape choice: the first whose
#                                          tip path stays inside the acceleration limit is taken)
THETA_FRACTIONS = (1.0, 0.9, 0.8, 0.75, 0.7, 0.65, 0.6, 0.5)   # sweep half-angles tried, as fractions of the largest
#                                          useful one (where the tip reaches the area's corner); a search grid
COVER_CELL_M = 5.0        # raster cell of the coverage estimate (a resolution)


def exit_dists(px: float, py: float, box, th: np.ndarray) -> np.ndarray:
    """(len(th), 4): distance from (px, py) along each direction `th` to each edge of `box` (x0, x1, y0, y1) through
    which the ray leaves the box's slab on that side; inf where the edge is not an exit (moving away from it, or the
    point lies outside it: the ray enters there)."""
    x0, x1, y0, y1 = box
    dx, dy = np.cos(th), np.sin(th)
    out = np.full((len(th), 4), np.inf)
    with np.errstate(divide="ignore", invalid="ignore"):
        for k, (edge, comp, inside, sgn) in enumerate(((x1, dx, px < x1, 1.0), (x0, dx, px > x0, -1.0),
                                                        (y1, dy, py < y1, 1.0), (y0, dy, py > y0, -1.0))):
            if not inside:
                continue
            p = px if k < 2 else py
            t = (edge - p) / comp
            ok = (sgn * comp > 1e-12)
            out[:, k] = np.where(ok, t, np.inf)
    return out


def corner_theta(px: float, py: float, box, dir_rad: float) -> float:
    """The largest half-angle about `dir_rad` at which a ray from (px, py) still meets `box`: the angle of the box's
    corner on the near side (symmetric boxes; the smaller of the two sides otherwise). pi/2 if the point is inside."""
    x0, x1, y0, y1 = box
    if x0 <= px <= x1 and y0 <= py <= y1:
        return math.pi / 2.0
    # the ray meets the box between the widest corner on each side of the centre direction
    angs = []
    for cx in (x0, x1):
        for cy in (y0, y1):
            a = math.atan2(cy - py, cx - px) - dir_rad
            angs.append((a + math.pi) % (2.0 * math.pi) - math.pi)
    pos = max(a for a in angs if a > 0.0) if any(a > 0.0 for a in angs) else 0.0
    neg = -min(a for a in angs if a < 0.0) if any(a < 0.0 for a in angs) else 0.0
    return min(pos, neg)


@functools.lru_cache(maxsize=256)
def table(px: float, py: float, dir_rad: float, ray_m: float, box: tuple, theta_max: float, p: float):
    """The tip's path: (w, theta, rho) arrays over the sweep, w the path length from theta = 0, theta about `dir_rad`,
    rho the ray's length from the pivot."""
    th = np.linspace(-theta_max, theta_max, TABLE_N)
    ex = exit_dists(px, py, box, th + dir_rad)
    rho = (ray_m ** -p + np.sum(np.where(np.isfinite(ex), np.maximum(ex, 1e-9) ** -p, 0.0), axis=-1)) ** (-1.0 / p)
    tip = np.stack((px + rho * np.cos(th + dir_rad), py + rho * np.sin(th + dir_rad)), axis=-1)
    seg = np.linalg.norm(np.diff(tip, axis=0), axis=-1)
    w = np.concatenate(([0.0], np.cumsum(seg)))
    w -= np.interp(0.0, th, w)
    th.setflags(write=False), rho.setflags(write=False), w.setflags(write=False)
    return w, th, rho


def tip_accel(px, py, dir_rad, ray_m, box, theta_max, p, v_mps: float) -> float:
    """Largest acceleration of the tip moving along its path at `v_mps` (curvature x v^2), m/s^2."""
    w, th, rho = table(px, py, dir_rad, ray_m, box, theta_max, p)
    tip = np.stack((px + rho * np.cos(th + dir_rad), py + rho * np.sin(th + dir_rad)), axis=-1)
    ws = np.linspace(w[0], w[-1], 4001)
    pts = np.stack((np.interp(ws, w, tip[:, 0]), np.interp(ws, w, tip[:, 1])), axis=-1)
    h = ws[1] - ws[0]
    d2 = (pts[2:] - 2.0 * pts[1:-1] + pts[:-2]) / (h * h)
    return float(np.linalg.norm(d2, axis=-1).max()) * v_mps * v_mps


def ray_r(ch, c: np.ndarray, rho: np.ndarray) -> np.ndarray:
    """Distance from the pivot of the ray point at chain distance `c` when the tip is `rho` from the pivot: the first
    `pivot_fix_m` of the ray never shortens; beyond it the ray shortens uniformly to the tip. Each point's radial and
    tangential speeds are then no more than the tip's."""
    d = np.maximum(c - ch.pivot_stem_m, 0.0)
    f = ch.pivot_fix_m
    long_ = ch.pivot_ray_m - f
    k = (rho - f) / long_ if long_ > 0.0 else np.ones_like(rho)
    return np.where(d <= f, d, f + (d - f) * k)


def points(ch, ws: np.ndarray, cs: np.ndarray) -> np.ndarray:
    """(len(ws), *cs.shape, 2): world points at chain distances `cs` (metres from the gate along gate -> stem -> ray)
    with the tip at path length `ws`."""
    w_t, th_t, rho_t = table(*ch.pivot_xy, ch.pivot_dir, ch.pivot_ray_m, ch.pivot_box, ch.pivot_theta, ch.pivot_p)
    th = np.interp(ws, w_t, th_t) + ch.pivot_dir
    rho = np.interp(ws, w_t, rho_t)                                         # (W,)
    gx, gy = ch.gate_xy
    px, py = ch.pivot_xy
    stem = ch.pivot_stem_m
    c = np.broadcast_to(cs, (len(ws),) + np.shape(cs))
    ext = (len(ws),) + (1,) * np.ndim(cs)
    k = np.clip(c / stem, 0.0, 1.0) if stem > 0.0 else np.ones_like(c)
    sx, sy = gx + k * (px - gx), gy + k * (py - gy)
    r = ray_r(ch, c, rho.reshape(ext))
    rx = px + r * np.cos(th).reshape(ext)
    ry = py + r * np.sin(th).reshape(ext)
    on_ray = c > stem
    return np.stack((np.where(on_ray, rx, sx), np.where(on_ray, ry, sy)), axis=-1)


def chain_dist(ch, qs: np.ndarray) -> np.ndarray:
    """Chain distance from the gate at slot coordinates `qs` (1 = slot 1; fractions in between), clamped to the chain."""
    c = np.array(ch.pivot_c, float)
    q = np.clip(np.asarray(qs, float), 1.0, len(c))
    return np.interp(q, np.arange(1, len(c) + 1), c)


def grid(ch, ws: np.ndarray, fracs: np.ndarray) -> np.ndarray:
    """`formation._grid` for a pivot chain: (W, F, n, 2), the drone from slot i at slot coordinate i + f, the last one
    where it is (it climbs)."""
    n = ch.n_slots
    moving = (np.arange(n) < n - 1).astype(float)
    q = np.arange(1, n + 1)[None, :] + fracs[:, None] * moving[None, :]      # (F, n)
    return points(ch, np.asarray(ws, float), chain_dist(ch, q))


def covered_xy(ch, inp, X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    """Whether a camera footprint passes over each ground point (X, Y) in one full sweep. A point at polar (r, a) about
    the pivot is passed over if a is inside the sweep and r lies within half the across-track footprint of a ray
    slot's distance from the pivot there (the drones move tangentially, so across track is radial: `twin.sensors`
    turns the footprint with the velocity). The stem and the gate are left out (fixed, mostly over open ground): the
    figure is not optimistic."""
    px, py = ch.pivot_xy
    a = np.arctan2(Y - py, X - px) - ch.pivot_dir
    a = (a + math.pi) % (2.0 * math.pi) - math.pi
    r = np.hypot(X - px, Y - py)
    _w, th_t, rho_t = table(px, py, ch.pivot_dir, ch.pivot_ray_m, ch.pivot_box, ch.pivot_theta, ch.pivot_p)
    rho = np.interp(a, th_t, rho_t)
    half = inp.footprint_across_m / 2.0
    cov = np.zeros(np.shape(r), bool)
    for c in ch.pivot_c:
        if c <= ch.pivot_stem_m + 1e-9:
            continue
        cov |= np.abs(r - ray_r(ch, np.array(c), rho)) <= half
    return cov & (np.abs(a) <= ch.pivot_theta + 1e-12)


def coverage(ch, inp, cell_m: float = COVER_CELL_M) -> tuple[float, np.ndarray, tuple]:
    """Share of the area under `covered_xy` on a raster of `cell_m`, the raster (iy, ix) and its cell centres."""
    x0, x1, y0, y1 = inp.extent
    xs = np.arange(x0 + cell_m / 2.0, x1, cell_m)
    ys = np.arange(y0 + cell_m / 2.0, y1, cell_m)
    X, Y = np.meshgrid(xs, ys)
    cov = covered_xy(ch, inp, X, Y)
    return float(cov.mean()), cov, (xs, ys)


def under_footprint(ch, inp, w: float, x: float, y: float) -> bool:
    """Whether (x, y) lies inside a ray slot's camera footprint with the tip at `w`: within half the footprint along
    track (tangential) and across it (radial). The GCS's sweep-turn test (07 D154) for a pivot line."""
    from . import formation as fm
    px, py = ch.pivot_xy
    ha, hc = inp.footprint_along_m / 2.0, inp.footprint_across_m / 2.0
    for sx, sy in fm.slots_at(ch, w)[ch.n_link:]:
        th = math.atan2(sy - py, sx - px)
        dx, dy = x - sx, y - sy
        if abs(dx * math.cos(th) + dy * math.sin(th)) <= hc and abs(-dx * math.sin(th) + dy * math.cos(th)) <= ha:
            return True
    return False


# ------------------------------------------------------------------ design
PIVOT_STEMS = (0.0, 1.0)  # pivot positions the analyser tries: at the gate (0), or on the area's near edge (1) with fixed
#                           relays between
SPACINGS = ("lane", "hop")   # ray spacings the analyser tries: min(hop, camera lane) (no gap between the rings), or the
#                           radio spacing (rings with gaps between them where the hop is longer than the lane)
# What `fit` (the designer) tries: the pivot at the gate, gapless and gapped rays. In the analyser's table on the 1 km
# mirror (eval_results/b14_20261124/analyser/) a stem to the near edge covered more only at R_COMM 50 and spacing 0.8
# (0.392 against 0.319: there the gate stands too near the pads for wide angles), where a wider spacing covers more
# anyway (0.502 at 0.95); elsewhere it spends slots on relays over open ground. A gapped ray (decision B14-2, after the
# B14 review) exists only where the radio spacing is longer than the camera lane (R_COMM 100 on 1 km: hop 95 m, lane
# 53 m); it leaves rings unseen inside the swept area but needs fewer drones (fleet 14 against 22), so more spares fly
# the outer search: twin, R_COMM 100, seeds 1-5, sites 9.80 / 9.80 against the gapless line's 8.40 / 7.80
# (eval_results/b14_20261124/twin_gap_3c8aabf/). The designer still takes the shape that covers most of the area
DESIGN_STEMS = (0.0,)
DESIGN_THETAS = (1.0, 0.9, 0.8, 0.7, 0.6)   # the designer's half-angle grid (start-up time: each costs seconds)
DESIGN_SPACINGS = ("lane", "hop")


def _frame_dir(inp) -> tuple[float, float]:
    """(direction from the GCS into the area, distance from the GCS to the near edge along it)."""
    from . import formation as fm
    axis, sign, _u, _width, gap, _a, _b = fm._frame(inp)
    return (0.0 if sign > 0 else math.pi) if axis == 0 else (math.pi / 2.0 if sign > 0 else -math.pi / 2.0), gap


def shapes(inp, stems=PIVOT_STEMS, kinds=SPACINGS):
    """Every pivot chain geometry of these stems and spacing kinds, unsized: (key, info), the key ordering ties. The key
    indexes PIVOT_STEMS and SPACINGS whatever subset is asked for, so it means the same shape everywhere."""
    from dataclasses import replace
    from . import formation as fm
    hop, sep = inp.hop_m, inp.min_sep_m
    lane = inp.footprint_across_m * (1.0 - inp.lane_overlap)
    d, gap = _frame_dir(inp)
    ux, uy = math.cos(d), math.sin(d)
    x0, x1, y0, y1 = inp.extent
    m = lane / 2.0                                              # the tip's footprint just reaches the edge
    box = (x0 + m, x1 - m, y0 + m, y1 - m)
    v = inp.search_speed_mps
    out = []
    for gi, gf in enumerate(fm.GATE_FRACTIONS):
        ga = (inp.gcs_xy[0] + gf * hop * ux, inp.gcs_xy[1] + gf * hop * uy)
        if inp.pads_xy and min(math.dist(ga, p) for p in inp.pads_xy) < sep:
            continue
        for si, sf in enumerate(PIVOT_STEMS):
            if sf not in stems:
                continue
            stem = max(sf * (gap - gf * hop), 0.0)
            if 0.0 < stem < sep:
                continue
            hops = math.ceil(stem / hop - 1e-9) if stem > 0.0 else 0
            if hops and stem / hops < sep:
                continue
            pv_xy = (ga[0] + stem * ux, ga[1] + stem * uy)
            stem_c = tuple(stem * k / hops for k in range(hops + 1)) if hops else (0.0,)
            for ki, kind in enumerate(SPACINGS):
                if kind not in kinds:
                    continue
                sp = min(hop, lane) if kind == "lane" else hop
                if kind == "hop" and hop <= lane + 1e-9:
                    continue
                if sp < sep:
                    continue
                th_max = corner_theta(pv_xy[0], pv_xy[1], box, d)
                out.append(((gi, si, ki), dict(gate=ga, pivot=pv_xy, stem=stem, stem_c=stem_c, spacing=sp, kind=kind,
                                               box=box, dir=d, theta_corner=th_max)))
    return out


def build(inp, s: dict, n_ray: int, theta: float, fix_hops: int = 0):
    """The unsized pivot Chain for shape `s` with `n_ray` ray slots and half-angle `theta`, or a reason string."""
    from . import formation as fm
    ray = n_ray * s["spacing"]
    lim = inp.a_max_mps2 / fm.SLIDE_MARGIN
    p_ok = None
    for p in ROUND_P:
        if tip_accel(*s["pivot"], s["dir"], ray, s["box"], theta, p, inp.search_speed_mps) <= lim + 1e-9:
            p_ok = p
            break
    if p_ok is None:
        return "the tip's path turns too sharply for the vehicle's acceleration at the search speed"
    w_t, _th, _rho = table(*s["pivot"], s["dir"], ray, s["box"], theta, p_ok)
    c = s["stem_c"] + tuple(s["stem"] + k * s["spacing"] for k in range(1, n_ray + 1))
    n_link = len(s["stem_c"])
    # the frame the GCS looks into the area along (`formation.departure_track` reads axis and sign: a take-off leaves
    # the apron along it); B14 review: was axis 0, sign +1 for every area, right only for a GCS west of it
    axis, sign = fm._frame(inp)[:2]
    return fm.Chain(feasible=True, reason="", axis=axis, sign=sign, w_lo=float(w_t[0]), w_hi=float(w_t[-1]), w_start=0.0,
                    gate_xy=s["gate"], n_link=n_link, n_search=n_ray, n_search_full=n_ray, arm_hops=0,
                    pivot=True, pivot_xy=s["pivot"], pivot_dir=s["dir"], pivot_ray_m=ray, pivot_box=s["box"],
                    pivot_theta=theta, pivot_p=p_ok, pivot_stem_m=s["stem"], pivot_c=c,
                    pivot_fix_m=min(fix_hops, n_ray - 1) * s["spacing"])


def sized(inp, g):
    """`g` checked (`formation._check`), timed and sized (`formation._sizing`), with its coverage; or a reason."""
    from dataclasses import replace
    from . import formation as fm
    got = fm._check(g, inp)
    if isinstance(got, str):
        return got
    size = fm._sizing(inp, got)
    if isinstance(size, str):
        return size
    pass_s = fm.sweep_pass_s(got, inp)
    cov = coverage(got, inp)[0]
    return replace(got, covered_fraction=cov, pass_s=pass_s, mean_wait_s=fm.MEAN_WAIT_FACTOR * pass_s, **size)


def n_ray_max(inp, s: dict) -> int:
    """An upper bound on the ray's slots: the battery, with one step per landing + take-off at the least and the flight
    home from the nearest point the tip can be (the area's near edge)."""
    from . import formation as fm
    per = max(inp.landing_budget_s + inp.takeoff_cycle_s, 1.0)
    home = fm.leg_time(max(_frame_dir(inp)[1] - inp.min_sep_m, 0.0), inp.v_max_mps, inp.a_max_mps2)
    on = inp.t_max_s - fm.takeoff_vertical_s(inp) - inp.landing_budget_s - inp.landing_reserve_s - home
    return max(min(int(on // per), inp.fleet) - len(s["stem_c"]), 0)


ENTRY_REASON = "no point near the gate"   # `formation._step_timing`'s refusal when no entrant waiting point exists
FIX_HOPS = (0, 1, 2)      # ray slots next to the pivot that never shorten, tried in turn (a shape choice)


def candidates(inp, log=None):
    """For every shape and half-angle, the longest ray that passes every check and sizes (`longest`): (Chain, info)."""
    out = []
    for key, s in shapes(inp):
        for fr in THETA_FRACTIONS:
            got = longest(inp, s, fr)
            head = f"  {s['kind']:4s} gate {s['gate'][0]:7.1f} stem {s['stem']:5.1f} theta {fr:.2f}"
            if isinstance(got, str):
                if log:
                    log(f"{head}: nothing flies ({got})")
                continue
            ch, fix = got
            out.append((ch, dict(s, theta_frac=fr, key=key, fix_hops=fix, limited_by=ch.reason)))
            if log:
                log(f"{head} fix {fix}: {ch.n_link}+{ch.n_search} slots, cover {ch.covered_fraction:.3f}, period "
                    f"{ch.period_s:.1f}, fleet {ch.fleet_needed}, pass {ch.pass_s:.0f} s, longer refused by: {ch.reason or '-'}")
    return out


def design(inp, log=None):
    """The pivot line covering most of the area over every shape and half-angle (the analyser's table), or None."""
    best = None
    for ch, info in candidates(inp, log):
        if best is None or ch.covered_fraction > best[0].covered_fraction + 1e-6:
            best = (ch, info)
    return best


def _shape(inp, key):
    for k, s in shapes(inp):
        if k == tuple(key[:3]):
            return s
    return None


def _geometry_ok(inp, s: dict, n: int, theta: float, fix: int) -> bool:
    """The ray of `n` slots passes `formation._check` and has an entrant waiting point (the checks that do not
    depend on the battery or the apron)."""
    from . import formation as fm
    g = build(inp, s, n, theta, fix)
    if isinstance(g, str):
        return False
    got = fm._check(g, inp)
    return not isinstance(got, str) and fm.entry_point(got, inp) is not None


def longest(inp, s: dict, theta_frac: float):
    """The longest ray of shape `s` at `theta_frac` that passes every check and sizes, the fewest unshortened slots
    first; (Chain, fix_hops) or the reason the last try was refused.

    Search effort (the answer always passes every check; only how hard it looks for the longest changes): a longer ray
    shortens more at wide angles, bringing slots nearer each other and the gate, so for each `fix` the longest ray that
    passes `_check` and has an entrant waiting point is found by halving, taken as monotone in the length; from there
    down, every length is sized in full (the apron's hold check is not monotone: 07 D128, `fit`)."""
    from dataclasses import replace
    theta = theta_frac * s["theta_corner"]
    top = n_ray_max(inp, s)
    tops = {}
    for fix in FIX_HOPS:
        lo, hi = 0, top                                   # lo: known ok (0 = none), hi: largest untested candidate
        if _geometry_ok(inp, s, hi, theta, fix):
            lo = hi
        else:
            hi -= 1
            while lo < hi:
                mid = (lo + hi + 1) // 2
                if _geometry_ok(inp, s, mid, theta, fix):
                    lo = mid
                else:
                    hi = mid - 1
        tops[fix] = lo
    last = "no ray of this shape passes the geometry checks and has an entrant waiting point"
    for n in range(max(tops.values()), 0, -1):
        for fix in FIX_HOPS:
            if n > tops[fix]:
                continue
            g = build(inp, s, n, theta, fix)
            if isinstance(g, str):
                last = g
                continue
            got = sized(inp, g)
            if isinstance(got, str):
                last = got
                continue
            return replace(got, reason=last if n < top else ""), fix
    return last


def design_for(inp):
    """`formation.design` for inputs carrying a pivot shape (`ChainInputs.pivot`): the longest ray of that shape."""
    from . import formation as fm
    s = _shape(inp, inp.pivot)
    if s is None:
        return fm.Chain(False, "the pivot shape does not exist for these inputs (gate or pivot too close to a pad)")
    got = longest(inp, s, float(inp.pivot[3]))
    return fm.Chain(False, got) if isinstance(got, str) else got[0]


def fit(inp):
    """`formation.fit_pivot`: over the relay spacings (`inp`'s own, then `spacing_fallback` wider ones), the designer's
    shapes (DESIGN_STEMS, DESIGN_SPACINGS) and every half-angle of DESIGN_THETAS (a narrower sweep can hold more slots:
    its tip stays farther from the apron, so 07 D128's hold check lets a shorter period through), the inputs whose
    longest ray covers most of the area (narrowest spacing, then the order of `shapes`, then the widest angle, on a
    tie); `inp` if none flies."""
    from dataclasses import replace
    from . import formation as fm
    fracs = [inp.spacing_fraction] + [float(f) for f in inp.spacing_fallback if f > inp.spacing_fraction + fm.TOL_M]
    best = None
    for f in fracs:
        cand = replace(inp, spacing_fraction=f, sweep_band=None, pivot=None)
        for key, s in shapes(cand, DESIGN_STEMS, DESIGN_SPACINGS):
            for fr in DESIGN_THETAS:
                got = longest(cand, s, fr)
                if isinstance(got, str):
                    continue
                ch = got[0]
                if fm.step_timing(ch, cand).ok and (best is None or ch.covered_fraction > best[0] + fm.TOL_M):
                    best = (ch.covered_fraction, replace(cand, pivot=key + (fr,)))
    return inp if best is None else best[1]
