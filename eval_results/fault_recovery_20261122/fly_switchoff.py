"""Fault recovery, step 1 (twin): one drone switched off by the control panel's own path (`Simulation.fail_uav`, which
the console's "Switch off" button calls, cdawn/server/app.py) at a chosen mission time, the drone picked by its role at
that moment. Fleet: the analyser's `fleet_needed` + 1 (07 D144, the console's fleet); the seed varies the flight
(07 D139, as B04's gate driver). Logs go to a gitignored folder; the result goes to `<out>/<role>_t<T>_s<seed>_r<R>.json`.

    python eval_results/fault_recovery_20261122/fly_switchoff.py --role link_mast --t 600 --rcomm 50 --seed 1 \
        --out eval_results/fault_recovery_20261122/step1_<commit> --logs runs/fr_logs

Roles (picked at the first twin step at or after --t, among drones with status ok):
  link_mast  on station in a link slot (gate or arm relay), the lowest slot coordinate (nearest the mast)
  link_far   on station in a link slot, the highest slot coordinate (farthest out on the chain)
  search     on station in a search slot, the median slot coordinate
  pad        on its pad with a turn still to fly, the one whose next take-off is soonest
  none       no switch-off (the paired undisturbed flight)
  <role>+second:<role2>@<T2>  (step 3) also switch off a second drone of <role2> at T2
Run it from a worktree pinned to a commit: the flight imports cdawn from the tree it runs in.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.eval import batch  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")


def fleet_for(r_comm: float, spares: int) -> int:
    sc = load_scenario("uavsim_forest_500")
    ep = load_params()
    w = build_world(sc, 1)
    man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<fly>")
    ch = fm.design(fm.inputs_from_scenario(sc, man, r_comm, ep.r_safe_m, ep.t_max_battery_s))
    return min(ch.fleet_needed + spares, len(w.pads))


def pick(sim, role: str):
    """The drone of `role` now, with where it is: (name, info) or (None, reason)."""
    ok = {n: v for n, v in sim.vehicles.items() if v.alive and v.status == "ok"}
    if role == "pad":
        c = []
        for n, v in ok.items():
            ag = sim.agents[n]
            e = getattr(ag, "conv_entry", None)
            if v.on_ground and e is not None:
                tk = sim.conveyor.takeoff_at(e)
                if tk > sim.t:
                    c.append((tk, n, e))
        if not c:
            return None, "no drone on its pad with a turn to fly"
        tk, n, e = min(c)
        return n, {"phase": "pad", "entry": e, "next_takeoff_s": round(tk, 1)}
    kind = "link" if role.startswith("link") else "search"
    c = []
    for n in ok:
        w = sim._slot_of(n)
        if w.get("phase") == "station" and w.get("slot_kind") == kind:
            c.append((w["slot"], n, w))
    if not c:
        return None, f"no drone on station in a {kind} slot"
    c.sort()
    q, n, w = c[0] if role == "link_mast" else c[-1] if role == "link_far" else c[len(c) // 2]
    return n, {**w, "entry": getattr(sim.agents[n], "conv_entry", None), "slots_of_kind_on_station": len(c)}


def downtime_after(ev, t0: float, exclude: set) -> tuple[float, float]:
    """Drone-seconds airborne with no route to the mast after t0 (switched-off drones excluded), and the longest
    single outage that began after t0."""
    last, tot, down, longest = None, 0.0, {}, 0.0
    for e in ev:
        if e.get("ev") != "topology":
            continue
        t = e["t"]
        air, conn = set(e["airborne"]) - exclude, set(e["connected"])
        if last is not None and t > t0:
            dt = t - max(last, t0)
            tot += dt * len(air - conn)
        for n in air - conn:
            if n not in down and t >= t0:
                down[n] = t
        for n in list(down):
            if n in conn or n not in air:
                longest = max(longest, t - down.pop(n))
        last = t
    for n, ts in down.items():
        longest = max(longest, last - ts)
    return round(tot, 1), round(longest, 1)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--role", required=True)
    ap.add_argument("--t", type=float, default=0.0)
    ap.add_argument("--rcomm", type=float, default=50.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--spares", type=int, default=1)
    ap.add_argument("--ground-spare", action="store_true", help="step 3: switch off the spare(s) on their pads at t=0")
    ap.add_argument("--out", required=True)
    ap.add_argument("--logs", required=True)
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    roles = [(a.role, a.t)]
    if "+second:" in a.role:                 # e.g. --role "link_mast+second:link_far@900"
        first, sec = a.role.split("+second:")
        r2, t2 = sec.split("@")
        roles = [(first, a.t), (r2, float(t2))]
    # its own log folder: two flights of one seed started in the same second shared one (the recorder names it by the
    # second), and their events.jsonl mixed
    name = f"{a.role.replace(':', '-').replace('@', 'at').replace('+', '_')}_t{a.t:g}_s{a.seed}_r{a.rcomm:g}{a.tag}"
    job = {"scenario": "uavsim_forest_500", "seed": a.seed, "profile": "baseline", "schedule": [],
           "fleet": fleet_for(a.rcomm, a.spares), "params": {"R_COMM": a.rcomm},
           "overrides": {"policy": {"mode": "conveyor"}}, "log_dir": str(Path(a.logs) / Path(a.out).name / name),
           "use_tuned": False, "vary": True}
    keep = {"k": 0, "picked": []}
    orig = batch.make_sim

    def make(job_):
        sim = keep["sim"] = orig(job_)
        if sim.conveyor is not None and sim.conveyor.last_landing_s() is not None:   # fly until all are home
            sim.duration = max(sim.duration, sim.conveyor.last_landing_s() + 30.0)
        step0 = sim.step

        def step(*args, **kw):
            if a.ground_spare and not keep.get("grounded") and sim.t >= 5.0:   # once the GCS holds the line's turns
                keep["grounded"] = []
                s = sim.conveyor
                for n, ag in sim.agents.items():          # the analyser's spare(s): fleet drones not on the roster
                    if ag.sysid not in s.roster.sysids:
                        sim.fail_uav(n)
                        keep["grounded"].append(n)
            while keep["k"] < len(roles) and roles[keep["k"]][0] != "none" and sim.t >= roles[keep["k"]][1]:
                role, tr = roles[keep["k"]]
                n, info = pick(sim, role)
                if n is None:
                    if sim.t > tr + 120:                  # nothing of that role for two minutes: give up, say so
                        keep["picked"].append({"role": role, "t_req": tr, "drone": None, "why": info})
                        keep["k"] += 1
                    break
                keep["picked"].append({"role": role, "t_req": tr, "t": round(sim.t, 2), "drone": n, **info})
                sim.fail_uav(n)                           # the panel's switch off (cdawn/server/app.py "fail_uav")
                keep["k"] += 1
            return step0(*args, **kw)
        sim.step = step
        return sim

    batch.make_sim = make
    r = batch.run_one(job)
    sim = keep["sim"]
    m = r["metrics"]
    ev = sim.rec.events
    off = {p["drone"] for p in keep["picked"] if p.get("drone")} | set(keep.get("grounded") or [])
    tf = min((p["t"] for p in keep["picked"] if p.get("drone")), default=None)
    dt_after, longest_after = downtime_after(ev, tf if tf is not None else a.t, off)
    home = [v.on_ground and math.dist(v.pos[:2], v.pad[:2]) < 0.5 for n, v in sim.vehicles.items()
            if v.alive and n not in off]
    res = {"role": a.role, "t_req": a.t, "seed": a.seed, "r_comm": a.rcomm, "fleet": job["fleet"],
           "ground_spare": keep.get("grounded"), "picked": keep["picked"],
           "code_version": r["provenance"].get("code_version"), "run_dir": r["run_dir"], "wall_s": r["wall_s"],
           "n_slots": sim.conveyor.ch.n_slots, "period_s": sim.conveyor.ch.period_s,
           "line_end_s": next((e.get("line_end_s") for e in ev if e.get("ev") == "conveyor_schedule"), None),
           "last_landing_s": sim.conveyor.last_landing_s(),
           **{k: m.get(k) for k in ("connectivity", "downtime_s", "outages", "longest_outage_s", "sites_found",
                                    "sites_spawned", "in_deadline", "relay_reallocations", "planned_reallocations",
                                    "conveyor_steps", "conveyor_losses", "conveyor_recovery_s", "min_sep_m",
                                    "longest_sortie_s", "all_home", "safety_interventions_acting", *HARD)},
           "downtime_after_s": dt_after, "longest_outage_after_s": longest_after,
           "all_not_off_home": all(home),
           "lost_detected": [{k: e.get(k) for k in ("t", "drone", "why")} for e in ev
                             if e.get("ev") == "drone_lost_detected"],
           "bridges": [{k: e.get(k) for k in ("t", "drone", "lost", "entry", "t0", "t_join", "t_leave", "t_land",
                                              "rejoin")} for e in ev if e.get("ev") == "bridge_ordered"],
           "handovers": [{k: e.get(k) for k in ("t", "step", "from", "to")} for e in ev
                         if e.get("ev") == "turn_handover"],
           "turns_missed": [e.get("entry") for e in ev if e.get("ev") == "conveyor_turn_missed"],
           "switch_routes": [{k: e.get(k) for k in ("t", "drone", "t0", "t_land")} for e in ev
                             if e.get("ev") in ("switch_off_route", "switch_off_home")],
           "cut_off": sorted({e["drone"] for e in ev if e.get("ev") == "lost_cut_off"}),
           # 07 D202: steps skipped by the GCS and late hearings of a skip by any drone (heard after its step began)
           "skips": [{k: e.get(k) for k in ("t", "step", "owner", "t_step", "leaver")} for e in ev
                     if e.get("ev") == "conveyor_skip"],
           "skip_heard_late": [{k: e.get(k) for k in ("t", "drone", "step", "late_s")} for e in ev
                               if e.get("ev") == "conveyor_skip_heard" and (e.get("late_s") or 0) > 0]}
    (out / f"{name}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("picked", "connectivity", "conveyor_losses", "downtime_after_s",
                                          "sites_found", "bridges", *HARD)}, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
