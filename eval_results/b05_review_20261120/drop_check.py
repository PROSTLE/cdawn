"""Reviewer (B05 review 2026-11-20), no project code: the combined flight's spare landing against its own reserved
apron window, and gimbal_11's path past its pad at the T_MAX_BATTERY drop, from the runner's events log.
usage: python -I drop_check.py <events.jsonl.gz> <manifest.json> <fence_west_x>"""
import json, gzip, sys
ev = [json.loads(l) for l in gzip.open(sys.argv[1], "rt")]
man = json.load(open(sys.argv[2]))
west = float(sys.argv[3])
pads = {v["name"]: tuple(v["spawn"]["enu"][:2]) for v in man["vehicles"]}
rc = next(e for e in ev if e.get("ev") == "bridge_recalled")
dis = next(e for e in ev if e.get("ev") == "statustext" and e.get("drone") == rc["drone"] and e["t"] > rc["t"]
           and "Disarming" in e.get("text", ""))
hold = rc["t_land"] - rc["t_desc"]
print(f"spare {rc['drone']}: scheduled descent {rc['t_desc']} (runner s), reserved window ends {rc['t_land']} "
      f"(hold {hold:.1f} s), disarm {dis['t']}")
print(f"  scheduled descent -> disarm {dis['t'] - rc['t_desc']:.2f} s; disarm {rc['t_land'] - dis['t']:.2f} s before the "
      f"window ends; restated tripwire (hold - 2 s) {hold - 2:.1f} s; the 45 m conveyor's: 36.5 - 2 = 34.5 s")
drop = next(e["t"] for e in ev if e.get("ev") == "disturbance" and e.get("name") == "T_MAX_BATTERY")
name = "ardupilot_iris_gimbal_11"
px, py = pads[name]
snaps = [(e["t"], e["drones"][name]["pos"]) for e in ev if e.get("ev") == "state" and "drones" in e
         and name in e["drones"] and drop - 6 <= e["t"] <= drop + 30]
for t, p in snaps:
    print(f"  {t:8.2f}  x {p[0]:8.2f}  y {p[1]:6.2f}  z {p[2]:5.2f}  west of its pad by {px - p[0]:6.2f} m")
far = min(snaps, key=lambda s: s[1][0])
past = px - far[1][0]
print(f"{name}: pad x {px}; furthest west x {far[1][0]} at {far[0]} ({past:.1f} m west of its pad, "
      f"{far[1][0] - west:.2f} m inside the fence at x = {west})")
wmost = min(p[0] for p in pads.values())
print(f"estimate, not measured: the same {past:.1f} m from the westmost pad column (x {wmost}) ends at x "
      f"{wmost - past:.1f}, {west - (wmost - past):+.1f} m against the fence (negative = inside)")
