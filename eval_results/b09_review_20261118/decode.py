"""Reviewer's own decoder of /uavsim/poses (tf2_msgs/TFMessage, CDR LE) -> npz. No project code used."""
import sqlite3, struct, sys, numpy as np
db, out = sys.argv[1], sys.argv[2]
con = sqlite3.connect(db)
rows = con.execute("select timestamp, data from messages order by timestamp").fetchall()
names = {}; T = []; recs = []
def al(o, n):  # align relative to payload start (after 4-byte encapsulation)
    r = (o - 4) % n
    return o + ((n - r) % n)
for ts, b in rows:
    assert b[1] == 1, "expects little-endian CDR"
    o = 4
    n, = struct.unpack_from('<I', b, o); o += 4
    snap = {}
    stamp = None
    for _ in range(n):
        o = al(o, 4); sec, nsec = struct.unpack_from('<iI', b, o); o += 8
        L, = struct.unpack_from('<I', b, o); o += 4; o += L           # frame_id
        o = al(o, 4); L, = struct.unpack_from('<I', b, o); o += 4
        child = b[o:o+L-1].decode(); o += L
        o = al(o, 8); x, y, z, qx, qy, qz, qw = struct.unpack_from('<7d', b, o); o += 56
        snap[child] = (x, y, z); stamp = sec + nsec * 1e-9
    recs.append((stamp, ts * 1e-9, snap))
allnames = sorted({k for _, _, s in recs for k in s}, key=lambda s: int(s.rsplit('_', 1)[1]))
P = np.full((len(recs), len(allnames), 3), np.nan)
for i, (_, _, s) in enumerate(recs):
    for j, k in enumerate(allnames):
        if k in s: P[i, j] = s[k]
t_hdr = np.array([r[0] for r in recs]); t_bag = np.array([r[1] for r in recs])
np.savez(out, P=P, t_hdr=t_hdr, t_bag=t_bag, names=np.array(allnames))
print(len(recs), "samples,", len(allnames), "vehicles; header t", t_hdr[0], t_hdr[-1], "bag t", t_bag[0], t_bag[-1],
      "missing", int(np.isnan(P[:, :, 0]).sum()))
