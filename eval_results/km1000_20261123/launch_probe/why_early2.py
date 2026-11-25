"""Probe (B13 step 3): why do the early outer-search pieces (07 D223) not launch while the line rotates?
Run from a repo root:  python why_early.py <R_COMM> <seed> <t_stop> [t_from]
For every residual.plan call on an early piece with t_order in [t_from, t_stop]: the first failed check of every launch
time tried (phase: climb = t0..t_top, out = t_top..end of the lanes, land = no landing), and, for traffic, the blocking
item (column at a take-off or landing, or an airborne point), its owner and its pad's distance. Then, every 5th call,
the same plan with a launch window of one line period and of three, to see whether a gap exists."""
import sys, math, collections, json
sys.path.insert(0, ".")
from cdawn.autonomy import residual as R, bridge as B

RC, SEED, T_STOP = float(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3])
T_FROM = float(sys.argv[4]) if len(sys.argv) > 4 else 100.0
st = {"on": False, "last": None, "s": None}
orig_hits = B._Check.hits


def hits(self, p, k, col=None):
    if not st["on"]:
        return orig_hits(self, p, k, col)
    s, m, pad = self.s, self.m, self.pad
    t = k * B.CHECK_DT_S
    for it in self.traffic.at(k):
        if it[0] == "p":
            q = it[1]
            d = B._seg_dist(q, pad, col[1], max(col[0], 1.0)) if col else math.dist(p, q)
            src = None
        elif col:
            d = B._col_dist(pad, (max(col[0], 1.0), col[1]), it[1], (1.0, it[2]))
        else:
            d = B._seg_dist(p, it[1], it[2], 1.0)
        if d < m - 1e-6:
            if it[0] == "c":
                pd = tuple(it[1])
                # which entry is this column: the one whose pad it is and whose take-off/landing window holds t
                kind = "?"
                for e, pl in self.traffic.pads.items():
                    if any(tuple(x) == pd for x in pl):
                        tto, ds = s.takeoff_at(e), s.descent_start(e)
                        if tto <= t <= tto + s.inp.arm_to_air_s + self.traffic.slack:
                            kind = "takeoff"
                        elif ds <= t <= ds + s.landing_budget:
                            kind = "landing"
                        else:
                            continue
                        break
                st["last"] = ("traffic_col_" + kind, round(math.dist(pd, pad), 1))
            else:
                st["last"] = ("traffic_pt", round(math.dist(it[1][:2], pad[:2]), 1), round(it[1][2], 1))
                if st.get("detail") is not None and len(st["detail"]) < 60:
                    st["detail"].append({"t": round(t, 1), "exc": [round(c, 1) for c in p] if p else ("col", col),
                                         "line": [round(c, 1) for c in it[1]], "d": round(d, 1)})
            return True
    got = orig_hits(self, p, k, col)
    if got:
        st["last"] = ("other_route",)
    return got


B._Check.hits = hits
orig_clear = R._RouteCheck.clear


def clear(self, r, t1, t2):
    got = orig_clear(self, r, t1, t2)
    if not got and st["on"]:
        ph = "climb" if t2 <= r.t_top + 1e-6 else "out_or_land"
        st["fails"][(ph,) + (st["last"] or ("?",))] += 1
    return got


R._RouteCheck.clear = clear
orig_plan = R.plan
calls = collections.Counter()
rows = []


def plan(s, part, patches, sysid, t_order, *a, **k):
    early = part >= R.EARLY_KEY
    if not st.get("printed"):
        st["printed"] = True
        print(json.dumps({"period_s": s.ch.period_s, "n_slots": s.ch.n_slots, "roster": sorted(s.roster.sysids),
                          "fleet": sorted(s.fleet_sysids), "landing_budget": s.landing_budget,
                          "pads": {x: [round(c, 1) for c in p] for x, p in s.pads.items()}}), flush=True)
    if not early or not (T_FROM <= t_order <= T_STOP):
        return orig_plan(s, part, patches, sysid, t_order, *a, **k)
    st["on"], st["fails"] = True, collections.Counter()
    st["detail"] = [] if (sysid not in s.roster.sysids and calls[part] < 1) else None
    got = orig_plan(s, part, patches, sysid, t_order, *a, **k)
    st["on"] = False
    calls[part] += 1
    row = {"t": round(t_order, 1), "part": part, "sysid": sysid, "spare": sysid not in s.roster.sysids,
           "land_by": round(k.get("land_by", math.inf), 1), "launch": None if got is None else got.t0,
           "fails": {"|".join(map(str, kk)): v for kk, v in st["fails"].most_common(4)}}
    if got is None and calls[part] % 5 == 1:
        P = s.ch.period_s
        for mult in (1, 3):
            k2 = dict(k)
            k2["launch_by"] = t_order + mult * P
            g2 = orig_plan(s, part, patches, sysid, t_order, *a, **k2)
            row[f"win{mult}P"] = None if g2 is None else round(g2.t0, 1)
        # take-off alone (no lanes, no landing): any clear launch within 3 periods?
        el = R.earliest_launch(s, sysid, t_order, a[0] if a else k["owner"], a[1] if len(a) > 1 else (), (),
                               k.get("slack_s", a[3] if len(a) > 3 else 3.0), k.get("sep_m", 0.0),
                               until=t_order + 3 * P)
        row["takeoff_only_3P"] = el
    if st["detail"]:
        row["detail"] = st["detail"]
    rows.append(row)
    print(json.dumps(row), flush=True)
    return got


R.plan = plan
from cdawn.eval.batch import make_sim
job = {"scenario": "uavsim_forest_1000", "seed": SEED, "profile": "baseline", "fleet": 24,
       "params": {"R_COMM": RC}, "overrides": {"policy": {"mode": "conveyor"}}, "log_dir": False, "vary": True}
sim = make_sim(job)
while sim.t < T_STOP:
    sim.step()
ev = [e for e in sim.rec.events if e.get("ev", "").startswith(("excursion", "residual"))]
for e in ev:
    print("EV", json.dumps({kk: e.get(kk) for kk in ("t", "ev", "drone", "part", "t0", "candidates", "parts")}))
print("DONE")
