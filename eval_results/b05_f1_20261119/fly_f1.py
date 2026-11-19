"""B04 review F1, fixed by B05 (07 D164): the gate flights. Twin, `uavsim_forest_500`, conveyor, fleet `fleet_needed` + 1
(D144's spare), varied seeds (07 D139: take-off delays, dead time), at R_COMM 50 and 100. Three cases, each drawn
from the seed alone (its own stream, so the same flight on any commit):
  emergency   the mark at a mission time in 600-1300 s, the region anywhere in 15-85 % of the area's width and depth;
  combined    eval_profiles' `combined` (bit-error 1e-5 at 400 s, a relay lost at 450-900 s, an emergency at 900 s, a
              searcher lost at 1050-1200 s) with the emergency region drawn as above;
  linkmark    a relay (link) drone lost 5-60 s before the mark, the mark at 600-1300 s, the region drawn as above:
              the mark lands while a link slot is silent, the order the evaluators may well use.
Writes <out>/<case>_s<seed>_r<rcomm>.json: the hard-constraint counts, every drone home (the batch's `all_home`: every
drone not lost to an injected failure), and the gate's turn figures: each `sweep_turn` line, every
`conveyor_turn_heard` with its `late_s`.
    python eval_results/b05_f1_20261119/fly_f1.py --case linkmark --rcomm 50 --seed 3 --out <dir>
"""
import argparse, json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.eval import batch  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402


def fleet_for(r_comm):
    sc = load_scenario("uavsim_forest_500"); ep = load_params(); w = build_world(sc, 1)
    man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<f1>")
    ch = fm.design(fm.inputs_from_scenario(sc, man, r_comm, ep.r_safe_m, ep.t_max_battery_s))
    return min(ch.fleet_needed + 1, len(w.pads))


def schedule(case, seed):
    g = np.random.default_rng([seed, 0xF1, {"emergency": 1, "combined": 2, "linkmark": 3}[case]])
    fx, fy = (round(float(v), 3) for v in g.uniform(0.15, 0.85, 2))
    if case == "emergency":
        return [{"t": round(float(g.uniform(600, 1300)), 1), "cmd": "emergency", "fx": fx, "fy": fy}]
    if case == "combined":
        return [{"t": 400, "cmd": "set_param", "name": "ber", "value": 1.0e-5},
                {"t": 600, "cmd": "fail", "role": "RLY", "vary_t": [-150, 300], "pick": "random"},
                {"t": 900, "cmd": "emergency", "fx": fx, "fy": fy},
                {"t": 1200, "cmd": "fail", "role": "SCT", "vary_t": [-150, 0], "pick": "random"}]
    t_m = round(float(g.uniform(600, 1300)), 1)
    d = round(float(g.uniform(5, 60)), 1)
    return [{"t": t_m - d, "cmd": "fail", "role": "RLY", "pick": "random"},
            {"t": t_m, "cmd": "emergency", "fx": fx, "fy": fy}]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True, choices=("emergency", "combined", "linkmark"))
    ap.add_argument("--rcomm", type=float, required=True); ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    job = {"scenario": "uavsim_forest_500", "seed": a.seed, "profile": a.case, "schedule": schedule(a.case, a.seed),
           "fleet": fleet_for(a.rcomm), "params": {"R_COMM": a.rcomm}, "vary": True,
           "overrides": {"policy": {"mode": "conveyor"}}, "log_dir": str(out / "logs"), "use_tuned": False}
    keep, orig = {}, batch.make_sim
    def mk(job_):
        s = orig(job_)
        if s.conveyor is not None and s.conveyor.last_landing_s() is not None:   # fly until all are home (B02 step 2)
            s.duration = max(s.duration, s.conveyor.last_landing_s() + 30.0)
        keep["sim"] = s
        return s
    batch.make_sim = mk
    r = batch.run_one(job)
    sim, m = keep["sim"], r["metrics"]
    ev = sim.rec.events
    heard = [e for e in ev if e.get("ev") == "conveyor_turn_heard"]
    res = {"case": a.case, "seed": a.seed, "r_comm": a.rcomm, "fleet": job["fleet"], "run_dir": r["run_dir"],
           "schedule_flown": r.get("schedule_flown"),
           "sweep_turn": [e for e in ev if e.get("ev") == "sweep_turn"],
           "turn_heard": len(heard), "turn_heard_late": [e for e in heard if e["late_s"] > 0],
           "losses": [{k: e.get(k) for k in ("t", "drone", "mode", "phase", "slot", "slot_kind")}
                      for e in ev if e.get("ev") == "disturbance" and e.get("kind") == "uav_failure"],
           "emergency_response_s": m.get("emergency_response_s"),
           **{k: m.get(k) for k in ("min_sep_m", "separation_violations", "collisions", "geofence_exits",
                                    "out_of_charge", "longest_sortie_s", "sortie_overtime", "sortie_overtime_tolerated",
                                    "all_home", "connectivity", "sites_found", "in_deadline")}}
    (out / f"{a.case}_s{a.seed}_r{a.rcomm:g}.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: v for k, v in res.items() if k not in ("schedule_flown",)}, default=str)[:600])


if __name__ == "__main__":
    main()
