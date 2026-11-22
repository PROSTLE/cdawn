"""F1 in `uavsim` (07 D204, D205): from the runner's event log only.
    python f1_checks.py <events.jsonl[.gz]> > f1_checks.txt
Prints, in runner and mission time (mission = runner - the conveyor_schedule t_start): the inject schedule and switch-offs
(`disturbance`, `switched_off`), turn_handover,
the turns the spare entered, conveyor_skip and every conveyor_skip_heard (and which line drones did not hear it before
the skipped step), conveyor_entry for the switched-off drones' steps, turns missed or withheld, ordered routes, loss
judgements (false = not a switched-off drone), runner gaps and slow steps, reports and their latency."""
import collections, gzip, json, sys
p = sys.argv[1]
ev = [json.loads(l) for l in (gzip.open(p, "rt") if p.endswith(".gz") else open(p))]
c = collections.Counter(e.get("ev") for e in ev)
t0 = next(e["t_start"] for e in ev if e.get("ev") == "conveyor_schedule" and "t_start" in e)
m = lambda t: round(t - t0, 2)  # noqa: E731
print(f"events {len(ev)}; conveyor t_start (runner) {t0}; mission = runner - t_start")
inj = [e for e in ev if e.get("ev") in ("inject_schedule", "disturbance", "switched_off")]
print("\n== inject schedule, disturbances, switch-offs", dict(collections.Counter(e["ev"] for e in inj)))
for e in inj:
    print(f"  runner {e['t']:.2f} (mission {m(e['t'])}) {e['ev']}", json.dumps({k: e[k] for k in e if k not in ('t', 'ev')})[:200])
victims = sorted({e["drone"] for e in inj if e["ev"] == "switched_off"})
print("  switched off:", victims)
th = [e for e in ev if e.get("ev") == "turn_handover"]
print("\n== turn_handover", len(th))
for e in th:
    print(f"  runner {e['t']:.2f} (mission {m(e['t'])}) step {e['step']} {e['from']} -> {e['to']}")
spare = sorted({e["to"] for e in th})
print("\n== conveyor_entry by the drones handed a turn", spare)
for e in ev:
    if e.get("ev") == "conveyor_entry" and e.get("drone") in spare:
        print(f"  runner {e['t']:.2f} (mission {m(e['t'])}) {e['drone']} entry {e['entry']}")
sk = [e for e in ev if e.get("ev") == "conveyor_skip"]
print("\n== conveyor_skip", len(sk))
for e in sk:
    print(f"  runner {e['t']:.2f} (mission {m(e['t'])})", json.dumps({k: e[k] for k in e if k not in ('t', 'ev')}),
          f"step at mission {round(e['t_step'] - t0, 2) if e['t_step'] > t0 + 100 else e['t_step']}")
for s in sk:
    j = s["step"]
    heard = {}
    for e in ev:
        if e.get("ev") == "conveyor_skip_heard" and e.get("step") == j and e["drone"] not in heard:
            heard[e["drone"]] = e["t"]
    print(f"\n== conveyor_skip_heard for step {j}: {len(heard)} drones, runner {min(heard.values()):.2f}-"
          f"{max(heard.values()):.2f} (mission {m(min(heard.values()))}-{m(max(heard.values()))})")
    for d, t in sorted(heard.items(), key=lambda x: x[1]):
        print(f"  runner {t:.2f} (mission {m(t)}) {d}")
    # drones on the line (airborne in an entry) at the skipped step's time: last state record before it
    tstep = s["t_step"]
    st = [e for e in ev if e.get("ev") == "state" and "drones" in e and e["t"] <= tstep]
    if st:
        last = st[-1]
        air = sorted(n for n, d in last["drones"].items() if d.get("phase") == "AIR")
        print(f"  airborne at runner {last['t']:.1f} (step {j} at {tstep}): {len(air)};"
              f" not heard before the step: {[n for n in air if heard.get(n, 1e9) > tstep]}")
        grd = sorted(n for n, d in last["drones"].items() if d.get("phase") != "AIR")
        print(f"  on the ground then: {grd}; of them heard: {[n for n in grd if n in heard]}")
steps = sorted({e["step"] for e in th} | {e["step"] for e in sk})
print("\n== conveyor_entry for steps", steps)
for j in steps:
    rows = [e for e in ev if e.get("ev") == "conveyor_entry" and e.get("entry") == j]
    print(f"  entry {j}: {[(e['drone'], round(e['t'], 2), m(e['t'])) for e in rows] or 'none'}")
for k in ("conveyor_turn_missed", "conveyor_turn_withheld", "conveyor_launch_held", "conveyor_early_exit",
          "conveyor_landed_out", "bridge_ordered", "bridge_none", "bridge_launch", "lost_cut_off",
          "battery_fault_detected", "runner_error"):
    print(f"{k} {c.get(k, 0)}")
for e in ev:
    if e.get("ev") in ("bridge_ordered", "conveyor_turn_missed", "conveyor_turn_withheld", "conveyor_landed_out",
                     "conveyor_launch_held"):
        print("  ", json.dumps(e)[:220])
bn = [e for e in ev if e.get("ev") == "bridge_none"]
if bn:
    print("  bridge_none by (lost, entry):", dict(collections.Counter((e.get("lost"), e.get("entry")) for e in bn)),
          "first", bn[0]["t"], "last", bn[-1]["t"])
print("\n== loss judgements")
lost = [e for e in ev if e.get("ev") == "drone_lost_detected"]
for e in lost:
    print(f"  runner {e['t']:.2f} (mission {m(e['t'])})", json.dumps({k: e[k] for k in e if k not in ('t', 'ev')})[:200])
print("  false loss alarms (not a switched-off drone):",
      len([e for e in lost if not any(v in json.dumps(e) for v in victims)]))
st = [e["t"] for e in ev if e.get("ev") == "state"]
g = sorted(((b - a, a) for a, b in zip(st, st[1:])), reverse=True)
print(f"\n== runner: {len(st)} state records {st[0]:.1f}-{st[-1]:.1f}; gaps over 1.5 s: {sum(x > 1.5 for x, _ in g)}; "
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
    print(f"  marker {k}: first report runner {v[0]} (mission {m(v[0])}) latency {v[1]} s")
for e in ev:
    if e.get("ev") == "mission_end":
        print("\nmission_end", json.dumps({k: e[k] for k in e if k in ("t", "why")}))
