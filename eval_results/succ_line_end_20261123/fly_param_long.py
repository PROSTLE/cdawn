"""Evaluator-parameter tests in the twin (R_COMM, R_SAFE, T_MAX_BATTERY), at the start of a run and changed mid-run.

Each case is set up as the console's New run sets it up (`cdawn.server.app.console_run`: conveyor mode, fleet =
analyser's fleet_needed + console.spares), then flown to the end of the mission with the batch driver's loop, the
mid-run change applied at its time through `Simulation.set_param` (the panel's path). Writes <out>/<case>.json.

    python fly_param.py <repo> <case> <out>

Copy for 07 D211 (eval_results/succ_line_end_20261123): the mission runs to DUR seconds (environment, default 4200) so
a successor line that flies after the old line end is flown to its last landing; otherwise `fly_param.py` unchanged.
"""
import json, math, os, sys, time, traceback
from pathlib import Path

REPO = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(REPO))
CASE, OUT = sys.argv[2], Path(sys.argv[3]).resolve()
OUT.mkdir(parents=True, exist_ok=True)

SEED = int(sys.argv[4]) if len(sys.argv) > 4 else 1   # optional 4th argument: the world seed
CASES = {   # start params (R_COMM m, R_SAFE m, T_MAX min), mid-run changes [(t s, name, value)]
    "A1_base_50_20_20":   ((50, 20, 20), []),
    "A2_rsafe15":         ((50, 15, 20), []),
    "A3_rsafe25_rc50":    ((50, 25, 20), []),
    "A4_rsafe25_rc100":   ((100, 25, 20), []),
    "A5_rc100":           ((100, 20, 20), []),
    "A6_tmax10":          ((50, 20, 10), []),
    "A7_rsafe10":         ((50, 10, 20), []),
    "A8_rsafe21_rc50":    ((50, 21, 20), []),
    "B1_tmax20to15":      ((50, 20, 20), [(300, "t_max_battery_min", 15)]),
    "B2_tmax20to10":      ((50, 20, 20), [(300, "t_max_battery_min", 10)]),
    "B3_rsafe20to15":     ((50, 20, 20), [(300, "r_safe", 15)]),
    "B4_rsafe20to25":     ((50, 20, 20), [(300, "r_safe", 25)]),
    "B5_rcomm50to100":    ((50, 20, 20), [(300, "r_comm", 100)]),
    "B6_rcomm50to30":     ((50, 20, 20), [(300, "r_comm", 30)]),
    "B7_rcomm100to50":    ((100, 20, 20), [(300, "r_comm", 50)]),
    "B8_rsafe20to25_rc100": ((100, 20, 20), [(300, "r_safe", 25)]),
    # added by the B11 worker (2026-11-21): the start-of-run ceiling a mid-run T_MAX drop can reach
    "A9_tmax15":          ((50, 20, 15), []),
    "A10_tmax12":         ((50, 20, 12), []),
    # Part 2.5 round 1 (B11 worker): a rise, two changes in one run, a change undone, a change near the line end
    "C1_tmax15to20":      ((50, 20, 15), [(300, "t_max_battery_min", 20)]),
    "C2_rc100_then_tmax15": ((50, 20, 20), [(300, "r_comm", 100), (600, "t_max_battery_min", 15)]),
    "C3_rc30_then_rc50":  ((50, 20, 20), [(300, "r_comm", 30), (900, "r_comm", 50)]),
    "C4_tmax15_at1500":   ((50, 20, 20), [(1500, "t_max_battery_min", 15)]),
    "C5_rsafe15_then_rc30": ((50, 20, 20), [(300, "r_safe", 15), (900, "r_comm", 30)]),
    # Part 2.5 round 4 (B11 worker): starts the console refused before 07 D209 (no line at the start's R_COMM)
    "A11_rc40":           ((40, 20, 20), []),
    "A12_rc30":           ((30, 20, 20), []),
    "A13_rc30_rsafe15":   ((30, 15, 20), []),
    "A14_rc40_tmax10":    ((40, 20, 10), []),
    "A15_tmax8":          ((50, 20, 8), []),
    # B11 merge (07 D210): R_SAFE starts main refused (07 D200) that 07 D209 now starts on a line built for 55 / 60 m
    "A16_rsafe27_rc50":   ((50, 27, 20), []),
    "A17_rsafe30_rc50":   ((50, 30, 20), []),
}

