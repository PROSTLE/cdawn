"""Plan W9.2 on the 1 km mirror (twin only): one flight at any R_COMM, R_SAFE, T_MAX_BATTERY and fleet, with optional
live changes through the twin's own panel method `sim.set_param(name, value)` (names "r_comm", "r_safe", "ber",
"loss" (share 0..1), "t_max_battery_min"), applied by wrapping `sim.step` (pattern of
`../uavsim_b05_20261121/flight1/fly_twin_flight1.py`). Keeps `../km1000_20261123/fly.py`'s metrics, fence margin and
record fields, flies `policy.mode` conveyor on `uavsim_forest_1000` with varied seeds (`vary`), and adds:

  * `console`: what the panel's New run says for these inputs (`server.app.console_run`, the S32 flag: a sentence
    when no line flies, else the fleet it would fly) and its wall time, the line's design time on a warm or cold
    `runs/design_cache/`;
  * `line`: the line the GCS flies (`relay.feasibility_of`: band or pivot, slots, fleet_needed, covered fraction,
    built-for R_COMM), or `gcs_has_line: false` with the reason;
  * `changes`: each live change, whether the console's slider bounds would offer it (scenario `console:` block,
    07 D215's live R_SAFE top), the value in force, and the GCS's and drones' reactions logged after it
    (`conveyor_change_kept` / `_announced` / `conveyor_tmax_gcs` / `conveyor_change` / `sortie_limit_drop`);
  * `phases`: closest airborne pair and the R_SAFE in force between consecutive changes (the twin judges separation
    against the live R_SAFE, so a rise must hold from its time on).

Twin only: no `uavsim` number comes out of this. Logs go to runs/w92/<tag>/ (gitignored).

    python fly_w92.py --root <worktree> --out <dir> --rcomm 50 [--rsafe 20] [--tmax 20] [--fleet 24] [--seed 1]
                      [--changes '[{"t": 300, "name": "r_comm", "value": 100}, ...]'] [--tag x]
"""
import argparse, json, math, sys, time, traceback
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--root", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--rcomm", type=float, required=True)
ap.add_argument("--rsafe", type=float, default=20.0)
ap.add_argument("--tmax", type=float, default=20.0, help="T_MAX_BATTERY, minutes")
ap.add_argument("--fleet", type=int, default=24)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--profile", default="baseline")
ap.add_argument("--changes", default="[]")
ap.add_argument("--tag", default="")
ap.add_argument("--duration", type=float, help="smoke tests only: mission.duration_s override")
a = ap.parse_args()
REPO = Path(a.root).resolve(); sys.path.insert(0, str(REPO))
SCEN = "uavsim_forest_1000"
CHANGES = sorted(json.loads(a.changes), key=lambda c: float(c["t"]))
TAG = (f"rc{a.rcomm:g}_rs{a.rsafe:g}_tm{a.tmax:g}_n{a.fleet}_{a.profile}_s{a.seed}" + (f"_{a.tag}" if a.tag else "") + (f"_d{a.duration:g}" if a.duration else ""))
OUT = Path(a.out); OUT.mkdir(parents=True, exist_ok=True)
dest = OUT / f"{TAG}.json"
if dest.exists():
    sys.exit(0)
params = {"R_COMM": a.rcomm, "R_SAFE": a.rsafe, "T_MAX_BATTERY": a.tmax}
rec = {"tag": TAG, "mode": "conveyor", "scenario": SCEN, "seed": a.seed, "profile": a.profile, "fleet": a.fleet,
       "params": params, "changes_asked": CHANGES}
REACT = ("conveyor_change_kept", "conveyor_change_announced", "conveyor_tmax_gcs", "conveyor_tmax_kept", "conveyor_change",
         "sortie_limit_drop", "bridge_recalled_gcs")
