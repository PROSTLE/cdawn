"""Independent: route share with airborne-only relays; overshoot of the waiting point per entry vs pad distance and arrival speed."""
import sqlite3, struct, sys, math, itertools, collections, json, gzip
def parse(buf):
    off = 4
    def al(n):
        nonlocal off
        r = (off - 4) % n
        if r: off += n - r
    def u32():
        nonlocal off
        al(4); v = struct.unpack_from('<I', buf, off)[0]; off += 4; return v
    def s():
        nonlocal off
        n = u32(); v = buf[off:off+n-1].decode(); off += n; return v
    def f64():
        nonlocal off
        al(8); v = struct.unpack_from('<d', buf, off)[0]; off += 8; return v
    out = {}
    for _ in range(u32()):
        u32(); u32(); s(); c = s()
        x, y, z = f64(), f64(), f64(); [f64() for _ in range(4)]
        out[c] = (x, y, z)
    return out
db = sqlite3.connect(sys.argv[1])
frames = [(ts*1e-9, parse(bytes(d))) for ts, d in db.execute("select timestamp,data from messages order by timestamp")]
names = sorted(frames[0][1])
low = {n: min(f[1][n][2] for f in frames) for n in names}
air = lambda n, p: p[2] > low[n] + 1.0
gcs = (-365.0, 0.0, 10.0); R = 100.0
def share(relay_on_pad, t_lo=-1e9, t_hi=1e9):
    a = c = 0.0; prev = None
    for t, d in frames:
        if prev is None: prev = t; continue
        dt = t - prev; prev = t
        if not (t_lo <= t < t_hi): continue
        up = [n for n in names if air(n, d[n])]
        nodes = names if relay_on_pad else up
        reach = set(); fr = [gcs]
        while fr:
            p = fr.pop()
            for n in nodes:
                if n not in reach and math.dist(p, d[n]) <= R:
                    reach.add(n); fr.append(d[n])
        a += dt*len(up); c += dt*sum(1 for n in up if n in reach)
    return 100*c/a if a else None
T0 = 18.789 - 0.12   # pose-log time of mission 0 (runner t_start minus the pose-log lag the worker reports)
print("route share, pad relays allowed: %.2f %%; airborne relays only: %.2f %%" % (share(True), share(False)))
print("  mission 0-1000 s: %.2f / %.2f %%;  after 1100 s: %.2f / %.2f %%" % (share(True, T0, T0+1000), share(False, T0, T0+1000), share(True, T0+1100), share(False, T0+1100)))
# longest hop actually needed: max over time of the bottleneck link on the best route (minimax) for each connected airborne drone -- skip; report max distance mast->nearest airborne instead
# overshoot per entry
W = (-309.0, 10.0); S1 = (-285.0, 0.0)
ux, uy = (S1[0]-W[0])/26.0, (S1[1]-W[1])/26.0
ev = [json.loads(l) for l in gzip.open(sys.argv[2], 'rt')]
entries = [(e['t'], e['drone']) for e in ev if e['ev'] == 'pilot_arming']
pads = {n: frames[0][1][n] for n in names}
print("entry drone padDist  arrive_speed(m/s, 8-12 m before W)  max_toward_line(m)  max_dist_past_W(m)")
for k, (t_arm, n) in enumerate(entries, 1):
    seg = [(t, d[n]) for t, d in frames if t_arm - 0.12 <= t <= t_arm + 45]
    sp = []; best_al = -1e9; best_d = 0; reached = False
    for (t0, p0), (t1, p1) in zip(seg, seg[1:]):
        dW = math.dist(p1[:2], W)
        v = math.dist(p0[:2], p1[:2])/(t1-t0) if t1 > t0 else 0
        if 8 <= dW <= 12 and not reached: sp.append(v)
        if dW < 3: reached = True
        al_ = (p1[0]-W[0])*ux + (p1[1]-W[1])*uy
        if reached or al_ > 0:
            if al_ > best_al: best_al = al_
            if al_ > 0 and dW > best_d: best_d = dW
    print("%2d   %s   %5.1f   %s   %5.2f   %5.2f" % (k, n[-1], math.dist(pads[n][:2], W), ("%.1f" % (sum(sp)/len(sp))) if sp else "  -", best_al, best_d))