(rc, rs, tm), changes = CASES[CASE]
TAG = CASE if SEED == 1 else f"{CASE}_s{SEED}"   # seed 1 keeps the plain name, as in the first local batch
rec = {"case": CASE, "tag": TAG, "seed": SEED, "start": {"R_COMM": rc, "R_SAFE": rs, "T_MAX_BATTERY": tm},
       "changes": [{"t": t, "name": n, "value": v} for t, n, v in changes]}
t0w = time.time()
try:
    from cdawn.server.app import console_run
    from cdawn.twin.sim import Simulation
    from cdawn.eval.metrics import from_logs
    params = {"R_COMM": rc, "R_SAFE": rs, "T_MAX_BATTERY": tm}
    try:
        run = console_run({"scenario": "uavsim_forest_500", "seed": SEED, "params": params})
        rec["fleet"] = run["fleet"]
        run["overrides"].setdefault("mission", {})["duration_s"] = float(os.environ.get("DUR", "4200"))
        sim = Simulation("uavsim_forest_500", seed=run["seed"], fleet=run["fleet"], params_override=params,
                         overrides=run["overrides"], log_dir=str(OUT / "logs" / TAG))
    except Exception as e:                      # the console refuses the run, or the twin cannot build it
        rec["refused"] = f"{type(e).__name__}: {e}"
        raise SystemExit
    sched = sorted(changes)
    k = 0
    while sim.t < sim.duration - 1e-9:
        while k < len(sched) and sim.t >= sched[k][0]:
            t, n, v = sched[k]
            rec.setdefault("applied", []).append({"t": round(sim.t, 2), "name": n, "got": sim.set_param(n, float(v))})
            k += 1
        sim.step()
    fin = sim.finish()
    sc = sim.sc
    m = from_logs(sim.rec.events, sim.rec.judge, sc.section("scoring"), list(sc.get("sites.types")),
                  sc.num("comms.report_deadline_s"))
    rec["metrics"] = m
    rec["metric_keys"] = sorted(m)
    rec["min_sep_m"] = None if math.isinf(sim.min_sep) else round(sim.min_sep, 2)
    ev = sim.rec.events
    viol = [j for j in sim.rec.judge if j.get("ev") == "separation_violation"]
    rec["sep_violations"] = len(viol)
    rec["sep_violation_detail"] = {"first_t": viol[0]["t"] if viol else None, "last_t": viol[-1]["t"] if viol else None,
                                   "worst_d": min((j["d"] for j in viol), default=None),
                                   "r_safe_at_worst": min(viol, key=lambda j: j["d"])["r_safe"] if viol else None}
    ann = [e for e in ev if e.get("ev") == "conveyor_change_announced"]
    rec["announced"] = [{k2: e.get(k2) for k2 in ("t", "r_comm_m", "r_safe_m", "last_entry", "successor_t0")} for e in ann]
    entries = [e["t"] for e in ev if e.get("ev") == "conveyor_entry"]
    rec["launches"] = len(entries)
    tc = changes[0][0] if changes else None
    if tc is not None:
        rec["launches_after_change"] = sum(1 for t in entries if t > tc)
        rec["last_launch_t"] = max(entries) if entries else None
    rec["first_launch_t"] = min(entries) if entries else None
    kinds = {}
    for e in ev:
        kinds[e.get("ev")] = kinds.get(e.get("ev"), 0) + 1
    rec["event_counts"] = {k2: kinds[k2] for k2 in sorted(kinds) if k2 not in ("state", "topology")}
    rec["sim_t_end"] = round(sim.t, 1)
    rec["last_sortie_end_t"] = max((j["t"] for j in sim.rec.judge if j.get("ev") == "sortie"), default=None)
    rec["run_dir"] = os.path.relpath(str(fin.get("run_dir")))   # relative: the repo is public
except SystemExit:
    pass
except Exception as e:
    rec["crash"] = f"{type(e).__name__}: {e}"
    rec["traceback"] = traceback.format_exc()[-3000:]
rec["wall_s"] = round(time.time() - t0w, 1)
(OUT / f"{TAG}.json").write_text(json.dumps(rec, indent=1, default=str))
print(TAG, "done", rec.get("refused") or rec.get("crash") or f"sep_viol={rec.get('sep_violations')} min_sep={rec.get('min_sep_m')}")
