"""B05 review F2: the runner after a live T_MAX_BATTERY drop, from its events log. Gaps are read between periodic
`state` records only (those with `drones`; the review: a state-transition record inside a stall would hide it).
Gate: after the drop no gap over 1.5 s. Also the `runner_slow_step` records (`sim_s`: the next tick's overrun since
07 D181), the drop's events, false loss alarms, battery-fault alarms at the drop, and every report's latency (the
review asked for the sign: -0.052 s was logged once in the combined flight).
    python stall_check.py <events.jsonl[.gz]> [limit_s]"""
import collections, gzip, json, sys

path = sys.argv[1]
limit = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5
op = gzip.open if path.endswith(".gz") else open
ev = [json.loads(x) for x in op(path, "rt")]
t0 = next(e["t_start"] for e in ev if e.get("ev") == "conveyor_schedule" and "t_start" in e)
drop = next(e for e in ev if e.get("ev") == "disturbance" and e.get("name") == "T_MAX_BATTERY")
print(f"t_start {t0}; T_MAX_BATTERY drop to {drop['value']} min at runner {drop['t']} (mission {drop.get('mission_t')})")
st = [e["t"] for e in ev if e.get("ev") == "state" and "drones" in e]
gaps = sorted(((b - a, a) for a, b in zip(st, st[1:])), reverse=True)
normal = sorted(b - a for a, b in zip(st, st[1:]))[len(st) // 2]
after = [(g, a) for g, a in gaps if a >= drop["t"] - 2.0]
print(f"periodic state records {len(st)} ({st[0]} .. {st[-1]}), median spacing {normal:.2f} s")
print("largest gaps overall:", [(round(g, 2), round(a, 1)) for g, a in gaps[:5]])
print("largest gaps from 2 s before the drop:", [(round(g, 2), round(a, 1)) for g, a in after[:5]])
over = [(round(g, 2), round(a, 1)) for g, a in after if g > limit]
print(f"gaps over {limit:g} s from the drop on: {len(over)} {over[:10]} -> {'PASS' if not over else 'FAIL'}")
slow = [e for e in ev if e.get("ev") == "runner_slow_step"]
print(f"runner_slow_step {len(slow)}; parts {dict(collections.Counter(e['part'] for e in slow))}")
for e in slow:
    if e["t"] >= drop["t"] - 2.0 and e["t"] <= drop["t"] + 30.0:
        print("  ", json.dumps(e))
if slow:
    print("  wall max", max(e["wall_s"] for e in slow), "sim_s max", max((e["sim_s"] or 0.0) for e in slow))
c = collections.Counter(e.get("ev") for e in ev)
for k in ("conveyor_tmax", "conveyor_tmax_gcs", "conveyor_land_out_planned", "conveyor_landed_out", "bridge_recalled",
          "bridge_recalled_gcs", "drone_lost_detected", "battery_fault_detected", "conveyor_turn_missed", "runner_error"):
    print(k, c.get(k, 0))
tm = [e for e in ev if e.get("ev") == "conveyor_tmax"]
print("successor starts:", sorted({e.get("successor_t0") for e in tm}, key=lambda x: (x is None, x)),
      "kinds:", sorted({e.get("kind") for e in tm}))
reps = sorted((e["marker_id"], e["latency_s"], round(e["t"] - t0, 1)) for e in ev if e.get("ev") == "gcs_report")
print("reports (marker, latency s, mission t):", reps)
print("negative latencies:", [r for r in reps if r[1] < 0], "over 10 s:", [r for r in reps if r[1] > 10])
