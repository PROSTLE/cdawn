"""Brief B02 fifth session: the fourth session's driver (`../b02_worker4_20261117/fly_step3.py`), also counting the
fifth session's events (`conveyor_tmax`, `conveyor_battery_short`).

Brief B02 fourth session, step 3: the conveyor on clock slots flown in the calibrated twin.

    python eval_results/b02_worker4_20261117/fly_step3.py --profile baseline --rcomm 100 --seed 1 --out <dir>

One run, `uavsim_forest_500`, `policy.mode: conveyor`, fleet from the analyser (`fleet_needed`, capped at
the pads), logs kept. Prints and writes `<out>/<profile>_s<seed>_r<rcomm>.json`: the batch's metrics
(cdawn.eval.metrics, from the logs) plus what the brief asks for that the batch does not compute:
safety-layer interventions, every drone home at the end, and the chain's recovery after a failure
(seconds from the loss until every slot is held again, from the 1 s state log; with no repair).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import yaml  # noqa: E402

from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.eval import batch  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402


def fleet_for(r_comm: float) -> int:
    sc = load_scenario("uavsim_forest_500")
    ep = load_params()
    w = build_world(sc, 1)
    man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<fly>")
    ch = fm.design(fm.inputs_from_scenario(sc, man, r_comm, ep.r_safe_m, ep.t_max_battery_s))
    return min(ch.fleet_needed, len(w.pads))


def _by_state(sim, acting: bool = False) -> dict:
    """Interventions counted by the intervening drone's state is not logged; by the phase of the
    clock schedule it was in instead (recomputed from the schedule, which is a function of time)."""
    from cdawn.autonomy import conveyor as cv
    out: dict[str, int] = {}
    names = {a.sysid: a for a in sim.agents.values()}
    for r in sim.safety.interventions:
        if acting and max(abs(x) for x in r["dv"]) <= 0.01:
            continue
        ph = r.get("tag")                       # B02 step 6(a): the agent says what it was doing
        if ph is None:
            a = names[r["sysid"]]
            e = a.conv_entry
            ph = "?" if e is None else cv.PHASE_NAME[sim.conveyor.where(r["t"], e, tuple(a.home[:2])).phase]
        out[ph] = out.get(ph, 0) + 1
    return out


def _doubles(ev) -> list:
    per = {}
    for e in ev:
        if e.get("ev") == "conveyor_entry":
            per.setdefault((e.get("tag"), e["entry"]), []).append(e["drone"])
    return [[k[0], k[1], v] for k, v in per.items() if len(v) > 1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default="baseline")
    ap.add_argument("--rcomm", type=float, default=100.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", required=True)
    ap.add_argument("--t-eff", type=float, default=None, help="policy.change_effect_s (T_eff, 07 D99) for a sweep")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    profiles = yaml.safe_load((ROOT / "scenarios" / "eval_profiles.yaml").read_text(encoding="utf-8"))
    job = {"scenario": "uavsim_forest_500", "seed": a.seed, "profile": a.profile,
           "schedule": profiles[a.profile] or [], "fleet": fleet_for(a.rcomm), "params": {"R_COMM": a.rcomm},
           "overrides": {"policy": {"mode": "conveyor", **({} if a.t_eff is None else {"change_effect_s": a.t_eff})}},
           "log_dir": str(out / "logs"), "use_tuned": False}
    sims = {}
    orig = batch.make_sim

    def keep(job_):
        s = orig(job_)
        if s.conveyor is not None and s.conveyor.last_landing_s() is not None:   # B02 step 2: fly until all are home
            s.duration = max(s.duration, s.conveyor.last_landing_s() + 30.0)
        sims["sim"] = s
        return s
    batch.make_sim = keep
    r = batch.run_one(job)
    sim = sims["sim"]
    n = sim.conveyor.ch.n_slots
    ev = sim.rec.events
    fails = [e for e in ev if e.get("ev") == "disturbance" and e.get("kind") == "uav_failure"]
    states = [e for e in ev if e.get("ev") == "state" and "drones" in e]
    on_station = [(e["t"], sum(1 for d in e["drones"].values() if d["state"] == "WORKING")) for e in states]
    full_first = next((t for t, k in on_station if k >= n), None)
    rec = None
    if fails:
        tf = fails[0]["t"]
        holes = [t for t, k in on_station if t >= tf and k < n]
        back = next((t for t, k in on_station if t > tf and k >= n and holes and t > holes[0]), None)
        rec = None if back is None else round(back - tf, 1)
    home = []
    for name, v in sim.vehicles.items():
        if v.alive:
            home.append(v.on_ground and math.dist(v.pos[:2], v.pad[:2]) < 0.5)
    m = r["metrics"]
    res = {"profile": a.profile, "seed": a.seed, "r_comm": a.rcomm, "fleet": job["fleet"], "n_slots": n,
           "period_s": sim.conveyor.ch.period_s, "fill_period_s": sim.conveyor.tm.fill_period_s,
           "run_dir": r["run_dir"], "wall_s": r["wall_s"],
           "connectivity": m.get("connectivity"), "in_deadline": m.get("in_deadline"),
           "sites_found": m.get("sites_found"), "sites_spawned": m.get("sites_spawned"),
           "spawn_to_detect_mean_s": m.get("spawn_to_detect_mean_s"), "min_sep_m": m.get("min_sep_m"),
           "separation_violations": m.get("separation_violations"), "collisions": m.get("collisions"),
           "geofence_exits": m.get("geofence_exits"), "out_of_charge": m.get("out_of_charge"),
           "longest_sortie_s": m.get("longest_sortie_s"), "sortie_overtime": m.get("sortie_overtime"),
           "safety_interventions": len(sim.safety.interventions),
           "interventions_by_state": _by_state(sim),
           "safety_interventions_acting": m.get("safety_interventions_acting"),
           "acting_by_state": _by_state(sim, acting=True),
           "all_home": all(home), "alive_at_end": len(home),
           "chain_full_first_s": full_first,
           "failure_t_s": fails[0]["t"] if fails else None, "failed_drone": fails[0].get("drone") if fails else None,
           "recovery_whole_again_s": rec,
           "turns_missed": sum(1 for e in ev if e.get("ev") == "conveyor_turn_missed"),
           # step 5 (07 D99, D118): launch turns handed over by the GCS, turns withheld on an old roster, and
           # any step two drones launched on (must be none)
           "turns_withheld": sum(1 for e in ev if e.get("ev") == "conveyor_turn_withheld"),
           "handovers": sum(1 for e in ev if e.get("ev") == "turn_handover"),
           "double_launches": _doubles(ev),
           "early_exits": sum(1 for e in ev if e.get("ev") == "conveyor_early_exit"),
           "battery_short": sum(1 for e in ev if e.get("ev") == "conveyor_battery_short"),
           "last_down_s": max((j["t"] for j in sim.rec.judge if j.get("ev") == "sortie"), default=None),
           "mission_duration_s": sim.sc.num("mission.duration_s"),
           "drone_lost_alarms": sum(1 for e in ev if e.get("ev") == "drone_lost_detected"),
           "apron_timeouts": sum(1 for e in ev if e.get("ev") == "apron_timeout"),
           "tmax_replans": sorted({(e["t"], e["t_max_s"], e["effect_step"], e["n_line"], e["pauses"])
                                   for e in ev if e.get("ev") == "conveyor_tmax"}),
           "tmax_overruns": sum(1 for e in ev if e.get("ev") == "conveyor_tmax" and e.get("overrun")),
           "batch_recovery_mean_s": m.get("recovery_mean_s"), "metrics": m}
    res["t_eff_s"] = sim.sc.num("policy.change_effect_s")
    (out / f"{a.profile}_s{a.seed}_r{a.rcomm:g}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "metrics"}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
