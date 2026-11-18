"""Reviewer's recomputation of B09 flight 3 from the pose log only (review.py definitions, S47)."""
import numpy as np, sys
d = np.load(sys.argv[1]); P, t, names = d['P'], d['t_hdr'], list(d['names'])
N = len(names); AIR = 1.0
g = np.nanmin(P[:, :, 2], axis=0)
up = P[:, :, 2] > g + AIR
dt = np.diff(t); print("sample dt: median %.3f max %.3f s; %d gaps > 0.5 s" % (np.median(dt), dt.max(), (dt > 0.5).sum()))
# sorties: first airborne sample -> first sample back on the ground (span) and summed dt (bag_check style)
sorties = []
for j in range(N):
    a = up[:, j]; i = 0
    while i < len(a):
        if a[i]:
            k = i
            while k < len(a) and a[k]: k += 1
            end = t[k] if k < len(a) else t[-1]
            sorties.append((j, t[i], end, end - t[i], t[k-1] - t[i], k >= len(a)))
            i = k
        else: i += 1
sorties.sort(key=lambda s: -s[3])
print("sorties:", len(sorties), "; still airborne at end:", sum(s[5] for s in sorties))
print("longest 5 (span first-airborne -> first-grounded sample):")
for s in sorties[:5]: print("  %-26s %.2f -> %.2f  %.2f s (last airborne sample %.2f s)" % (names[s[0]], s[1], s[2], s[3], s[4]))
print("over 1200 s:", sum(s[3] > 1200 for s in sorties), "; margin %.2f s" % (1200 - sorties[0][3]))
per = {}
for s in sorties: per.setdefault(s[0], []).append(s)
print("sorties per drone:", sorted(len(v) for v in per.values()))
# closest airborne pair, 3D, every sample
best = []
for i in range(len(t)):
    idx = np.where(up[i])[0]
    if len(idx) < 2: continue
    Q = P[i, idx]; D = np.linalg.norm(Q[:, None] - Q[None], axis=2); iu = np.triu_indices(len(idx), 1)
    dd = D[iu]; m = dd.argmin()
    best.append((dd[m], t[i], idx[iu[0][m]], idx[iu[1][m]]))
best.sort()
print("closest airborne pair: %.3f m %s/%s t=%.1f" % (best[0][0], names[best[0][2]], names[best[0][3]], best[0][1]))
seen = set(); k = 0
for b in best:
    key = (b[2], b[3], round(b[1] / 30))
    if key in seen: continue
    seen.add(key); k += 1
    i = int(np.searchsorted(t, b[1])); a, c = P[i, b[2]], P[i, b[3]]
    print("  %.3f m  %-24s %-24s t=%7.1f  z %.2f / %.2f  horiz %.2f m  a=(%.1f,%.1f) c=(%.1f,%.1f)" % (b[0], names[b[2]], names[b[3]], b[1], a[2]-g[b[2]], c[2]-g[b[3]], np.hypot(*(a[:2]-c[:2])), a[0],a[1],c[0],c[1]))
    if k >= 8: break
print("airborne samples below 20 m:", sum(b[0] < 20 for b in best), "; below 25 m:", sum(b[0] < 25 for b in best))
# home: last pose vs first pose
print("home (end pose vs first pose, horizontal m; on ground at end):")
hm = [np.hypot(*(P[-1, j, :2] - P[0, j, :2])) for j in range(N)]
print("  max %.3f m, min %.3f; on ground at end %d of %d" % (max(hm), min(hm), int((~up[-1]).sum()), N))
# landings from poses: descent start (last sample on the home layer before final descent, vz<-0.3) -> touchdown (z<=g+0.1)
np.save(sys.argv[2], np.array([(s[0], s[1], s[2]) for s in sorties]))
# geofence: every pose against the box the analyser keeps slots in (ChainInputs.fence on this manifest: search area,
# and the apron with one separation round the pads): x -399..250, y -250..250
x, y = P[:, :, 0], P[:, :, 1]
print("poses x %.1f..%.1f, y %.1f..%.1f; margin to the fence box: west %.1f east %.1f south %.1f north %.1f m" % (
    x.min(), x.max(), y.min(), y.max(), x.min() + 399, 250 - x.max(), y.min() + 250, 250 - y.max()))
