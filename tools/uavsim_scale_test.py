#!/usr/bin/env python3
"""B03 step 1: real-time factor of the organisers' simulator against fleet size (00 §8 row 6).

Run inside the organisers' container while `uavsim up` is running with the fleet to measure:

    python3 tools/uavsim_scale_test.py --out <folder> [--hold-s 180] [--params params.yaml]

The flight, for whatever fleet the manifest lists (no agents; `cdawn/backends/uavsim/fleettest.py`):

1. **Out, one at a time.** Each drone takes off (the runner's `Pilot`), climbs straight up over its
   pad to `policy.search_agl_m`, and flies to its own hold point beyond the apron. Hold points are
   `R_SAFE + --spacing-extra` m apart in rows of `--cols`, the nearest row `--first-row-gap` m past
   the front pads; they are filled farthest row first and outer columns first, so a drone flying
   out never passes one already holding. The next drone takes off when the previous one has
   reached its hold point and at least `--launch-gap-s` after the previous take-off.
2. **Hold** `--hold-s` simulated seconds with every camera subscribed and every frame decoded.
   Measured over exactly this window: simulated seconds (the fleet clock, from `time_boot_ms`)
   against wall seconds, CPU of the Gazebo server, frames received, dropped and decoded per drone.
3. **Home, one at a time, in take-off order** (07 D62): climb at the hold point to the return layer
   (`search_agl_m + R_SAFE + separation_buffer_m`), fly over the own pad, descend straight down,
   `Pilot` centres and lands. The next drone may climb once the previous one is descending over its
   pad, cross once the previous one is below the search height, and descend once it has disarmed.
   A drone still holding when its airborne time reaches `T_MAX_BATTERY - --tmax-margin-s` lands
   where it is (NAV_LAND; hold points are open ground, away from every route).

Writes `<out>/events.jsonl` (every event, plus one `clock` row per simulated second with the wall
clock, airborne count and CPU) and `<out>/summary.json`. Judge the run afterwards from the
archive with `tools/uavsim_bag_check.py` (S17: no truth is read here).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdawn.backends.uavsim.fleettest import (DESCEND, GOTO, IDLE, LANDED, LAUNCH, Fleet,  # noqa: E402
                                              FlightLimits, hold_grid)
from cdawn.backends.uavsim.runner import RunnerConfig  # noqa: E402
from cdawn.config import load_manifest_file, load_params, load_scenario  # noqa: E402

CLK_TCK = os.sysconf("SC_CLK_TCK")


class Cpu:
    """CPU seconds of the Gazebo server, the ArduPilot SITL processes and the whole machine."""

    def __init__(self):
        self.gz = self._find(lambda c: "gz sim" in c and " -s" in c)
        self.sitl = self._find(lambda c: "arducopter" in c)

    @staticmethod
    def _find(pred) -> list[int]:
        out = []
        for d in os.listdir("/proc"):
            if not d.isdigit():
                continue
            try:
                c = Path(f"/proc/{d}/cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
            except OSError:
                continue
            if pred(c) and "uavsim_scale_test" not in c:
                out.append(int(d))
        return out

    @staticmethod
    def _proc_s(pids) -> float:
        s = 0.0
        for p in pids:
            try:
                f = Path(f"/proc/{p}/stat").read_text().rsplit(")", 1)[1].split()
                s += (int(f[11]) + int(f[12])) / CLK_TCK
            except (OSError, IndexError, ValueError):
                pass
        return s

    @staticmethod
    def _machine() -> tuple[float, float]:
        f = [int(x) for x in Path("/proc/stat").read_text().split("\n", 1)[0].split()[1:]]
        idle = f[3] + f[4]
        return (sum(f) - idle) / CLK_TCK, sum(f) / CLK_TCK

    def sample(self) -> dict:
        busy, total = self._machine()
        return {"wall": time.monotonic(), "gz_s": self._proc_s(self.gz), "sitl_s": self._proc_s(self.sitl),
                "tool_s": time.process_time(), "machine_busy_s": busy, "machine_total_s": total}

    @staticmethod
    def rates(a: dict, b: dict) -> dict:
        w = max(b["wall"] - a["wall"], 1e-9)
        return {"gz_cores": round((b["gz_s"] - a["gz_s"]) / w, 2),
                "sitl_cores": round((b["sitl_s"] - a["sitl_s"]) / w, 2),
                "tool_cores": round((b["tool_s"] - a["tool_s"]) / w, 2),
                "machine_busy_frac": round((b["machine_busy_s"] - a["machine_busy_s"])
                                           / max(b["machine_total_s"] - a["machine_total_s"], 1e-9), 3)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--scenario", default="uavsim_forest_1000")
    ap.add_argument("--manifest")
    ap.add_argument("--params", help="params.yaml (R_SAFE, T_MAX_BATTERY); default as in docs/04 §2")
    ap.add_argument("--hold-s", type=float, default=180.0, help="hold window, simulated s (B03 step 1)")
    ap.add_argument("--launch-gap-s", type=float, default=25.0, help="at least this between take-offs (B03)")
    ap.add_argument("--spacing-extra", type=float, default=10.0, help="hold points are R_SAFE + this apart (B03)")
    ap.add_argument("--first-row-gap", type=float, help="nearest hold row this far past the front pads "
                    "(default: twice the hold spacing, so a route never passes within R_SAFE + buffer of "
                    "a holder in its own row)")
    ap.add_argument("--cols", type=int, default=6, help="hold points per row")
    ap.add_argument("--row-spacing", type=float, help="between rows of hold points along the track, m "
                    "(default: twice the hold spacing; at one spacing, 8 drones came within 20.06 m when one "
                    "overshot its hold point toward the row beyond, 07 D82)")
    ap.add_argument("--brake", type=float, default=1.0, help="slow-down toward a target, m/s² (07 D82)")
    ap.add_argument("--cruise", type=float, help="horizontal speed cap, m/s (default vehicle.v_max_mps)")
    ap.add_argument("--gain", type=float, default=0.8, help="position error -> velocity, 1/s")
    ap.add_argument("--tol", type=float, default=1.0, help="a target is reached within this, m")
    ap.add_argument("--approach", type=float, default=0.5, help="slowest descent just above the hand-off, m/s")
    ap.add_argument("--tick", type=float, help="control period, simulated s (default mission.sim_dt_s)")
    ap.add_argument("--tmax-margin-s", type=float, default=120.0,
                    help="a holding drone lands in place this long before T_MAX_BATTERY")
    ap.add_argument("--max-sim-s", type=float, default=3600.0, help="give up (and land everything) after this")
    ap.add_argument("--wall-deadline", type=float, help="Unix time: from then on launch no more drones and end "
                    "the hold early (flagged); the homecoming still runs normally (the machine has fixed off-hours)")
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
                                     approach_mps=args.approach, brake_mps2=args.brake)
    tick = args.tick or sc.num("mission.sim_dt_s")
    buf = sc.num("policy.separation_buffer_m")
    ground = cfg.ground_z_m
    z_search = ground + sc.num("policy.search_agl_m")
    z_return = z_search + ep.r_safe_m + buf                                   # 07 D62 return layer
    spacing = ep.r_safe_m + args.spacing_extra
    pads = {v.name: tuple(v.spawn_enu[:3]) for v in m.vehicles}
    x_front = max(p[0] for p in pads.values())
    y_mid = sum(p[1] for p in pads.values()) / len(pads)
    gap = args.first_row_gap if args.first_row_gap is not None else 2 * spacing
    names = [v.name for v in m.vehicles]
    row_spacing = args.row_spacing if args.row_spacing is not None else 2 * spacing
    holds = dict(zip(names, hold_grid(len(names), x0=x_front + gap, y_centre=y_mid, spacing_m=spacing,
                                      cols=args.cols, row_spacing_m=row_spacing)))
    t_limit = ep.t_max_battery_s - args.tmax_margin_s
    log({"ev": "start", "fleet": len(names), "args": vars(args), "r_safe_m": ep.r_safe_m,
         "t_max_battery_s": ep.t_max_battery_s, "z_search": z_search, "z_return": z_return,
         "hold_points": holds, "pads": pads, "manifest_sha256": m.sha256, "guard_m": lim.guard_m})

    fleet = Fleet(m, sc, cfg, lim, cameras=True, log=log)
    cpu = Cpu()
    summary: dict = {"fleet": len(names), "r_safe_m": ep.r_safe_m, "t_max_battery_s": ep.t_max_battery_s,
                     "hold_points": holds, "gz_pids": cpu.gz, "sitl_pids": len(cpu.sitl)}
    phase = "out"
    k_out = 0                     # next drone to launch
    k_home = 0                    # next drone to bring home
    t_last_launch = -math.inf
    hold = {}
    wall0 = time.monotonic()
    ok = False
    try:
        fleet.connect()
        t0 = fleet.t
        summary["clock_offsets_s"] = {n: round(fleet.links[n].t - t0, 3) for n in names}
        next_row = t0
        c_prev = cpu.sample()
        homing = {n: "wait" for n in names}         # wait → climb → cross → over_pad → descend
        while True:
            t = fleet.tick(tick)
            fl = fleet.flyers
            # ------------------------------------------------------------ out, one at a time
            for n in names:
                f = fl[n]
                if f.state == LAUNCH and f.at_target():
                    h = holds[n]
                    f.goto(t, (h[0], h[1], z_search), "hold")
                elif f.state == GOTO and homing[n] == "wait" and f.settled():
                    f.mark(t, "at_hold")
            late = args.wall_deadline is not None and time.time() >= args.wall_deadline
            if late and phase in ("out", "hold") and "deadline" not in summary:
                summary["deadline"] = {"t": t, "phase": phase, "launched": k_out}
                log({"t": t, "ev": "wall_deadline", "phase": phase, "launched": k_out})
                if phase == "out":                   # nobody launches any more; home once everyone is settled
                    names[:] = [n for n in names if fl[n].state != IDLE]
                    summary["fleet_flown"] = len(names)
            if phase == "out":
                prev_ready = k_out == 0 or "at_hold" in fl[names[k_out - 1]].marks
                if k_out < len(names) and prev_ready and t - t_last_launch >= args.launch_gap_s:
                    fl[names[k_out]].launch(t, z_search)
                    t_last_launch = t
                    k_out += 1
                if k_out == len(names) and all("at_hold" in fl[n].marks for n in names):
                    phase = "hold"
                    hold = {"t0": t, "wall0": time.monotonic(), "cpu0": cpu.sample(),
                            "cam0": fleet.feed.stats(), "dec0": dict(fleet.frames_decoded)}
                    log({"t": t, "ev": "hold_start"})
            elif phase == "hold" and (t - hold["t0"] >= args.hold_s or "deadline" in summary):
                w1, c1, cam1 = time.monotonic(), cpu.sample(), fleet.feed.stats()
                sim_s, wall_s = t - hold["t0"], w1 - hold["wall0"]
                hold.update({"t1": t, "complete": t - hold["t0"] >= args.hold_s, "sim_s": round(sim_s, 2), "wall_s": round(wall_s, 2),
                             "rtf": round(sim_s / wall_s, 4), "cpu": Cpu.rates(hold["cpu0"], c1),
                             "frames": {n: {"received": cam1[n]["received"] - hold["cam0"][n]["received"],
                                            "dropped": cam1[n]["dropped"] - hold["cam0"][n]["dropped"],
                                            "decoded": fleet.frames_decoded[n] - hold["dec0"][n]}
                                        for n in names}})
                for k in ("cpu0", "cam0", "dec0"):
                    hold.pop(k)
                hold["frames_per_sim_s_mean"] = round(sum(v["received"] for v in hold["frames"].values())
                                                      / len(names) / sim_s, 2)
                hold["wall_s_for_2400_sim_s"] = round(2400.0 / hold["rtf"], 0)
                log({"t": t, "ev": "hold_end", **hold})
                summary["hold"] = hold
                phase = "home"
            # ------------------------------------------------------------ home, in take-off order
            if phase == "home":
                while k_home < len(names) and fl[names[k_home]].state == LANDED:
                    k_home += 1
                for i in range(k_home, min(k_home + 2, len(names))):
                    n, f = names[i], fl[names[i]]
                    prev = fl[names[i - 1]] if i > 0 else None
                    prev_desc = prev is None or prev.state == LANDED or (prev.state == DESCEND)
                    prev_low = prev is None or prev.state == LANDED or (
                        prev.state == DESCEND and prev.height() <= z_search - ground)
                    prev_down = prev is None or prev.state == LANDED
                    if homing[n] == "wait" and f.state == GOTO and prev_desc:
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
                        f.descend(t, cfg.land_capture_r_m)
                        homing[n] = "descend"
            # ------------------------------------------------------------ battery limit
            for n in names:
                f = fl[n]
                ta = f.marks.get("takeoff_cmd")
                if (ta is not None and f.state == GOTO and homing[n] in ("wait", "climb")
                        and t - ta >= t_limit and f.airborne):
                    f.land_here(t, f"airborne {t - ta:.0f} s, limit {ep.t_max_battery_s:.0f} s "
                                   f"- margin {args.tmax_margin_s:.0f} s")
                    homing[n] = "in_place"
            # ------------------------------------------------------------ once per simulated second
            if t >= next_row:
                next_row = t + 1.0
                c = cpu.sample()
                log({"t": t, "ev": "clock", "wall": round(c["wall"] - wall0, 3),
                     "airborne": sum(f.airborne for f in fl.values()), "phase": phase,
                     "states": {n: f.state for n, f in fl.items()}, **Cpu.rates(c_prev, c)})
                c_prev = c
                if int(t) % 30 == 0:
                    print(json.dumps({"t": round(t - t0), "wall": round(c["wall"] - wall0), "phase": phase,
                                      "airborne": sum(f.airborne for f in fl.values()),
                                      "min_sep": fleet.min_sep[0]}), flush=True)
            if phase == "home" and all(fl[n].state == LANDED for n in names):   # drones never launched stay IDLE
                ok = True
                break
            if t - t0 > args.max_sim_s:
                raise RuntimeError(f"not finished after {args.max_sim_s} simulated s")
        summary["sim_s_total"] = round(fleet.t - t0, 2)
        summary["wall_s_total"] = round(time.monotonic() - wall0, 2)
        summary["rtf_whole_run"] = round(summary["sim_s_total"] / summary["wall_s_total"], 4)
    except Exception as e:
        summary["error"] = f"{type(e).__name__}: {e}"
        log({"t": fleet.t, "ev": "error", "error": summary["error"]})
        fleet.emergency_land()
    finally:
        fl = fleet.flyers
        summary["marks"] = {n: f.marks for n, f in fl.items()}
        summary["sortie_s"] = {n: round(f.marks["disarmed"] - f.marks["takeoff_cmd"], 2)
                               for n, f in fl.items() if "disarmed" in f.marks and "takeoff_cmd" in f.marks}
        summary["landed_in_place"] = [n for n, f in fl.items() if "land_in_place" in f.marks]
        summary["min_sep_telemetry"] = dict(zip(("m", "t", "a", "b"), fleet.min_sep))
        summary["decodes"] = fleet.decodes
        summary["camera_total"] = fleet.feed.stats() if fleet.feed is not None else None
        summary["camera_errors"] = list(getattr(fleet.feed, "errors", []))[:10]
        summary["pass"] = ok
        (out / "summary.json").write_text(json.dumps(summary, indent=1, default=float), encoding="utf-8")
        logf.close()
        fleet.close()
    print(json.dumps({k: summary.get(k) for k in ("fleet", "pass", "error", "min_sep_telemetry")}, default=float))
    print(json.dumps(summary.get("hold", {}), default=float))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
