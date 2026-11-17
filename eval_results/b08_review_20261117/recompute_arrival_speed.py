import sqlite3, struct, sys, math, json, gzip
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
W = (-309.0, 10.0); T0 = 18.789 - 0.12
ev = [json.loads(l) for l in gzip.open(sys.argv[2], 'rt')]
arm = [(e['t'], e['drone']) for e in ev if e['ev'] == 'pilot_arming']
airev = [(e['t'], e['drone']) for e in ev if e['ev'] == 'pilot_air']
print("entry drone  air->within5m (s)  dist to W at pilot_air (m)  speed at 20m / 10m / 5m from W (m/s)  height at 5 m (m)  t within5 (mission)")
for k, ((ta, n), (tair, _)) in enumerate(zip(arm, airev), 1):
    seg = [(t, d[n]) for t, d in frames if ta - 0.12 <= t <= ta + 45]
    def spd(i): 
        (t0, p0), (t1, p1) = seg[i-2], seg[i]
        return math.dist(p0[:2], p1[:2])/(t1-t0)
    out = {}; d_air = None
    for i in range(2, len(seg)):
        t, p = seg[i]; dW = math.dist(p[:2], W)
        if d_air is None and t >= tair - 0.12: d_air = dW
        for thr in (20, 10, 5):
            if thr not in out and dW <= thr: out[thr] = (spd(i), p[2], t)
    print("%2d   %s   %5.1f   %5.1f   %4.1f / %4.1f / %4.1f   %5.1f   %6.1f" % (k, n[-1], out[5][2]-(tair-0.12), d_air, out[20][0], out[10][0], out[5][0], out[5][1], out[5][2]-T0))
