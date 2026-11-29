"""Trace why plan_refill rejects launches for one entry (twin; temporary, not committed).
   python trace_refill.py <root> <entry> <t_lo> <t_hi> <out.json> -- <fly_twin_combo args>"""
import sys, json, math, runpy
from pathlib import Path
from collections import Counter
root, E, TLO, THI, OUT = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
rest = sys.argv[sys.argv.index("--") + 1:]
sys.path.insert(0, str(Path(root).resolve()))
from cdawn.autonomy import bridge as br, conveyor as cv
from cdawn.autonomy import land_out
orig = br._plan_rejoin
log = []

def phase_of(s, r, t):
    if t < r.t_top: return "takeoff_col"
    if t < r.t_join: return "way_out"
    if t < r.t_join + r.layer_s: return "down_onto_slot"
    sp = s.where(t, r.entry, r.pad)
    return "sched_" + str(sp.phase)

def culprit(chk, p, k, col):
    s, m, pad = chk.s, chk.m, chk.pad
    t = k * br.CHECK_DT_S
    out = []
    for e2, pl in chk.traffic.pads.items():
        tr = br._Traffic(chk.s, {e2: pl}, chk.traffic.slack, chk.traffic.cut)
        for it in tr.at(k):
            if it[0] == "p":
                q = it[1]; d = br._seg_dist(q, pad, col[1], max(col[0], 1.0)) if col else math.dist(p, q)
            elif col:
                d = br._col_dist(pad, (max(col[0], 1.0), col[1]), it[1], (1.0, it[2]))
            else:
                d = br._seg_dist(p, it[1], it[2], 1.0)
            if d < m - 1e-6:
                own = chk.own.get(e2)
                out.append(f"sched e{e2} {'own' if own is not None and (it[0]=='p' or tuple(it[1])==tuple(own)) else 'sparepad'} {it[0]} d={d:.1f} ph={s.where(t, e2, pl[0]).phase}")
    for r2 in chk.others:
        if hasattr(r2, "dist_to"):
            d = r2.dist_to(s, t, p, col, pad)
            if d < m - 1e-6: out.append(f"excursion sysid{getattr(r2,'sysid',None)} d={d:.1f}")
            continue
        if not isinstance(r2, br.Route):
            q = land_out.route_pos(s, r2, t) if t >= r2.t0 else None
            if q is not None and q[2] > 1.0:
                d = br._seg_dist(q, pad, col[1], max(col[0], 1.0)) if col else math.dist(p, q)
                if d < m - 1e-6: out.append(f"switchoff_route d={d:.1f}")
            continue
        q = br.route_pos(s, r2, t, None); b2 = br.band(s, r2, t)
        if b2 is None and (q is None or q[2] <= 1.0): continue
        if col and b2: d = br._col_dist(pad, (max(col[0], 1.0), col[1]), r2.pad, (max(b2[0], 1.0), b2[1]))
        elif col: d = br._seg_dist(q, pad, col[1], max(col[0], 1.0))
        elif b2: d = br._seg_dist(p, r2.pad, b2[1], max(b2[0], 1.0))
        else: d = math.dist(p, q)
        if d < m - 1e-6: out.append(f"route e{r2.entry} sysid{r2.sysid} {'refill' if r2.refill else ''} d={d:.1f}")
    return out

def first_fail(chk, r, t1, t2):
    s = chk.s
    for k in range(int(math.ceil(t1 / br.CHECK_DT_S)), int(math.floor(t2 / br.CHECK_DT_S)) + 1):
        t = k * br.CHECK_DT_S
        b = br.band(s, r, t)
        if b is not None:
            if chk.hits(None, k, b): return t, phase_of(s, r, t), culprit(chk, None, k, b)
            continue
        p = br.route_pos(s, r, t, chk.lost_pad)
        if p is not None and p[2] > 1.0 and chk.hits(p, k):
            return t, phase_of(s, r, t), culprit(chk, p, k, None)
    return None

def traced(s, e, sysid, t_order, chk, z_hi, takeoff_slack_s, max_wait_s, min_cover_s, **kw):
    res = orig(s, e, sysid, t_order, chk, z_hi, takeoff_slack_s, max_wait_s, min_cover_s, **kw)
    if e != E or not (TLO <= t_order <= THI) or not chk.traffic.cut:
        return res
    inp = s.inp; a = inp.a_max_mps2; pad = s.pads[sysid]
    t_exit = s.clock.step_time(s.exit_step(e)); t_desc = s.descent_start(e)
    descent_s = br.fm.leg_time(s.zr, s.descent, a); limit = inp.t_max_s - inp.landing_reserve_s
    cruise = [(z, inp.arm_to_air_s + takeoff_slack_s + br.fm.leg_time(z - inp.takeoff_handoff_m, inp.climb_max_mps, a),
               br.fm.leg_time(z - s.zs, inp.climb_max_mps, a)) for z in sorted({s.zr, z_hi}) if z > s.zs + 1e-9]
    if kw.get('low'): cruise.append((s.zs, inp.arm_to_air_s + takeoff_slack_s + br.fm.leg_time(max(0.0, s.zs - inp.takeoff_handoff_m), inp.climb_max_mps, a), 0.0))
    rec = {"t_order": t_order, "sysid": sysid, "pad": pad, "t_exit": t_exit, "t_desc": t_desc,
           "result_t0": None if res is None else res.t0, "tries": []}
    t0 = math.ceil(t_order / br.START_DT_S) * br.START_DT_S
    stop = res.t0 if res is not None else t_exit
    while t0 < stop:
        if t_desc + s.landing_budget > t0 + limit + 1e-6:
            rec["tries"].append([t0, "battery"]); break
        for z, climb_s, layer_s in cruise:
            t_top = t0 + climb_s
            r = br.Route(e, sysid, pad, t0, t_top, z, t_top, math.inf, t_exit, pad, pad, 0.0, t_desc, descent_s,
                         s.landing_budget, s.zs, (), layer_s, None, True)
            ff = first_fail(chk, r, t0, t_top)
            if ff: rec["tries"].append([t0, z, "takeoff", ff[0], ff[1], ff[2][:4]]); continue
            tj = t_top
            for _ in range(8):
                tj = t_top + br.fm.leg_time(math.dist(pad, s.where(tj, e, pad).pos[:2]), inp.v_max_mps, a)
            if tj + layer_s + min_cover_s >= t_exit - layer_s or s.slot_q(tj, e) is None:
                rec["tries"].append([t0, z, "late", tj]); continue
            r = br._with(r, t_join=tj, join_xy=tuple(s.where(tj, e, pad).pos[:2]))
            ff = first_fail(chk, r, t_top, r.t_land)
            rec["tries"].append([t0, z, "route", ff[0], ff[1], ff[2][:4]] if ff else [t0, z, "CLEAR?"])
        t0 += br.START_DT_S
    log.append(rec)
    Path(OUT).write_text(json.dumps(log, indent=0, default=str))
    return res

br._plan_rejoin = traced
sys.argv = [str(Path(root) / "eval_results/flights_1km_20261127/fly_twin_combo.py"), "--root", root] + rest
runpy.run_path(sys.argv[0], run_name="__main__")
