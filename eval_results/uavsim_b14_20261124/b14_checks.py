"""B14 pivot line in `uavsim` on the 1 km forest (FLIGHTS_PENDING row 0b), from the runner's events only (read after the
run, S17). Poses are judged separately by `tools/uavsim_bag_check.py` and `tools/uavsim_pad_check.py`.
    python b14_checks.py <events.jsonl[.gz]> > checks.txt
Prints: the schedule flown and the start-up (t_start, design_wall_s, first take-off), take-offs on the line and the
outer-search launches, reports per marker (detection -> GCS latency; inside 10 s = latency <= comms.report_deadline_s,
10 s), sites found by mission 2400 s (where the twin stops) and by the run's end, runner gaps and slow steps, loss
alarms, missed turns, battery faults, errors, and the runner's own mission_end summary. Times are mission seconds
(runner time - t_start)."""
import collections, gzip, json, sys

p = sys.argv[1]
ev = [json.loads(l) for l in (gzip.open(p, "rt") if p.endswith(".gz") else open(p))]
c = collections.Counter(e.get("ev") for e in ev)
sch = next(e for e in ev if e.get("ev") == "conveyor_schedule" and "t_start" in e)
t0 = sch["t_start"]
m = lambda t: round(t - t0, 2)  # noqa: E731
print(f"events {len(ev)}; t_start (runner) {t0}; mission = runner - t_start")
print("schedule:", json.dumps({k: sch[k] for k in ("n_slots", "n_link", "split", "covered_fraction", "period_s",
                                                    "fleet_needed", "relay_spacing_fraction", "design_wall_s",
                                                    "takeoff_s", "landing_budget_s") if k in sch}))
ent = [e for e in ev if e.get("ev") == "conveyor_entry"]
print(f"\n== line take-offs: {len(ent)}; first at mission {m(ent[0]['t']) if ent else None}, last "
      f"{m(ent[-1]['t']) if ent else None}; drones {len({e['drone'] for e in ent})}")
exc = [e for e in ev if e.get("ev") == "excursion_launch"]
print(f"== outer-search launches: {len(exc)}; drones {sorted({e.get('drone') for e in exc})}")
for e in exc:
    print(f"  mission {m(e['t'])} {e.get('drone')} " + json.dumps({k: e[k] for k in e if k not in ('t', 'ev', 'drone')})[:200])
for k in ("excursion_ordered", "excursion_to_spot", "excursion_landed_out", "excursion_none", "residual_area",
          "residual_early"):
    print(f"{k} {c.get(k, 0)}")
reps = {}
for e in ev:
    if e.get("ev") == "gcs_report" and e["marker_id"] not in reps:
        reps[e["marker_id"]] = (e["t"], e["latency_s"], e.get("t_detect"))
inside = sum(v[1] <= 10.0 for v in reps.values())
by2400 = [k for k, v in reps.items() if m(v[0]) <= 2400.0]
print(f"\n== reports: {len(reps)} markers {sorted(reps)}; inside 10 s: {inside}; reported by mission 2400 s: "
      f"{len(by2400)} (inside 10 s {sum(reps[k][1] <= 10.0 for k in by2400)})")
for k, v in sorted(reps.items(), key=lambda kv: kv[1][0]):
    print(f"  marker {k}: detected mission {m(v[2]) if v[2] else None}, reported mission {m(v[0])}, latency {v[1]} s")
print()
for k in ("conveyor_turn_missed", "conveyor_turn_withheld", "conveyor_launch_held", "conveyor_landed_out",
          "drone_lost_detected", "battery_fault_detected", "runner_error", "runner_slow_step", "bridge_ordered",
          "safety_intervention", "sortie_end"):
    print(f"{k} {c.get(k, 0)}")
slow = [e for e in ev if e.get("ev") == "runner_slow_step"]
if slow:
    w = sorted(slow, key=lambda e: -e["wall_s"])
    print("  slowest steps (wall s, part, mission):", [(e["wall_s"], e.get("part"), m(e["t"])) for e in w[:5]])
    print("  slow steps by part:", dict(collections.Counter(e.get("part") for e in slow)))
st = [e["t"] for e in ev if e.get("ev") == "state"]
g = sorted(((b - a, a) for a, b in zip(st, st[1:])), reverse=True)
print(f"state records {len(st)}; largest gaps (sim s, at mission): {[(round(d, 2), m(a)) for d, a in g[:3]]}")
se = [e for e in ev if e.get("ev") == "sortie_end"]
if se:
    print(f"sortie_end: {len(se)}; longest {max(e.get('duration_s', 0) for e in se)} s; how "
          f"{dict(collections.Counter(e.get('how') for e in se))}")
end = [e for e in ev if e.get("ev") == "mission_end"]
if end:
    e = end[-1]
    print(f"\n== mission_end at mission {m(e['t'])}: " + json.dumps({k: e[k] for k in e if k not in ('t', 'ev')},
                                                                     default=str)[:1500])
