"""Does the panel's Battery drain (x3) leave the conveyor safe? Twin, uavsim_forest_500, conveyor, the console's
fleet, R_COMM 50 and 100, seed 1: at 600 s the first airborne drone on station gets the console's drain factor
(console.battery_fault_multiplier) through `Simulation.battery_fault`, as the panel button does; flown until every
drone is home. With `fresh` as a second argument the drone is the one that reached its slot last (a drain early in
its sortie, so it must leave the line off its schedule). Prints that drone's story and the hard-constraint counts (metrics.py).
    python eval_results/b06_20261120/battery_drain_check.py <out dir> [fresh]"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from cdawn.config import load_scenario  # noqa: E402
from cdawn.eval.metrics import from_logs  # noqa: E402
from cdawn.server.app import console_run  # noqa: E402
from cdawn.twin.sim import Simulation  # noqa: E402

out = Path(sys.argv[1])
FRESH = len(sys.argv) > 2 and sys.argv[2] == "fresh"
lines = []
for rc in (50.0, 100.0):
    run = console_run({"scenario": "uavsim_forest_500", "seed": 1, "fleet": None, "params": {"R_COMM": rc}})
    s = Simulation("uavsim_forest_500", seed=run["seed"], fleet=run["fleet"], overrides=run["overrides"],
                   params_override={"R_COMM": rc}, log_dir=out / "logs")
    mult = float(s.sc.num("console.battery_fault_multiplier"))
    while s.t < 600.0:
        s.step()
    working = [n for n, v in s.vehicles.items() if v.alive and not v.on_ground and s.agents[n].state == "WORKING"]
    if FRESH:                                    # the one whose sortie started last: most of its turn still ahead
        working.sort(key=lambda n: -(s.vehicles[n].sortie_start or 0.0))
    victim = working[0]
    started = s.vehicles[victim].sortie_start
    s.battery_fault(victim, mult)
    t_end = max(s.duration, (s.conveyor.last_landing_s() or 0.0) + 30.0)
    while s.t < t_end:
        s.step()
    s.finish()
    ev = [json.loads(x) for x in (s.run_dir / "events.jsonl").read_text().splitlines()]
    jd = [json.loads(x) for x in (s.run_dir / "judge.jsonl").read_text().splitlines()]
    sc = load_scenario("uavsim_forest_500")
    m = from_logs(ev, jd, sc.section("scoring"), list(sc.get("sites.types")), sc.num("comms.report_deadline_s"))
    story = [e for e in ev if e.get("drone") == victim and e.get("ev") == "state" and "from" in e and 590 < e["t"] < 1300]
    story += [e for e in ev if e.get("drone") == victim and e.get("ev") in (
        "battery_fault_detected", "conveyor_early_exit", "conveyor_battery_short", "sortie_end", "role_change",
        "drone_lost_detected")]
    story += [e for e in ev if e.get("ev") == "battery_fault_detected" and e.get("drone") != victim]
    v = s.vehicles[victim]
    lines.append(f"R_COMM {rc:.0f}, fleet {len(s.vehicles)}, drain x{mult} on {victim} at 600.0 s (on station, sortie started {started:.1f} s)")
    lines += ["  " + json.dumps({k: e[k] for k in e if k not in ("ev",)} | {"ev": e["ev"]})[:220] for e in story[:12]]
    lines.append(f"  {victim}: alive {v.alive}, on ground {v.on_ground}, "
                 f"{'home on its pad' if v.on_ground and ((v.pos[0]-v.pad[0])**2 + (v.pos[1]-v.pad[1])**2) ** 0.5 < 0.5 else 'not on its pad'}, "
                 f"battery {v.battery.fraction:.3f}")
    lines.append("  " + json.dumps({k: m.get(k) for k in ("sites_found", "sites_spawned", "in_deadline", "connectivity",
                 "separation_violations", "collisions", "geofence_exits", "out_of_charge", "longest_sortie_s",
                 "sortie_overtime", "recovery_mean_s")}))
text = "\n".join(lines) + "\n"
(out / "battery_drain_check.txt").write_text(text)
print(text)
