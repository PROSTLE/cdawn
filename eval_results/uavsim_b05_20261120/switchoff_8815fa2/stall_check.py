"""B05: the switch-off re-flight's runner, after 07 D178: `runner_slow_step` events, `state` gaps (largest after the loss),
loss / turn / bridge / land-out events, reports.   python stall_check.py <events.jsonl> > flight_8815fa2/stall_check.txt"""
import json, sys, collections
ev = [json.loads(l) for l in open(sys.argv[1])]
t0 = next(e["t_start"] for e in ev if e.get("ev") == "conveyor_schedule" and "t_start" in e)
c = collections.Counter(e.get("ev") for e in ev)
loss = next(e for e in ev if e.get("ev") == "disturbance" and e.get("kind") == "uav_failure")
print("t_start", t0, "switch-off runner", loss["t"], "mission", loss["mission_t"])
slow = [e for e in ev if e.get("ev") == "runner_slow_step"]
print("runner_slow_step", len(slow), "parts", dict(collections.Counter(e["part"] for e in slow)), "wall max",
      max(e["wall_s"] for e in slow), "sim_s max", max(e["sim_s"] for e in slow), "first", slow[0]["t"], "last", slow[-1]["t"])
print("over 2 s wall:", [(e["t"], e["wall_s"]) for e in slow if e["wall_s"] > 2])
st = [e["t"] for e in ev if e.get("ev") == "state"]
g = sorted(((b - a, a) for a, b in zip(st, st[1:])), reverse=True)
print("state", len(st), st[0], st[-1], "largest gaps", [(round(x, 2), round(a, 1)) for x, a in g[:6]], "over 3 s", sum(x > 3 for x, _ in g))
print("largest after the loss", [(round(x, 2), round(a, 1)) for x, a in g if a >= loss["t"]][:3])
for k in ["drone_lost_detected", "drone_recovered", "conveyor_turn_missed", "conveyor_early_exit", "bridge_none", "bridge_ordered",
          "bridge_taken", "conveyor_landed_out", "gcs_report", "detection", "conveyor_takeoff_late", "runner_error", "battery_fault_detected"]:
    print(k, c.get(k, 0))
for e in ev:
    if e.get("ev") in ("drone_lost_detected", "drone_recovered", "conveyor_turn_missed", "switch_off_route", "conveyor_landed_out", "mission_end"):
        print(json.dumps(e)[:220])
reps = {e["marker_id"]: e["latency_s"] for e in ev if e.get("ev") == "gcs_report"}
print("markers reported", sorted(reps), "latency >10 s:", {k: v for k, v in reps.items() if v > 10})