t0 = time.time()
try:
    import numpy as np
    import yaml
    from cdawn.config.loader import SCENARIOS_DIR, load_scenario
    from cdawn.eval.batch import _apply, make_sim, vary_schedule
    from cdawn.eval.metrics import from_logs
    from cdawn.server.app import console_run, r_safe_live_top, r_safe_refusal
    try:                                         # W9.2 F3 (07 D239): the cap from the line in force
        from cdawn.server.app import line_spacing
    except ImportError:                          # a commit before the F3 fix: the cap as it was
        line_spacing = lambda s: s.air.sep

    # 1. the panel's New run for these inputs (S32: it may flag the mission as not possible, with the reason)
    tc = time.time()
    try:
        cr = console_run({"scenario": SCEN, "seed": a.seed, "fleet": a.fleet, "policy_mode": "conveyor",
                          "params": params})
        rec["console"] = {"accepted": True, "fleet": cr["fleet"]}
    except ValueError as e:
        rec["console"] = {"accepted": False, "flag": str(e)}
    rec["console"]["wall_s"] = round(time.time() - tc, 1)

    # 2. the flight
    sc = load_scenario(SCEN)
    con = sc.section("console")
    profiles = yaml.safe_load((SCENARIOS_DIR / "eval_profiles.yaml").read_text(encoding="utf-8"))
    log_dir = REPO / "runs" / "w92" / TAG
    job = {"scenario": SCEN, "seed": a.seed, "profile": a.profile, "fleet": a.fleet, "params": params,
           "overrides": {"policy": {"mode": "conveyor"}, **({"mission": {"duration_s": a.duration}} if a.duration else {})},
           "log_dir": str(log_dir), "vary": True,
           "schedule": profiles[a.profile]}
    tm0 = time.time()
    sim = make_sim(job)
    rec["make_sim_wall_s"] = round(time.time() - tm0, 1)
    line = sim.gcs.turns.s if getattr(sim.gcs, "turns", None) is not None else None
    if line is not None:
        from cdawn.autonomy.relay import feasibility_of
        rec["line"] = {"gcs_has_line": True, **feasibility_of(line.ch, line.tm, line.inp, len(sim.vehicles))}
    else:
        from cdawn.autonomy.conveyor import schedule_from_scenario
        why = None
        try:
            schedule_from_scenario(sim.sc, sim.manifest, sim.live.r_comm_m, sim.live.r_safe_m,
                                   sim.live.t_max_battery_s)
        except ValueError as e:
            why = str(e)
        rec["line"] = {"gcs_has_line": False, "reason": why, "gcs_feasibility": sim.gcs.feasibility(len(sim.vehicles))}

    sched = sorted(vary_schedule(job["schedule"], a.seed), key=lambda s: s["t"])
    fx0, fx1, fy0, fy1 = sim.air.fence_box()
    margin, k, kc = math.inf, 0, 0
    phases = [{"from_s": 0.0, "r_safe_m": sim.live.r_safe_m, "t_max_s": sim.live.t_max_battery_s,
               "closest_pair_m": math.inf, "at_s": None}]
    applied = []
    ceil = sim.sc.num("comms.r_comm_ceiling_m")
    while sim.t < sim.duration - 1e-9:
        while k < len(sched) and sim.t >= sched[k]["t"]:
            _apply(sim, sched[k]); k += 1
        while kc < len(CHANGES) and sim.t >= float(CHANGES[kc]["t"]):
            c = CHANGES[kc]; kc += 1
            nm, val = c["name"], float(c["value"])
            # what the console's sliders would offer (scenario `console:` block; 07 D215 live R_SAFE top)
            if nm == "r_comm":
                lo, hi = float(con["r_comm_slider_min_m"]), ceil
                refusal = None
            elif nm == "r_safe":
                lo, hi = float(con["r_safe_slider_m"][0]), r_safe_live_top(line_spacing(sim), float(con["r_safe_slider_m"][1]))
                refusal = r_safe_refusal({"name": "r_safe", "value": val}, hi)
            elif nm == "t_max_battery_min":
                lo, hi = (float(x) for x in con["t_max_slider_min"])
                refusal = None
            elif nm == "ber":
                lo, hi = 0.0, float(con["ber_slider"][1])
                refusal = None
            else:                                   # loss, share 0..1 (panel 0-100 %)
                lo, hi, refusal = 0.0, 1.0, None
            offered = lo - 1e-9 <= val <= hi + 1e-9 and refusal is None
            if refusal is not None:              # the panel returns the sentence and changes nothing (07 D215)
                applied.append({"t": round(sim.t, 2), "name": nm, "value": val, "in_force": None, "applied": False,
                                "slider": [lo, hi], "console_offers": False, "console_refusal": refusal})
                continue
            got = sim.set_param(nm, val)
            applied.append({"t": round(sim.t, 2), "name": nm, "value": val, "in_force": got,
                            "slider": [lo, hi], "console_offers": offered, "console_refusal": refusal})
            phases.append({"from_s": round(sim.t, 2), "r_safe_m": sim.live.r_safe_m,
                           "t_max_s": sim.live.t_max_battery_s, "closest_pair_m": math.inf, "at_s": None})
        sim.step()
        P = [v.pos for v in sim.vehicles.values() if v.alive and not v.on_ground]
        for v in sim.vehicles.values():
            if v.alive and not v.on_ground:
                x, y = float(v.pos[0]), float(v.pos[1])
                margin = min(margin, x - fx0, fx1 - x, y - fy0, fy1 - y)
        if len(P) >= 2:
            P = np.asarray(P, dtype=float)
            D = np.linalg.norm(P[:, None, :] - P[None, :, :], axis=2)
            d = float(D[np.triu_indices(len(P), 1)].min())
            if d < phases[-1]["closest_pair_m"]:
                phases[-1]["closest_pair_m"], phases[-1]["at_s"] = d, round(sim.t, 1)
    fin = sim.finish()
    m = from_logs(sim.rec.events, sim.rec.judge, sim.sc.section("scoring"), list(sim.sc.get("sites.types")),
                  sim.sc.num("comms.report_deadline_s"))
    m["min_sep_m"] = None if math.isinf(sim.min_sep) else round(sim.min_sep, 2)
    m["fence_margin_m"] = None if math.isinf(margin) else round(margin, 2)
    for ph in phases:
        ph["closest_pair_m"] = None if math.isinf(ph["closest_pair_m"]) else round(ph["closest_pair_m"], 2)
        ph["holds_r_safe"] = ph["closest_pair_m"] is None or ph["closest_pair_m"] >= ph["r_safe_m"] - 1e-9
    allev = sorted(sim.rec.events + sim.rec.judge, key=lambda e: e.get("t", 0.0))
    reactions = [e for e in allev if e.get("ev") in REACT]
    hard = [e for e in allev if e.get("ev") in ("separation_violation", "collision", "geofence_exit",
                                                 "out_of_charge", "sortie_overtime")]
    sched_ev = [e for e in sim.rec.events if e.get("ev") == "conveyor_schedule"]
    rec.update({"metrics": m, "schedule_flown": sched, "fence_box": [fx0, fx1, fy0, fy1],
                "changes": applied, "phases": phases,
                "reactions": [{k2: e.get(k2) for k2 in e if k2 not in ("route",)} for e in reactions][:200],
                "reaction_counts": {r: sum(e["ev"] == r for e in reactions) for r in REACT},
                "hard_events": hard[:50], "conveyor_schedule": sched_ev[:1],
                "line_takeoffs": sum(e.get("ev") == "conveyor_entry" for e in sim.rec.events),
                "outer_launches": sum(e.get("ev") == "excursion_launch" for e in sim.rec.events),
                "run_dir": str(Path(fin["run_dir"]).relative_to(REPO)),
                "provenance": {k2: sim.rec.events[0].get(k2) for k2 in ("code_version", "scenario_sha256", "seed",
                                                                         "fleet", "params")}})
except Exception:
    rec["error"] = traceback.format_exc()
rec["wall_s"] = round(time.time() - t0, 1)
dest.write_text(json.dumps(rec, default=str, indent=1))
m = rec.get("metrics", {})
ln = rec.get("line", {})
print(TAG, "ERROR" if "error" in rec else
      f"console {'ok' if rec['console']['accepted'] else 'FLAG'} line {ln.get('gcs_has_line')} "
      f"found {m.get('sites_found')}/{m.get('sites_spawned')} in10s {m.get('in_deadline')} conn {m.get('connectivity')} "
      f"minsep {m.get('min_sep_m')} sortie {m.get('longest_sortie_s')} fence {m.get('fence_margin_m')} "
      f"bad {m.get('collisions')}/{m.get('separation_violations')}/{m.get('geofence_exits')}/{m.get('out_of_charge')}/"
      f"{m.get('sortie_overtime')} home {m.get('all_home')} ({rec['wall_s']} s)", flush=True)
