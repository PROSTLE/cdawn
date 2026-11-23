#!/usr/bin/env python3
"""B03 step 2: the apron procedure of 07 D62, measured in the organisers' simulator.

Run inside the organisers' container while `uavsim up` runs a fleet on neighbouring pads:

    python3 tools/uavsim_apron_test.py --out <folder> [--descend-r 1.0 | (default) land_capture_r_m]

The flight (no agents; `cdawn/backends/uavsim/fleettest.py`, the runner's `Pilot` for take-off,
centring and NAV_LAND):

1. **Out.** One at a time: take off, climb straight up over the pad to `policy.search_agl_m`, fly
   to a hold point `--out-m` (60 m) east of the front pads. Hold points are `R_SAFE + 10` m apart
   across the track: four drones 60 m due east of pads 6 m apart would hold 6 m apart. The next
   drone takes off **as soon as** the previous one is `R_SAFE + separation_buffer_m` clear, in 3D,
   of the next drone's whole climb (its pad up to the search height): that wait is the shortest
   safe take-off interval, and it is measured.
2. **Home, in take-off order** (D62): climb at the hold point to the return layer
   (`search_agl_m + R_SAFE + separation_buffer_m`), fly to over the own pad, descend straight down
   at `vehicle.descent_max_mps`, correcting sideways, to `uavsim.land_handoff_m`; the `Pilot` centres
   and lands. One vertical movement at a time on the apron: the next drone climbs once the previous
   one is descending, crosses once it is below the search height, and descends once it has disarmed.
   `--descend-r` sets where the descent is allowed: 1.0 m is the agents' current rule
   (`agent.py`, LANDING branch: descend only within 1 m), the default `uavsim.land_capture_r_m`
   descends while within the Pilot's capture radius.

Per landing (`summary.json` → `landings`): arrival over the pad (on the return layer) → disarm, split
into descent (→ `land_handoff_m`), centring (→ NAV_LAND) and ArduCopter's own landing (→ disarm);
the largest horizontal distance from the pad during the descent. Per take-off: the interval to the
next. Every number comes from the scenario, `params.yaml` or the manifest (docs/04). Judge the run
afterwards from the archive with `tools/uavsim_bag_check.py` and `tools/uavsim_pad_check.py`.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdawn.backends.uavsim.fleettest import DESCEND, GOTO, LANDED, LAUNCH, Fleet, FlightLimits  # noqa: E402
from cdawn.backends.uavsim.runner import RunnerConfig  # noqa: E402
from cdawn.config import load_manifest_file, load_params, load_scenario  # noqa: E402


def climb_clearance(p, pad, z_top: float) -> float:
    """3D distance from `p` to the vertical segment from `pad` up to height `z_top` (ENU)."""
    z = min(max(p[2], pad[2]), z_top)
    return math.dist(p, (pad[0], pad[1], z))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--scenario", default="uavsim_forest_1000")
    ap.add_argument("--manifest")
    ap.add_argument("--params", help="params.yaml (R_SAFE, T_MAX_BATTERY); default as in docs/04 §2")
    ap.add_argument("--out-m", type=float, default=60.0, help="hold points this far east of the front pads (B03)")
    ap.add_argument("--spacing-extra", type=float, default=10.0, help="hold points R_SAFE + this apart")
    ap.add_argument("--descend-r", type=float, help="descend only within this of the pad centre, m "
                    "(default uavsim.land_capture_r_m; 1.0 = the agents' current rule)")
    ap.add_argument("--hold-s", type=float, default=5.0, help="everyone holds this long before the first return")
    ap.add_argument("--cruise", type=float, help="horizontal speed cap, m/s (default vehicle.v_max_mps)")
    ap.add_argument("--descent", type=float, help="descent rate, m/s (default vehicle.descent_max_mps): "
                    "a trial of a faster descent, not the procedure B02 is handed unless the scenario changes")
    ap.add_argument("--gain", type=float, default=0.8, help="position error -> velocity, 1/s")
    ap.add_argument("--tol", type=float, default=1.0, help="a target is reached within this, m")
    ap.add_argument("--approach", type=float, default=0.5, help="slowest descent just above the hand-off, m/s")
    ap.add_argument("--tick", type=float, help="control period, simulated s (default mission.sim_dt_s)")
    ap.add_argument("--max-sim-s", type=float, default=1200.0, help="give up (and land everything) after this")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    logf = (out / "events.jsonl").open("w", encoding="utf-8")

    def log(ev: dict) -> None:
        logf.write(json.dumps(ev, default=float) + "\n")

    sc = load_scenario(args.scenario)
    ep = load_params(args.params)
    cfg = RunnerConfig.from_scenario(sc)
    m = load_manifest_file(args.manifest)
    lim = FlightLimits.from_scenario(sc, ep.r_safe_m, cruise_mps=args.cruise, gain=args.gain, tol_m=args.tol,
                                     approach_mps=args.approach)
    if args.descent is not None:
        lim = dataclasses.replace(lim, descent_mps=args.descent)
    tick = args.tick or sc.num("mission.sim_dt_s")
    descend_r = args.descend_r if args.descend_r is not None else cfg.land_capture_r_m
    clear_m = ep.r_safe_m + sc.num("policy.separation_buffer_m")
    ground = cfg.ground_z_m
    z_search = ground + sc.num("policy.search_agl_m")
    z_return = z_search + clear_m                                             # 07 D62 return layer
    names = sorted((v.name for v in m.vehicles), key=lambda n: m.vehicle(n).spawn_enu[1])   # south to north
    pads = {n: tuple(m.vehicle(n).spawn_enu[:3]) for n in names}
    x_front = max(p[0] for p in pads.values())
    y_mid = sum(p[1] for p in pads.values()) / len(pads)
    spacing = ep.r_safe_m + args.spacing_extra
    holds = {n: (x_front + args.out_m, y_mid + (i - (len(names) - 1) / 2.0) * spacing) for i, n in enumerate(names)}
    pad_pairs_far = [(a, b, round(math.dist(pads[a][:2], pads[b][:2]), 2)) for i, a in enumerate(names)
                     for b in names[i + 1:] if math.dist(pads[a][:2], pads[b][:2]) > clear_m]
    log({"ev": "start", "fleet": len(names), "order": names, "args": vars(args), "r_safe_m": ep.r_safe_m,
         "clear_m": clear_m, "descend_r_m": descend_r, "z_search": z_search, "z_return": z_return,
         "hold_points": holds, "pads": pads, "pad_pairs_beyond_clear": pad_pairs_far,
         "manifest_sha256": m.sha256, "guard_m": lim.guard_m})

    fleet = Fleet(m, sc, cfg, lim, cameras=False, log=log)
    summary: dict = {"fleet": len(names), "order": names, "r_safe_m": ep.r_safe_m, "clear_m": clear_m,
                     "descend_r_m": descend_r, "descent_mps": lim.descent_mps,
                     "descent_override": args.descent is not None, "z_return": z_return, "pad_pairs_beyond_clear": pad_pairs_far}
    k_out, k_home = 0, 0
    homing = {n: "wait" for n in names}
    t_all_out = None
    clear_times: dict[str, float] = {}
    wall0 = time.monotonic()
    ok = False
    try:
        fleet.connect()
        t0 = fleet.t
        summary["clock_offsets_s"] = {n: round(fleet.links[n].t - t0, 3) for n in names}
        next_print = t0
        while True:
            t = fleet.tick(tick)
            fl = fleet.flyers
            for n in names:
                f = fl[n]
                if f.state == LAUNCH and f.at_target():
                    h = holds[n]
                    f.goto(t, (h[0], h[1], z_search), "hold")
                elif f.state == GOTO and homing[n] == "wait" and f.at_target():
                    f.mark(t, "at_hold")
            # ------------------------------------------------------------ out: shortest safe interval
            if k_out < len(names):
                nxt = names[k_out]
                prev = fl[names[k_out - 1]] if k_out else None
                clear = prev is None or (prev.airborne and prev.state in (LAUNCH, GOTO) and climb_clearance(
                    prev.pos, pads[nxt], z_search) >= clear_m and prev.height() >= z_search - ground - args.tol)
                if clear:
                    if prev is not None:
                        clear_times[nxt] = t
                    fl[nxt].launch(t, z_search)
                    k_out += 1
            elif t_all_out is None and all("at_hold" in fl[n].marks for n in names):
                t_all_out = t
                log({"t": t, "ev": "all_out"})
            # ------------------------------------------------------------ home, one at a time (D62)
            if t_all_out is not None and t - t_all_out >= args.hold_s:
                while k_home < len(names) and fl[names[k_home]].state == LANDED:
                    k_home += 1
                for i in range(k_home, min(k_home + 2, len(names))):
                    n, f = names[i], fl[names[i]]
                    prev = fl[names[i - 1]] if i > 0 else None
                    prev_desc = prev is None or prev.state in (LANDED, DESCEND)
                    prev_low = prev is None or prev.state == LANDED or (
                        prev.state == DESCEND and prev.height() <= z_search - ground)
                    prev_down = prev is None or prev.state == LANDED
                    if homing[n] == "wait" and prev_desc:
                        h = holds[n]
                        f.goto(t, (h[0], h[1], z_return), "return_layer")
                        homing[n] = "climb"
                        f.mark(t, "home_start")
                    elif homing[n] == "climb" and f.at_target() and prev_low:
                        f.goto(t, (f.pad[0], f.pad[1], z_return), "over_pad")
                        homing[n] = "cross"
                    elif homing[n] == "cross" and f.at_target():
                        f.mark(t, "over_pad")
                        homing[n] = "over_pad"
                    if homing[n] == "over_pad" and prev_down:
                        f.descend(t, descend_r)
                        homing[n] = "descend"
                if fleet.all_landed():
                    ok = True
                    break
            if t >= next_print:
                next_print = t + 30.0
                print(json.dumps({"t": round(t - t0), "wall": round(time.monotonic() - wall0),
                                  "states": {n: fl[n].state for n in names}, "homing": homing,
                                  "min_sep": fleet.min_sep[0]}), flush=True)
            if t - t0 > args.max_sim_s:
                raise RuntimeError(f"not finished after {args.max_sim_s} simulated s")
        summary["sim_s_total"] = round(fleet.t - t0, 2)
        summary["wall_s_total"] = round(time.monotonic() - wall0, 2)
    except Exception as e:
        summary["error"] = f"{type(e).__name__}: {e}"
        log({"t": fleet.t, "ev": "error", "error": summary["error"]})
        fleet.emergency_land()
    finally:
        fl = fleet.flyers
        landings, takeoffs = [], []
        for i, n in enumerate(names):
            f = fl.get(n)
            if f is None:
                continue
            mk = f.marks
            if all(k in mk for k in ("over_pad", "descent_start", "handoff", "land_cmd", "disarmed")):
                wander = max((e for _, e, _h in f.descent_track), default=None)
                landings.append({"drone": n, "arrival_to_disarm_s": round(mk["disarmed"] - mk["over_pad"], 2),
                                 "wait_over_pad_s": round(mk["descent_start"] - mk["over_pad"], 2),
                                 "descent_s": round(mk["handoff"] - mk["descent_start"], 2),
                                 "centring_s": round(mk["land_cmd"] - mk["handoff"], 2),
                                 "ardupilot_land_s": round(mk["disarmed"] - mk["land_cmd"], 2),
                                 "descent_start_to_disarm_s": round(mk["disarmed"] - mk["descent_start"], 2),
                                 "max_wander_during_descent_m": wander,
                                 "home_start_to_disarm_s": round(mk["disarmed"] - mk.get("home_start", math.nan), 2),
                                 "pad_err_m_telemetry": f.pad_err_m})
            if i + 1 < len(names) and names[i + 1] in clear_times and "takeoff_cmd" in mk:
                nxt = fl[names[i + 1]].marks
                takeoffs.append({"drone": n, "next": names[i + 1],
                                 "launch_to_next_launch_s": round(nxt["launch_cmd"] - mk["launch_cmd"], 2),
                                 "takeoff_cmd_to_next_takeoff_cmd_s": round(nxt.get("takeoff_cmd", math.nan)
                                                                            - mk["takeoff_cmd"], 2)})
        disarms = sorted(fl[n].marks["disarmed"] for n in names if n in fl and "disarmed" in fl[n].marks)
        summary["landings"] = landings
        summary["disarm_to_disarm_s"] = [round(b - a, 2) for a, b in zip(disarms, disarms[1:])]
        summary["takeoffs"] = takeoffs
        summary["marks"] = {n: f.marks for n, f in fl.items()}
        summary["descent_tracks"] = {n: f.descent_track for n, f in fl.items()}
        summary["sortie_s"] = {n: round(f.marks["disarmed"] - f.marks["takeoff_cmd"], 2)
                               for n, f in fl.items() if "disarmed" in f.marks and "takeoff_cmd" in f.marks}
        summary["min_sep_telemetry"] = dict(zip(("m", "t", "a", "b"), fleet.min_sep))
        summary["pass"] = ok
        (out / "summary.json").write_text(json.dumps(summary, indent=1, default=float), encoding="utf-8")
        logf.close()
        fleet.close()
    print(json.dumps({k: summary.get(k) for k in ("pass", "error", "min_sep_telemetry", "takeoffs",
                                                  "disarm_to_disarm_s")}, default=float))
    for row in summary.get("landings", []):
        print(json.dumps(row))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
