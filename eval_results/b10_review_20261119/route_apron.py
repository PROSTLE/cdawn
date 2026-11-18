"""Route to the mast over links <= R_COMM (all vehicles relay, airborne or parked) and the apron gap
(ArduPilot disarm -> next ArduPilot arming from another pad within 25 m). Reviewer's own script."""
import gzip, json, sys, numpy as np
from scipy.sparse.csgraph import connected_components
ev = [json.loads(l) for l in gzip.open(sys.argv[1], 'rt')]
d = np.load(sys.argv[2]); P, t, names = d['P'], d['t_hdr'], list(d['names'])
g = np.nanmin(P[:, :, 2], axis=0); up = P[:, :, 2] > g + 1.0
mast = np.array([-365.0, 0.0, 10.0]); R = 50.0
dt = np.diff(t, append=t[-1] + np.median(np.diff(t)))
air = con = 0.0
for i in range(len(t)):
    X = np.vstack([P[i], mast]); A = np.linalg.norm(X[:, None] - X[None], axis=2) <= R
    _, lab = connected_components(A, directed=False)
    u = up[i]; air += u.sum() * dt[i]; con += (u & (lab[:-1] == lab[-1])).sum() * dt[i]
print("route to the mast at R_COMM 50: %.1f of %.1f airborne s = %.2f %%" % (con, air, 100 * con / air))
pad = P[0, :, :2]
arm = {}; dis = {}
for e in ev:
    if e['ev'] == 'statustext' and e['text'] == 'Arming motors': arm.setdefault(e['drone'], []).append(e['t'])
    if e['ev'] == 'statustext' and e['text'] == 'Disarming motors': dis.setdefault(e['drone'], []).append(e['t'])
gaps = []
for dr, ts in dis.items():
    j = names.index(dr)
    for td in ts:
        near = [(a - td, o) for o in arm for a in arm[o] if o != dr and np.hypot(*(pad[names.index(o)] - pad[j])) <= 25 and a > td - 60]
        if near: gaps.append(min(near))
gg = np.array([x[0] for x in gaps])
print("landings with an arming within 25 m in [-60 s, end]:", len(gg), "; gap disarm -> arming min %.2f median %.2f max %.2f; negative %d" % (gg.min(), np.median(gg), gg.max(), (gg < 0).sum()))
# proper window: descent interval [scheduled descent start, ArduPilot disarm]; neighbours (pad within 25 m) climbing
sch = [e for e in ev if e['ev'] == 'conveyor_schedule' and 'turns' in e][0]; ts = sch['t_start']
turns = {u['step']: u for u in sch['turns']}
ent = [(e['drone'], e['entry']) for e in ev if e['ev'] == 'conveyor_entry']
after = []; overl = 0; minclear = 1e9
for dr, en in ent:
    j = names.index(dr); ds = turns[en]['descent_start'] + ts
    td = min(x for x in dis[dr] if x > ds)
    for o in names:
        k = names.index(o)
        if o == dr or np.hypot(*(pad[k] - pad[j])) > 25: continue
        for a in arm.get(o, []):
            if ds <= a: after.append(a - td)
        m = (t >= ds) & (t <= td)
        climbing = up[m, k] & (P[m, k, 2] < g[k] + 19.5) & (np.gradient(P[:, k, 2], t)[m] > 0.3)
        if climbing.any(): overl += 1
        both = m & up[:, k] & up[:, j]
        if both.any(): minclear = min(minclear, np.linalg.norm(P[both, j] - P[both, k], axis=1).min())
af = np.array(after)
print("armings within 25 m after a lander's scheduled descent start, first per landing:")
first = {}
for dr, en in ent:
    pass
print("  all such armings: n %d; min gap to the lander's disarm %.2f s (negative = armed before the disarm)" % (len(af), af.min()))
print("neighbour climbing (below layer-0.5 m, vz > 0.3) during a descent: %d cases; closest lander-neighbour while both airborne in a descent: %.2f m" % (overl, minclear))
