"""T3/T5 harness (final_twin_20261129): h1km/fly.py with two additions, nothing else changed: the overrides JSON may
carry "params" (evaluator values at the start: R_SAFE m, T_MAX_BATTERY min; R_COMM stays the positional argument), and
the record keeps the twin's `mission_not_possible` event (07 D238: no line flies at the start) and the network summary.

Original docstring follows.
One twin flight on the 1 km mirror (brief B13 step 5), as `cdawn.eval.batch.run_one` flies a job, plus the fence
margin (closest any airborne drone came to the twin's geofence, `Airspace.fence_box`, the box the twin judges exits
against), sampled every step. Twin only: no `uavsim` number comes out of this.

    python fly.py <repo> <mode> <R_COMM> <seed> <profile> <out dir> [overrides JSON]

<mode>: `conveyor` (policy.mode conveyor: the line in the sweep band, 07 D220, with B12's residual sweep) or `frontier`
(the planner the GCS falls back to when no line can be designed). Fleet 24 (every pad, the most the organisers' apron
holds), seeds varied as B04's (`--vary`: take-off delays, dead time, the loss time and the drone lost). Writes
<out>/<mode>_<profile>_r<R_COMM>_s<seed>.json; a record already there is not flown again. Logs go to
runs/km1000/<tag>/ (gitignored), one folder per flight (07 change log 2026-11-22: folders named by the second collide).
"""
import json, math, sys, time, traceback
from pathlib import Path

REPO = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(REPO))
MODE, RC, SEED, PROFILE, OUT = sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), sys.argv[5], Path(sys.argv[6])
EXTRA = json.loads(sys.argv[7]) if len(sys.argv) > 7 else {}
SCEN, FLEET = "uavsim_forest_1000", int(EXTRA.get("fleet", 24))   # fleet curve: {"fleet": N}
TAG = f"{MODE}_{PROFILE}_r{RC:g}_s{SEED}" + (f"_n{FLEET}" if FLEET != 24 else "") + (f"_{EXTRA['tag']}" if EXTRA.get("tag") else "")
OUT.mkdir(parents=True, exist_ok=True)
dest = OUT / f"{TAG}.json"
if dest.exists():
    sys.exit(0)
rec = {"tag": TAG, "mode": MODE, "R_COMM": RC, "seed": SEED, "profile": PROFILE, "fleet": FLEET, "scenario": SCEN,
       "overrides_extra": EXTRA.get("overrides")}
t0 = time.time()
try:
    import yaml
    import numpy as np
    from cdawn.config.loader import SCENARIOS_DIR
    from cdawn.eval.batch import _apply, make_sim, plain_schedule, vary_schedule
    from cdawn.eval.metrics import from_logs
    ov = {"policy": {"mode": MODE}}
    for k, v in (EXTRA.get("overrides") or {}).get("policy", {}).items():
        ov["policy"][k] = v
    profiles = yaml.safe_load((SCENARIOS_DIR / "eval_profiles.yaml").read_text(encoding="utf-8"))
    log_dir = REPO / "runs" / "km1000" / TAG
    job = {"scenario": SCEN, "seed": SEED, "profile": PROFILE, "fleet": FLEET, "params": {"R_COMM": RC, **(EXTRA.get("params") or {})},
           "overrides": ov, "log_dir": str(log_dir), "vary": True, "schedule": profiles[PROFILE]}
    sim = make_sim(job)
    sched = sorted(vary_schedule(job["schedule"], SEED), key=lambda s: s["t"])
    fx0, fx1, fy0, fy1 = sim.air.fence_box()
    margin, k = math.inf, 0
    while sim.t < sim.duration - 1e-9:
        while k < len(sched) and sim.t >= sched[k]["t"]:
            _apply(sim, sched[k]); k += 1
        sim.step()
        for v in sim.vehicles.values():
            if v.alive and not v.on_ground:
                x, y = float(v.pos[0]), float(v.pos[1])
                margin = min(margin, x - fx0, fx1 - x, y - fy0, fy1 - y)
    fin = sim.finish()
    sc = sim.sc
    m = from_logs(sim.rec.events, sim.rec.judge, sc.section("scoring"), list(sc.get("sites.types")),
                  sc.num("comms.report_deadline_s"))
    m["min_sep_m"] = None if math.isinf(sim.min_sep) else round(sim.min_sep, 2)
    m["fence_margin_m"] = None if math.isinf(margin) else round(margin, 2)
    sched_ev = [e for e in sim.rec.events if e.get("ev") == "conveyor_schedule"]
    try:   # added 2026-11-29 about 22:33 IST (output only): the twin's packet counts from mission_end, for PDR
        rec["network"] = next((e.get("network") for e in reversed(sim.rec.events) if e.get("ev") == "mission_end"), None)
    except Exception:
        rec["network"] = None
    try:   # added 2026-11-29 about 22:36 IST (output only): disturbance-related events, for the template's 7 table
        DIST = {"disturbance", "drone_lost_detected", "gcs_resumed", "emergency_task", "sweep_turn", "bridge_ordered",
                "bridge_none", "bridge_dropped", "bridge_replaced", "bridge_replace_failed", "bridge_recalled_gcs",
                "switch_off_route", "switch_off_home", "lost_cut_off", "mission_not_possible", "out_of_contact"}
        rec["dist_events"] = [e for e in sim.rec.events if e.get("ev") in DIST][:400]
    except Exception:
        rec["dist_events"] = None
    rec["mission_not_possible"] = getattr(sim, "not_possible", None)
    rec["params_extra"] = EXTRA.get("params")
    rec.update({"metrics": m, "schedule_flown": sched, "fence_box": [fx0, fx1, fy0, fy1],
                "conveyor_schedule": sched_ev[:1], "run_dir": str(Path(fin["run_dir"]).relative_to(REPO)),
                "provenance": {k2: sim.rec.events[0].get(k2) for k2 in ("code_version", "scenario_sha256", "seed",
                                                                         "fleet", "params")}})
except Exception:
    rec["error"] = traceback.format_exc()
rec["wall_s"] = round(time.time() - t0, 1)
dest.write_text(json.dumps(rec, default=str, indent=1))
m = rec.get("metrics", {})
print(TAG, "ERROR" if "error" in rec else
      f"found {m.get('sites_found')}/{m.get('sites_spawned')} in10s {m.get('in_deadline')} conn {m.get('connectivity')} "
      f"minsep {m.get('min_sep_m')} sortie {m.get('longest_sortie_s')} fence {m.get('fence_margin_m')} "
      f"bad {m.get('collisions')}/{m.get('separation_violations')}/{m.get('geofence_exits')}/{m.get('out_of_charge')}/"
      f"{m.get('sortie_overtime')} home {m.get('all_home')} ({rec['wall_s']} s)", flush=True)
