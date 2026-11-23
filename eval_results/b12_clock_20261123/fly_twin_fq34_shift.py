"""FLIGHTS_PENDING rows 3 and 4, the twin dry run: `uavsim_forest_500`, conveyor, seed 1, fleet = the console's New run
(`console_run`), no injection. The GCS plans against the scenario's own `mission.duration_s` (2400 s), as the uavsim
runner does when given `--duration` (the flag moves only the loop's end), and the twin is stepped past it until every
drone is down. Every tick: closest airborne pair and pairs below R_SAFE. At the end, the runner's end check
(`Runner.last_landing_s`: the GCS schedule and every successor) and where each drone stands.
    mkdir -p <out> && cd <out> && python <repo>/eval_results/b12_clock_20261123/fly_twin_fq34.py <R_SAFE> <name> [<until_s>]
"""
import json, math, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from cdawn.server.app import console_run  # noqa: E402
from cdawn.twin.sim import Simulation  # noqa: E402
from cdawn.eval.metrics import from_logs  # noqa: E402

r_safe, name = float(sys.argv[1]), sys.argv[2]
until = float(sys.argv[3]) if len(sys.argv) > 3 else 6000.0
params = {"R_COMM": 50.0, "R_SAFE": r_safe, "T_MAX_BATTERY": 20.0}
run = console_run({"scenario": "uavsim_forest_500", "seed": 1, "params": params})
w0 = time.time()
sim = Simulation("uavsim_forest_500", seed=run["seed"], fleet=run["fleet"], params_override=params,
                 overrides=run["overrides"], log_dir=Path(f"twin_logs/{name}"), use_tuned=False)
SHIFT = float(__import__("os").environ.get("SHIFT", "0"))
pl = sim.gcs.residual
pl.t_end -= SHIFT; pl.t_search -= SHIFT     # what the uavsim runner's clock does to B12's mission-time limits
print("planner t_end", pl.t_end, "t_search", pl.t_search, flush=True)
close = {"min": math.inf}
below, first_below, last_air = 0, None, 0.0
end_rule_t = None
while sim.t < until - 1e-9:
    sim.step()
    names = [n for n, v in sim.vehicles.items() if sim._airborne(v)]
    if names:
        last_air = sim.t
    if len(names) >= 2:
        P = np.array([sim.vehicles[n].pos for n in names])
        D = np.linalg.norm(P[:, None, :] - P[None, :, :], axis=2)
        iu = np.triu_indices(len(names), 1)
        k = int(np.argmin(D[iu])); d = float(D[iu][k])
        if d < close["min"]:
            close = {"min": round(d, 2), "at": round(sim.t, 2), "pair": [names[iu[0][k]], names[iu[1][k]]]}
        nb = int((D[iu] < sim.live.r_safe_m).sum())
        if nb:
            below += nb; first_below = first_below or round(sim.t, 2)
    on_ground = all(v.on_ground or not v.alive for v in sim.vehicles.values())
    if sim.t >= sim.duration and on_ground and sim.t > last_air + 30:
        break


def chain_last_landing(sim):
    """`Runner.last_landing_s` on the twin's GCS: the schedule it holds now and every successor."""
    s = sim.gcs.turns.s if getattr(sim.gcs, "turns", None) is not None else None
    out, per = None, []
    while s is not None:
        ll = s.last_landing_s()
        per.append({"t0": getattr(s, "t0", None), "last_entry": getattr(s, "last_entry", None), "last_landing_s": ll})
        if ll is not None:
            out = ll if out is None else max(out, ll)
        s = s.successor
    return out, per


try:
    lls, per = chain_last_landing(sim)
    ll_err = None
except Exception as e:  # the row 2 crash: the runner would raise here
    lls, per, ll_err = None, [], f"{type(e).__name__}: {e}"
sim.finish()
sc = sim.sc
ev, judge = sim.rec.events, sim.rec.judge
m = from_logs(ev, judge, sc.section("scoring"), list(sc.get("sites.types")), sc.num("comms.report_deadline_s"))
spots = {}
for e in ev:
    if e.get("ev") == "excursion_to_spot":
        spots[e.get("drone")] = e
where = {}
pr = sim.world.pad_radius_m
for n, v in sim.vehicles.items():
    dp = math.dist(v.pos[:2], v.pad[:2])
    sp = spots.get(n)
    sxy = (sp.get("spot") or sp.get("xy")) if sp else None
    ds = math.dist(v.pos[:2], sxy[:2]) if sxy else None
    where[n] = {"on_ground": v.on_ground, "pad_m": round(dp, 2), "spot_m": None if ds is None else round(ds, 2),
                "verdict": "ON PAD" if dp <= 1.0 else ("ON SPOT" if ds is not None and ds <= 1.0 else "OFF")}
RES = ("residual", "excursion")
res = {"name": name, "fleet": run["fleet"], "params": params, "stopped_at_s": round(sim.t, 2),
       "last_airborne_s": round(last_air, 2), "runner_last_landing_s": lls, "last_landing_chain": per,
       "last_landing_error": ll_err, "closest_airborne": close, "pairs_below_r_safe_ticks": below,
       "first_below": first_below,
       **{k: m.get(k) for k in ("connectivity", "sites_found", "in_deadline", "detect_to_gcs_p95_s", "min_sep_m",
                                "separation_violations", "collisions", "geofence_exits", "out_of_charge",
                                "longest_sortie_s", "sortie_overtime", "all_home", "route_to_mast")},
       "schedule_events": [e for e in ev if e.get("ev") == "conveyor_schedule"][:1],
       "residual_events": [e for e in ev if str(e.get("ev", "")).startswith(RES)],
       "where": where, "takeoffs": len([e for e in ev if e.get("ev") == "conveyor_entry"]),
       "wall_s": round(time.time() - w0, 1)}
Path(f"{name}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
print(json.dumps({k: v for k, v in res.items() if k not in ("where", "residual_events")}, indent=1, default=str))
print("residual/excursion events:")
for e in res["residual_events"]:
    print(" ", json.dumps(e, default=str)[:300])
print("verdicts:", {v: sum(1 for x in where.values() if x["verdict"] == v) for v in ("ON PAD", "ON SPOT", "OFF")},
      [(n, x) for n, x in where.items() if x["verdict"] != "ON PAD"])
