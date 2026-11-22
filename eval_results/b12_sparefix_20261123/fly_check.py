"""07 D212 checks (fly_late.py with three additions): `fleet_extra` spares beyond the console's fleet, several
`late:` items joined by `+` in one profile, and the record keeps the end-of-mission `home` list and every bridge and
sweep event with its time. Was: Brief B12 gate flights in the twin: one case, one seed, with or without the residual search (07 D211).

Set up as the console's New run (`cdawn.server.app.console_run`: conveyor mode, fleet = analyser's fleet_needed +
console.spares), as B11's `fly_param.py`; a disturbance profile from `scenarios/eval_profiles.yaml` flown varied by the
seed (`batch.vary_schedule`, so `fail1` loses a different drone at a different time per seed); mid-run panel changes
through `Simulation.set_param`. Flown to `mission.duration_s`. Writes <out>/<tag>.json.

    python fly_b12.py <repo> <case> <seed> <out> <on|off|base> [profile]

`off` flies with `policy.residual: false`. The before column is this script run on the code before B12
(a checkout of `prostle-main`, f6d5fe4), which has no such key; G2 compares the two event for event (`event_sha256`). The record
keeps every site and whether the GCS had it before mission end; `summarise.py` says which lay outside the plan's
reach (`residual.uncovered` of the start schedule)."""
import hashlib, json, math, os, sys, time, traceback
from pathlib import Path

REPO = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(REPO))
CASE, SEED, OUT, MODE = sys.argv[2], int(sys.argv[3]), Path(sys.argv[4]).resolve(), sys.argv[5]
PROFILE = sys.argv[6] if len(sys.argv) > 6 else "baseline"
EXTRA = int(sys.argv[7]) if len(sys.argv) > 7 else 0
OUT.mkdir(parents=True, exist_ok=True)
CASES = {   # start params (R_COMM m, R_SAFE m, T_MAX min), mid-run changes [(t s, name, value)]
    "D50": ((50, 20, 20), []),
    "D100": ((100, 20, 20), []),
    "D75": ((75, 20, 20), []),
    "T15": ((50, 20, 15), []),
    "S25": ((50, 25, 20), []),
    "C_rc100to50": ((100, 20, 20), [(600, "r_comm", 50)]),
    "C_tmax20to15": ((50, 20, 20), [(600, "t_max_battery_min", 15)]),
}
(rc, rs, tm), changes = CASES[CASE]
TAG = f"{CASE}_{PROFILE.replace(':','-')}_s{SEED}_{MODE}" + (f"_f+{EXTRA}" if EXTRA else "")
rec = {"case": CASE, "profile": PROFILE, "seed": SEED, "mode": MODE, "tag": TAG,
       "start": {"R_COMM": rc, "R_SAFE": rs, "T_MAX_BATTERY": tm},
       "changes": [{"t": t, "name": n, "value": v} for t, n, v in changes]}
