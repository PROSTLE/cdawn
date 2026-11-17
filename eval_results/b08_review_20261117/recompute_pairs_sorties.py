"""Independent recomputation from the raw rosbag2 sqlite file: own CDR reader, no project code."""
import sqlite3, struct, sys, math, itertools, collections

def parse(buf):
    off = 4  # encapsulation header
    def align(n):
        nonlocal off
        r = (off - 4) % n
        if r: off += n - r
    def u32():
        nonlocal off
        align(4); v = struct.unpack_from('<I', buf, off)[0]; off += 4; return v
    def i32():
        nonlocal off
        align(4); v = struct.unpack_from('<i', buf, off)[0]; off += 4; return v
    def s():
        nonlocal off
        n = u32(); v = buf[off:off+n-1].decode(); off += n; return v
    def f64():
        nonlocal off
        align(8); v = struct.unpack_from('<d', buf, off)[0]; off += 8; return v
    out = []
    for _ in range(u32()):
        sec = i32(); nsec = u32(); frame = s(); child = s()
        x, y, z = f64(), f64(), f64(); q = [f64() for _ in range(4)]
        out.append((sec + nsec * 1e-9, frame, child, x, y, z))
    assert off <= len(buf)
    return out

db = sqlite3.connect(sys.argv[1])
rows = db.execute("select timestamp, data from messages order by timestamp").fetchall()
track = collections.defaultdict(list)   # name -> [(t, x, y, z)]
frames = []
for ts, data in rows:
    tfs = parse(bytes(data))
    frames.append((ts * 1e-9, {c: (x, y, z) for (_, _, c, x, y, z) in tfs}))
    for (t, f, c, x, y, z) in tfs:
        track[c].append((ts * 1e-9, x, y, z))
names = sorted(track)
print(len(rows), "messages;", len(names), "bodies:", names[:3], "...", "parent frames:", {f for _, d in [(0,0)] for f in []} or "")
low = {n: min(p[3] for p in track[n]) for n in names}
air = lambda n, z: z > low[n] + 1.0
# sorties
longest = (0, None)
nsort = 0
for n in names:
    up = None; prev = None
    for (t, x, y, z) in track[n]:
        a = air(n, z)
        if a and up is None: up = t
        if (not a) and up is not None:
            d = prev - up; nsort += 1
            if d > longest[0]: longest = (d, (n, up, prev))
            up = None
        prev = t
    if up is not None:
        d = prev - up; nsort += 1
        if d > longest[0]: longest = (d, (n, up, prev))
print("sorties:", nsort, "longest %.2f s" % longest[0], longest[1])
# closest airborne pair
best = (1e9, None); below = 0
for t, d in frames:
    a = [(n, p) for n, p in d.items() if air(n, p[2])]
    for (n1, p1), (n2, p2) in itertools.combinations(a, 2):
        r = math.dist(p1, p2)
        if r < 20.0: below += 1
        if r < best[0]: best = (r, (t, n1, n2, p1, p2))
print("closest airborne pair %.3f m" % best[0], best[1])
print("pair-samples below 20 m:", below)
# also: closest pair with ANY one airborne (stricter reading), excluding both-on-ground
best2 = (1e9, None)
for t, d in frames:
    for (n1, p1), (n2, p2) in itertools.combinations(d.items(), 2):
        if air(n1, p1[2]) or air(n2, p2[2]):
            r = math.dist(p1, p2)
            if r < best2[0]: best2 = (r, (t, n1, n2, air(n1,p1[2]), air(n2,p2[2])))
print("closest pair with at least one airborne %.3f m" % best2[0], best2[1])
# end positions
for n in names:
    a = track[n][0]; b = track[n][-1]
    print(n[-1], "end offset %.3f m" % math.dist(a[1:3], b[1:3]), "end z-low %.2f" % (b[3]-low[n]))
