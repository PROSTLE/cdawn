"""B05 Flight 1 in `uavsim` (07 D195, D196, D198): from the runner's event log only.
    python flight1_checks.py <events.jsonl[.gz]> [victim] > flight1_checks.txt
Prints: the blackout window and the switch-off (runner and mission time), missed turns, rejoins and bridges (ordered,
replaced, taken, launch, down), lost_cut_off, bridge_none by entry, turn_handover, loss judgements (false = not the
switched-off drone), runner gaps (state) and runner_slow_step over 1 s, reports and their latency."""
import collections, gzip, json, sys
p = sys.argv[1]
victim = sys.argv[2] if len(sys.argv) > 2 else "ardupilot_iris_gimbal_16"
ev = [json.loads(l) for l in (gzip.open(p, "rt") if p.endswith(".gz") else open(p))]
c = collections.Counter(e.get("ev") for e in ev)
sch = [e for e in ev if e.get("ev") == "conveyor_schedule" and "t_start" in e]
t0 = sch[0]["t_start"] if sch else 0.0
m = lambda t: round(t - t0, 1)
print(f"events {len(ev)}; conveyor t_start (runner) {t0}; mission = runner - t_start")
for e in ev:
    if e.get("ev") == "disturbance":
        print("disturbance", json.dumps({k: e[k] for k in e if k not in ("ev",)})[:200])
print("\n== missed turns (conveyor_turn_missed)", c.get("conveyor_turn_missed", 0))
for e in ev:
    if e.get("ev") == "conveyor_turn_missed":
        print(f"  runner {e['t']:.1f} (mission {m(e['t'])}) {e['drone']} entry {e['entry']}")
print("\n== ordered routes (bridge_ordered; rejoin = the owner flies its own missed entry)", c.get("bridge_ordered", 0))
for e in ev:
    if e.get("ev") == "bridge_ordered":
        kind = "REJOIN" if e.get("rejoin") else "BRIDGE"
        print(f"  runner {e['t']:.1f} {kind} {e['drone']} entry {e['entry']} lost {e['lost']} slot {e['slot']} "
              f"t0 {e['t0']} join {e['t_join']} leave {e['t_leave']} land {e['t_land']} z {e['z']} z_relay {e['z_relay']}")
for k in ("bridge_replaced", "bridge_replaced_taken", "bridge_replace_failed", "bridge_taken", "bridge_refused",
          "bridge_launch", "bridge_down", "bridge_recalled", "bridge_recalled_gcs", "bridge_dropped"):
    rows = [e for e in ev if e.get("ev") == k]
    print(f"\n== {k}", len(rows))
    for e in rows:
        extra = {x: e[x] for x in ("drone", "entry", "by", "t_join", "t_leave", "t_land", "rejoin") if x in e}
        print(f"  runner {e['t']:.1f} (mission {m(e['t'])}) {extra}")
print("\n== lost_cut_off / _end")
for e in ev:
    if e.get("ev") in ("lost_cut_off", "lost_cut_off_end"):
        print(f"  runner {e['t']:.1f} (mission {m(e['t'])}) {e['ev']} {e['drone']}")
bn = [e for e in ev if e.get("ev") == "bridge_none"]
print("\n== bridge_none", len(bn), "by (lost, entry):",
      dict(collections.Counter((e["lost"].replace("ardupilot_iris_gimbal_", "g"), e["entry"]) for e in bn)))
if bn:
    print("   first", bn[0]["t"], "last", bn[-1]["t"])
th = [e for e in ev if e.get("ev") == "turn_handover"]
print("\n== turn_handover", len(th))
for e in th:
    print(f"  runner {e['t']:.1f} (mission {m(e['t'])}) step {e['step']} {e['from']} -> {e['to']}")
print("\n== loss judgements")
lost = [e for e in ev if e.get("ev") == "drone_lost_detected"]
for e in lost:
    print(f"  runner {e['t']:.1f} (mission {m(e['t'])})", json.dumps({k: e[k] for k in e if k not in ('t', 'ev')})[:200])
for e in ev:
    if e.get("ev") == "drone_recovered":
        print(f"  recovered runner {e['t']:.1f}", json.dumps({k: e[k] for k in e if k not in ('t', 'ev')})[:160])
false = [e for e in lost if victim not in json.dumps(e)]
print("  false loss alarms (not the switched-off drone):", len(false))
st = [e["t"] for e in ev if e.get("ev") == "state"]
if len(st) > 1:
    g = sorted(((b - a, a) for a, b in zip(st, st[1:])), reverse=True)
    print(f"\n== runner: {len(st)} state records {st[0]:.1f}-{st[-1]:.1f}; gaps over 1 s: {sum(x > 1 for x, _ in g)}; "
          f"largest {[(round(x, 2), round(a, 1)) for x, a in g[:5]]}")
slow = [e for e in ev if e.get("ev") == "runner_slow_step"]
if slow:
    print(f"   runner_slow_step {len(slow)}, parts {dict(collections.Counter(e['part'] for e in slow))}, "
          f"wall max {max(e['wall_s'] for e in slow)}, sim_s max {max(e['sim_s'] for e in slow)}")
reps = {}
for e in ev:
    if e.get("ev") == "gcs_report" and e["marker_id"] not in reps:
        reps[e["marker_id"]] = (round(e["t"], 1), e["latency_s"])
print(f"\n== reports: {len(reps)} markers {sorted(reps)}; inside 10 s: {sum(v[1] <= 10 for v in reps.values())}")
for k, v in sorted(reps.items()):
    print(f"  marker {k}: first report runner {v[0]} latency {v[1]} s")
for k in ("conveyor_early_exit", "conveyor_landed_out", "conveyor_turn_withheld", "battery_fault_detected", "runner_error",
          "mission_end", "switch_off_route"):
    print(k, c.get(k, 0))
for e in ev:
    if e.get("ev") in ("mission_end", "switch_off_route", "conveyor_landed_out"):
        print(" ", json.dumps(e)[:240])