t0w = time.time()
try:
    import yaml
    from cdawn.server.app import console_run
    from cdawn.twin.sim import Simulation
    from cdawn.eval.metrics import from_logs
    from cdawn.eval.batch import _apply, vary_schedule
    from cdawn.config.loader import SCENARIOS_DIR
    params = {"R_COMM": rc, "R_SAFE": rs, "T_MAX_BATTERY": tm}
    run = console_run({"scenario": "uavsim_forest_500", "seed": SEED, "params": params})
    run["fleet"] = run["fleet"] + EXTRA
    rec["fleet"] = run["fleet"]
    ov = json.loads(json.dumps(run["overrides"]))
    if MODE == "off":                           # "on" and "base" fly the scenario as it is
        ov.setdefault("policy", {})["residual"] = False
    sim = Simulation("uavsim_forest_500", seed=run["seed"], fleet=run["fleet"], params_override=params,
                     overrides=ov, log_dir=False)
    if PROFILE.startswith("late:"):
        late = []
        for item in PROFILE.split("+"):
            _, T, ROLE, U = item.split(":")
            late.append({"t": float(T), "cmd": "fail", "role": ROLE, "pick_u": float(U)})
    else:
        late = vary_schedule(yaml.safe_load((SCENARIOS_DIR / "eval_profiles.yaml").read_text())[PROFILE] or [], SEED)
    sched = [{"t": t, "cmd": "set_param", "name": n, "value": v} for t, n, v in changes] + late
    sched.sort(key=lambda s: s["t"])
    rec["schedule_flown"] = sched
    k = 0
    while sim.t < sim.duration - 1e-9:
        while k < len(sched) and sim.t >= sched[k]["t"]:
            _apply(sim, sched[k])
            k += 1
        sim.step()
    fin = sim.finish()
    sc = sim.sc
    m = from_logs(sim.rec.events, sim.rec.judge, sc.section("scoring"), list(sc.get("sites.types")),
                  sc.num("comms.report_deadline_s"))
    rec["metrics"] = m
    rec["min_sep_m"] = None if math.isinf(sim.min_sep) else round(sim.min_sep, 2)
    ev = sim.rec.events
    # G2: the flight event for event, without wall-clock or provenance fields
    def strip(e):
        return {k2: v for k2, v in e.items() if k2 not in ("wall_s", "code_version", "wall", "run_dir", "started",
                                                           "scenario_sha256", "world_fingerprint", "git", "dirty",
                                                           "params_path", "scenario_sources", "wall_start_utc")}
    h = hashlib.sha256()
    for e in ev:
        h.update(json.dumps(strip(e), sort_keys=True, default=str).encode())
    for j in sim.rec.judge:
        h.update(json.dumps(strip(j), sort_keys=True, default=str).encode())
    rec["event_sha256"] = h.hexdigest()
    rec["n_events"] = len(ev)
    rec["residual_events"] = [e for e in ev if str(e.get("ev", "")).startswith(("excursion", "residual"))]
    # for the analysis after the flight (never read by the autonomy): every site, spawned or not, and the ones the
    # GCS had before mission end (metrics' own matcher); `summarise.py` finds which lay outside the plan's reach
    from cdawn.eval import metrics as mt
    lm = mt.LiveMetrics(sc.section("scoring"), list(sc.get("sites.types")), sc.num("comms.report_deadline_s"))
    for j in sim.rec.judge:
        lm.judge(j)
    for e in ev:
        lm.event(e)
    found = {x["match"] for x in lm.match() if x.get("match") is not None}
    spawned = {j["index"]: j["t"] for j in sim.rec.judge if j.get("ev") == "site_spawned"}
    rec["sites"] = [{"index": j["index"], "xy": j["xy"], "spawn_t": spawned.get(j["index"]),
                     "found": j["index"] in found} for j in sim.rec.judge if j.get("ev") == "site_layout"]
    rec["fault_events"] = [e for e in ev if str(e.get("ev", "")).startswith(("bridge", "switch", "conveyor_loss", "lost", "fail", "skip", "turn_hand"))]
    rec["mission_end_home"] = next((e.get("home") for e in ev if e.get("ev") == "mission_end"), None)
    rec["bridge_sweep_events"] = [e for e in ev if str(e.get("ev", "")).startswith(("bridge_ordered", "bridge_taken",
                                  "excursion_ordered", "excursion_dropped", "excursion_taken", "excursion_launch",
                                  "excursion_landed_out", "excursion_down", "drone_lost", "conveyor_lost"))]
    rec["landed_out"] = [e["drone"] for e in ev if e.get("ev") in ("conveyor_landed_out", "excursion_landed_out")]
except Exception as e:
    rec["crash"] = f"{type(e).__name__}: {e}"
    rec["traceback"] = traceback.format_exc()[-3000:]
rec["wall_s"] = round(time.time() - t0w, 1)
(OUT / f"{TAG}.json").write_text(json.dumps(rec, indent=1, default=str))
m = rec.get("metrics", {})
print(TAG, "done", rec.get("crash") or f"found={m.get('sites_found')} conn={m.get('connectivity')} "
      f"sepv={m.get('separation_violations')} min_sep={rec.get('min_sep_m')} wall={rec['wall_s']}")
