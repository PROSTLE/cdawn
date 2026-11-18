"""Landings of flight 3: scheduled descent start (runner's logged schedule) -> ArduPilot's 'Disarming motors',
and -> touchdown in the pose log. Tripwire 34.5 s (07 D129). Reviewer's own script."""
import gzip, json, sys, numpy as np
ev = [json.loads(l) for l in gzip.open(sys.argv[1], 'rt')]
d = np.load(sys.argv[2]); P, t, names = d['P'], d['t_hdr'], list(d['names'])
g = np.nanmin(P[:, :, 2], axis=0)
sch = [e for e in ev if e['ev'] == 'conveyor_schedule' and 'turns' in e]
print("conveyor_schedule events:", [(e['t'], e['t_start'], len(e['turns'])) for e in sch])
same = all(a['turns'] == b['turns'] for a, b in zip(sch, sch[1:])); print("schedules identical:", same)
ts = sch[-1]['t_start']; turns = {u['step']: u for u in sch[-1]['turns']}
entries = [(e['t'], e['drone'], e['entry']) for e in ev if e['ev'] == 'conveyor_entry']
dis = {}
for e in ev:
    if e['ev'] == 'statustext' and e['text'] == 'Disarming motors': dis.setdefault(e['drone'], []).append(e['t'])
rows = []
for (te, dr, en) in entries:
    u = turns[en]; assert u['drone'] == dr, (en, dr, u['drone'])
    ds = u['descent_start'] + ts
    dd = [x for x in dis.get(dr, []) if x > ds]
    j = names.index(dr)
    # touchdown: first pose sample after ds with z <= ground + 0.3 m
    i0 = np.searchsorted(t, ds); zz = P[i0:, j, 2] - g[j]
    k = np.argmax(zz <= 0.3); td = t[i0 + k]
    # descent start as flown: last sample before touchdown with z >= (height at ds) - 0.5
    h0 = zz[0]; kk = np.where(zz[:k] >= h0 - 0.5)[0]; fl = t[i0 + kk[-1]] if len(kk) else np.nan
    rows.append((dr, en, ds, dd[0] - ds if dd else np.nan, td - ds, h0, fl - ds))
a = np.array([r[3] for r in rows]); b = np.array([r[4] for r in rows]); c = np.array([r[6] for r in rows])
print("landings:", len(rows), "with a disarm after the scheduled descent start:", int(np.isfinite(a).sum()))
print("scheduled descent start -> disarm: min %.2f median %.2f max %.2f s; over 34.5 s: %d" % (a.min(), np.median(a), a.max(), (a > 34.5).sum()))
print("scheduled descent start -> touchdown (z <= pad+0.3 m): min %.2f median %.2f max %.2f s" % (b.min(), np.median(b), b.max()))
print("lag of flown descent start behind schedule: median %.2f max %.2f s; height at scheduled start: %.2f-%.2f m" % (np.nanmedian(c), np.nanmax(c), min(r[5] for r in rows), max(r[5] for r in rows)))
w = max(rows, key=lambda r: r[3]); print("worst:", w[0], "entry", w[1], "%.2f s" % w[3])
# first disarm of each drone after its sortie: every drone disarmed once per sortie?
print("disarms per drone:", sorted(len(v) for v in dis.values()), "total", sum(len(v) for v in dis.values()))
