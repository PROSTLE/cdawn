"""Rebuild the scouting flight's 16-drone uavsim manifest from flight 1's 8-drone one.

Same generator formulas (allocator yaw = heading to ROI centre, flat-earth enu_to_geo,
ports +10 per instance); `created` is searched between `up` start and runner start;
the result must reproduce manifest_sha256 recorded in the run's provenance event.
"""
import copy, hashlib, json, math, sys
src, out, want = sys.argv[1], sys.argv[2], sys.argv[3]
R = float(sys.argv[4])
m = json.load(open(src))
o = m["world"]["origin"]
def geo(x, y):
    lat0 = math.radians(o["latitude_deg"])
    return (o["latitude_deg"] + math.degrees(y / R), o["longitude_deg"] + math.degrees(x / (R * math.cos(lat0))))
pads = [(-356 - 6 * (i // 6), -15 + 6 * (i % 6)) for i in range(16)]
tmpl = m["vehicles"][7]
vs = []
for i in range(16):
    if i < 8:
        vs.append(m["vehicles"][i]); continue
    s = json.dumps(tmpl).replace("ardupilot_iris_gimbal_7", f"ardupilot_iris_gimbal_{i}")
    v = json.loads(s)
    x, y = pads[i]
    v["index"] = i; v["sysid"] = i + 1
    lat, lon = geo(x, y)
    v["spawn"] = {"enu": [float(x), float(y), 0.195, 0.0, 0.0, math.atan2(-y, -x)], "geo": [round(lat, 8), round(lon, 8)]}
    e = v["endpoints"]
    e["sysid"] = i + 1; e["sitl_instance"] = i; e["fdm_udp"] = 9002 + 10 * i
    e["sitl_tcp"] = f"tcp:127.0.0.1:{5760 + 10 * i}"
    e["mavlink"] = f"udp:127.0.0.1:{14650 + 10 * i}"; e["mavlink_udp"] = f"udpin:127.0.0.1:{14650 + 10 * i}"
    vs.append(v)
# sanity: formulas reproduce drones 0-7 exactly
for i in range(8):
    x, y = pads[i]; lat, lon = geo(x, y)
    assert m["vehicles"][i]["spawn"]["enu"][:2] == [x, y] and m["vehicles"][i]["spawn"]["enu"][5] == math.atan2(-y, -x)
    assert m["vehicles"][i]["spawn"]["geo"] == [round(lat, 8), round(lon, 8)], i
m["vehicles"] = vs
m["ready"] = {v["name"]: True for v in vs}
for hh, mm in [(h, mi) for h in (7, 8) for mi in range(60)]:
    for ss in range(60):
        m["created"] = f"2026-11-17T{hh:02d}:{mm:02d}:{ss:02d}+0000"
        txt = json.dumps(m, indent=2) + "\n"
        if hashlib.sha256(json.dumps(m, sort_keys=True, default=str).encode()).hexdigest() == want:
            open(out, "w").write(txt); print("MATCH", m["created"]); sys.exit(0)
print("no match"); sys.exit(1)
