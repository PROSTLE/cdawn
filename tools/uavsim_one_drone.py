#!/usr/bin/env python3
"""W1.2 gate: fly one drone in the organisers' simulator through our MAVLink link (docs/05 W1.2).

Run inside the organisers' container while `uavsim up` is running:

    python3 tools/uavsim_one_drone.py --out <folder>  [--vehicle NAME] [--alt 20 --side 40 --speed 5]

Sequence: connect (system id checked against the manifest) → message rates → GUIDED → arm →
take off → gimbal to nadir → fly a square with velocity setpoints → fly back over the drone's own
pad (spawn pose from the manifest) → land there. Never RTL (S6).

Writes `<out>/link.jsonl` (commands, acknowledgements, status text, and one row per control tick
with the commanded and measured velocity, for the velocity-tracking measurement in docs/10 §8)
and `<out>/summary.json`. Exit code 0 only if the drone landed, disarmed, within `--pad-tol` of
its spawn point by its own telemetry. The judges' view comes from `uavsim review` afterwards.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdawn.backends.uavsim.link import MavLink  # noqa: E402
from cdawn.config.manifest import load_manifest_file  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", help="manifest path (default: $CDAWN_MANIFEST, then the uavsim default)")
    ap.add_argument("--vehicle", help="vehicle name from the manifest (default: the first)")
    ap.add_argument("--out", required=True, help="folder for link.jsonl and summary.json")
    ap.add_argument("--alt", type=float, default=20.0, help="flight height above home elevation, m")
    ap.add_argument("--side", type=float, default=40.0, help="side of the square, m")
    ap.add_argument("--speed", type=float, default=5.0, help="cruise speed cap, m/s")
    ap.add_argument("--gain", type=float, default=0.8, help="position error → velocity gain, 1/s")
    ap.add_argument("--tol", type=float, default=1.0, help="waypoint reached within this distance, m")
    ap.add_argument("--pad-tol", type=float, default=1.0, help="pass if landed within this of the spawn point, m")
    ap.add_argument("--settle-speed", type=float, default=0.2, help="hover above the pad until slower than this, m/s")
    ap.add_argument("--tick", type=float, default=0.1, help="setpoint period, simulation seconds")
    ap.add_argument("--source-system", type=int, default=250, help="our MAVLink system id (MAN §5.1)")
    ap.add_argument("--leg-timeout", type=float, default=120.0, help="per leg, simulation seconds")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    logf = (out / "link.jsonl").open("w", encoding="utf-8")

    def log(ev: dict) -> None:
        logf.write(json.dumps(ev, default=float) + "\n")

    manifest = load_manifest_file(args.manifest)
    veh = manifest.vehicle(args.vehicle) if args.vehicle else manifest.vehicles[0]
    pad = veh.spawn_enu
    log({"ev": "start", "vehicle": veh.name, "sysid": veh.sysid, "spawn_enu": pad,
         "manifest_sha256": manifest.sha256, "args": vars(args)})

    link = MavLink(veh, source_system=args.source_system, log=log)
    summary: dict = {"vehicle": veh.name, "sysid": veh.sysid, "spawn_enu": pad, "legs": []}
    ok = False
    try:
        link.connect()
        link.request_rates({"LOCAL_POSITION_NED": 10, "ATTITUDE": 10, "GLOBAL_POSITION_INT": 5,
                            "EXTENDED_SYS_STATE": 2})
        link.wait_until(lambda: link.tel.pos is not None, 30.0, "first position")
        summary["t_connected"] = link.t
        summary["start_pos_enu"] = link.tel.pos

        link.set_mode("GUIDED")
        link.arm()
        summary["t_armed"] = link.t
        link.takeoff(args.alt)
        link.wait_until(lambda: link.tel.pos[2] >= args.alt - args.tol, args.leg_timeout, "take-off height")
        summary["t_airborne"] = link.t

        link.gimbal_pitch(-90.0)
        link.wait_sim(2.0)
        summary["gimbal_pitch_deg_reported"] = link.tel.gimbal_pitch_deg

        last_sent = [-math.inf]

        def fly_to(x: float, y: float, z: float, name: str, settle: bool = False) -> dict:
            t0 = link.t

            def err() -> tuple[float, float, float]:
                p = link.tel.pos
                return (x - p[0], y - p[1], z - p[2])

            def tick() -> None:
                if link.t - last_sent[0] < args.tick:
                    return
                ex, ey, ez = err()
                vx, vy, vz = args.gain * ex, args.gain * ey, args.gain * ez
                h = math.hypot(vx, vy)
                if h > args.speed:
                    vx, vy = vx * args.speed / h, vy * args.speed / h
                vz = max(-args.speed, min(args.speed, vz))
                link.velocity_enu(vx, vy, vz)
                last_sent[0] = link.t
                log({"ev": "tick", "leg": name, "t": link.t, "cmd_vel": (vx, vy, vz),
                     "pos": link.tel.pos, "vel": link.tel.vel})

            def reached() -> bool:
                ex, ey, ez = err()
                close = math.hypot(ex, ey) <= args.tol and abs(ez) <= args.tol
                if settle:
                    v = link.tel.vel
                    close = close and math.hypot(v[0], v[1]) <= args.settle_speed
                return close

            link.wait_until(reached, args.leg_timeout, f"leg {name}", tick)
            ex, ey, ez = err()
            leg = {"leg": name, "target": (x, y, z), "t_start": t0, "t_end": link.t,
                   "duration_s": link.t - t0, "err_h_m": math.hypot(ex, ey), "err_z_m": ez}
            summary["legs"].append(leg)
            log({"ev": "leg", **leg})
            return leg

        x0, y0 = pad[0], pad[1]
        s = args.side
        for name, (dx, dy) in (("east", (s, 0.0)), ("north", (s, s)), ("west", (0.0, s)), ("pad", (0.0, 0.0))):
            fly_to(x0 + dx, y0 + dy, args.alt, name)
        fly_to(x0, y0, args.alt, "settle", settle=True)

        summary["t_land_cmd"] = link.t
        link.land_here()
        link.wait_until(lambda: not link.tel.armed, args.leg_timeout, "landed and disarmed")
        link.wait_sim(1.0)
        p = link.tel.pos
        summary["t_disarmed"] = link.t
        summary["landed_enu"] = p
        summary["landing_error_m"] = math.hypot(p[0] - x0, p[1] - y0)
        summary["rel_alt_m_after"] = link.tel.rel_alt_m
        ok = summary["landing_error_m"] <= args.pad_tol
        summary["pass"] = ok
    except Exception as e:                                    # report, then land if airborne
        summary["error"] = f"{type(e).__name__}: {e}"
        log({"ev": "error", "t": link.t, "error": summary["error"]})
        try:
            if link.tel.armed:
                link.land_here()
                summary["emergency_land"] = "commanded at current position"
        except Exception as e2:
            summary["emergency_land"] = f"failed: {e2}"
    finally:
        summary["statustext_tail"] = [s for _, s in list(link.tel.statustext)[-10:]]
        (out / "summary.json").write_text(json.dumps(summary, indent=1, default=float), encoding="utf-8")
        logf.close()
        link.close()
    print(json.dumps({k: summary.get(k) for k in ("vehicle", "pass", "landing_error_m", "error")}, default=float))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
