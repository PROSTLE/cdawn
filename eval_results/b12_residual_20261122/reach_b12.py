"""B12 G3 (07 D211), estimate: share of the organisers' site layouts inside the plan's spatial reach, before and after
B12, at the evaluator settings of `eval_results/b12_corner_20261122/reach_settings.py` plus R_COMM 30 (the brief asks
for that row once B11 is merged).

Sites drawn as that script draws them: the organisers' own `place_rois` (pinned upstream clone at a09359a, imported
read-only; analysis only, nothing in cdawn/autonomy reads it), 500 layouts, seeds from random.Random(20261122), the
same 19-vehicle manifest. Differences from that script, both because B11 is merged: the line is the schedule's
(`conveyor.schedule_from_scenario`, so B11's stretched hops and start-range fallback count), and R_COMM 30 is added.

before: inside the line (that script's rule: a search slot within half the camera footprint at the site's clamped
sweep coordinate). after: that, or under a lane of an excursion piece the GCS would order: pieces sized as
`residual.Planner` sizes them for the first take-off the apron allows, each with a clear route found by
`residual.plan` (a spare first, then the line's drones by sysid, each down before its own next turn), none when no
report point is in range. Spatial reach only: the excursion's timing is in `plan`, the line's is not modelled.

    python eval_results/b12_residual_20261122/reach_b12.py <upstream uavsim pkg parent> <manifest.json> [N]"""
import json, math, random, sys, collections
from pathlib import Path
sys.path.insert(0, str(Path.cwd())); sys.path.insert(0, sys.argv[1])
import types; [sys.modules.setdefault(m, types.ModuleType(m)) for m in ("jinja2", "jsonschema")]
from uavsim import world as uw
from cdawn.autonomy import conveyor as cv, formation as fm, residual as rs
from cdawn.config import load_scenario, parse_manifest

N = int(sys.argv[3]) if len(sys.argv) > 3 else 500
man0 = json.load(open(sys.argv[2]))
sc = load_scenario("uavsim_forest_500").with_overrides({"policy": {"mode": "conveyor"}})
roi = uw.load_roi("roi_forest")
rng = random.Random(20261122); seeds = [rng.randrange(2 ** 31) for _ in range(N)]
layouts = [[(p.marker_x, p.y + p.marker_offset_m * math.sin(p.yaw))
            for p in uw.place_rois(roi, uw.TargetSpec(roi_count=10, roi_seed=s, roi_staggered=True))] for s in seeds]
T_SEARCH = float(sc.get("sites.timing.window_s")[1])
T_END = sc.num("mission.duration_s")
SLACK = sc.num("policy.bridge_takeoff_slack_s")
MAX_PARTS = int(sc.num("policy.residual_max_drones"))
print(f"{N} layouts, seeds from random.Random(20261122); manifest {len(man0['vehicles'])} vehicles; uavsim place_rois")


def pieces(s):
    """The excursion pieces ordered, as the GCS orders them offline (no other route but the earlier pieces)."""
    area = rs.uncovered(s.ch, s.inp)
    pat = rs.lanes(area, s.ch, s.inp)
    if not pat or not rs.report_points(s):
        return area, [], "no report point in range" if pat else "nothing uncovered"
    pad = max(s.pads.values(), key=lambda q: math.dist(q, area.xy(area.width, 0.0)))
    spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
    cands = spares + sorted(s.roster.sysids)
    t_order = T_SEARCH - 150.0
    t_l = rs.earliest_launch(s, cands[0], t_order, s.roster.owner, (), spares, SLACK, until=T_END)
    if t_l is None:
        return area, [], "no take-off clear"
    tm = rs._timing(s, SLACK)
    budget = min(s.inp.t_max_s - s.inp.landing_reserve_s, T_END - t_l) - tm["spot_descent_s"]
    parts = rs.split(s, pat, pad, SLACK, max(budget, 0.0), MAX_PARTS)
    view = cv.RosterView(s.roster)
    flown, others, taken, used = [], (), [], set()
    for k, chunk in enumerate(parts):
        for x in cands:
            if x in used:
                continue
            nxt = rs._next_turn(s, view, x, t_order, T_END)
            land_by = T_END if nxt is None else min(T_END, s.takeoff_at(nxt) - s.landing_budget - s.swap)
            r = rs.plan(s, k, chunk, x, t_order, s.roster.owner, others, spares, SLACK, search_from=T_SEARCH,
                        land_by=land_by, taken=taken)
            if r is None or (nxt is not None and s.takeoff_at(nxt) < r.ready_s(s)):
                continue
            flown.append(chunk); others += (r,); used.add(x)
            if r.spot is not None:
                taken.append(tuple(r.spot))
            break
    return area, flown, f"{len(flown)} of {len(parts)} pieces ordered, {sum(len(c) for p in parts for c in p)} of " \
                        f"{sum(len(p) for p in pat)} lanes in pieces"


for rc, rsafe, tmax, fleet in [(100, 20, 1200, 19), (75, 20, 1200, 19), (60, 20, 1200, 19), (50, 20, 1200, 19),
                               (50, 20, 900, 19), (50, 25, 1200, 19), (40, 20, 1200, 19), (30, 20, 1200, 19)]:
    man = dict(man0); man["vehicles"] = man0["vehicles"][:fleet]
    m = parse_manifest(man, "<b12>")
    try:
        s = cv.schedule_from_scenario(sc, m, float(rc), float(rsafe), float(tmax))
    except ValueError as e:
        print(f"R_COMM {rc:3d} R_SAFE {rsafe} T_MAX {tmax:4d} fleet {fleet}: no line ({e})"[:200]); continue
    ch, inp = s.ch, s.inp
    half, hw = inp.footprint_across_m / 2.0, inp.footprint_along_m / 2.0

    def line(x, y):
        w = min(max(y, ch.w_lo), ch.w_hi)
        srch = [fm.slot_point(ch, w, q) for q in range(1, ch.n_slots + 1) if not fm.is_link(ch, w, q)]
        return bool(srch) and min(math.hypot(p[0] - x, p[1] - y) for p in srch) <= half

    area, flown, note = pieces(s)
    segs = [seg for part in flown for lanes_ in part for seg in lanes_]

    def lanes(x, y):
        for (ax, ay), (bx, by) in segs:
            if abs(ax - bx) < 1e-9:                      # a lane along y at constant x
                if abs(x - ax) <= half and min(ay, by) - hw <= y <= max(ay, by) + hw:
                    return True
            elif abs(y - ay) <= half and min(ax, bx) - hw <= x <= max(ax, bx) + hw:
                return True
        return False

    before = collections.Counter(sum(line(*p) for p in L) for L in layouts)
    after = collections.Counter(sum(line(*p) or lanes(*p) for p in L) for L in layouts)
    mb = sum(k * v for k, v in before.items()) / N
    ma = sum(k * v for k, v in after.items()) / N
    print(f"R_COMM {rc:3d} R_SAFE {rsafe} T_MAX {tmax:4d} fleet {fleet}: covered_fraction "
          f"{ch.covered_fraction:.3f}; sites in reach mean before {mb:.2f}, after {ma:.2f} of 10; 10/10 in "
          f"{before[10] / N * 100:.1f} % -> {after[10] / N * 100:.1f} %; uncovered {area.area_m2:.0f} m2; {note}")
