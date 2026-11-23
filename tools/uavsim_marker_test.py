#!/usr/bin/env python3
"""W1.3 + W1.4 gate: camera frames with pose, ArUco decode and ground position, one drone, in the
organisers' simulator (docs/05 W1.3, W1.4; docs/10 §4, §8).

Run inside the organisers' container while `uavsim up` is running:

    python3 tools/uavsim_marker_test.py --out <folder> [--alt 20 --speed 8 --hover-s 10 --max-search-s 600]

The drone knows nothing about where the sites are (S17): it flies north–south lanes over the
search area from the manifest, spaced from the camera footprint at the flight height. When it
decodes a marker id it has not visited yet, it flies over **its own estimate** of that marker,
hovers for `--hover-s` simulation seconds decoding every frame, then resumes the lanes. After
`--max-search-s`, or when every manifest id is visited, it flies to its own pad and lands. Never RTL.

Writes into `--out`:
  detections.jsonl  one row per decoded marker in a frame: frame time, pixel centre and side,
                    the pose and yaw at the frame time, the estimate, the phase (search / hover)
  frames.jsonl      one row per saved frame (every `--save-every`-th, and up to `--save-hits`
                    frames with a detection): time, pose, yaw, file name
  frames/*.png      those frames
  link.jsonl        commands, acks, status text, control ticks
  summary.json      frame counts (received, processed, dropped), decode counts, camera model,
                    autopilot parameters that matter for safety, timeline
Ground truth is compared **after** `uavsim down` with tools/uavsim_marker_error.py.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdawn.backends.uavsim.camera import CameraFeed  # noqa: E402
from cdawn.backends.uavsim.detect import ArucoDecoder, marker_obs  # noqa: E402
from cdawn.backends.uavsim.link import MavLink  # noqa: E402
from cdawn.config import load_scenario  # noqa: E402
from cdawn.config.geometry import CameraModel  # noqa: E402
from cdawn.config.manifest import load_manifest_file  # noqa: E402

SAFETY_PARAMS = ("FENCE_ENABLE", "FENCE_TYPE", "FENCE_ACTION", "FENCE_RADIUS", "BATT_FS_LOW_ACT",
                 "FS_GCS_ENABLE", "WP_YAW_BEHAVIOR", "MNT1_TYPE", "MNT1_DEFLT_MODE", "DISARM_DELAY")


def lanes(extent: tuple[float, float, float, float], spacing: float, margin: float) -> list[tuple[float, float]]:
    """North–south lanes over the extent (xmin, xmax, ymin, ymax), west first, boustrophedon."""
    xmin, xmax, ymin, ymax = extent
    n = max(1, math.ceil((xmax - xmin) / spacing))
    step = (xmax - xmin) / n
    pts = []
    for i in range(n):
        x = xmin + step * (i + 0.5)
        ys = (ymin + margin, ymax - margin) if i % 2 == 0 else (ymax - margin, ymin + margin)
        pts += [(x, ys[0]), (x, ys[1])]
    return pts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--manifest")
    ap.add_argument("--vehicle")
    ap.add_argument("--scenario", default="uavsim_forest_1000", help="for the camera's declared field of view")
    ap.add_argument("--alt", type=float, default=20.0, help="search and hover height above the ground, m")
    ap.add_argument("--speed", type=float, default=8.0, help="search speed cap, m/s")
    ap.add_argument("--overlap", type=float, default=0.25, help="lane overlap as a fraction of the footprint width")
    ap.add_argument("--margin", type=float, default=10.0, help="lane ends this far inside the area, m")
    ap.add_argument("--gain", type=float, default=0.8)
    ap.add_argument("--tol", type=float, default=2.0, help="lane waypoint reached within this, m")
    ap.add_argument("--hover-tol", type=float, default=1.0, help="hover starts within this of the estimate, m")
    ap.add_argument("--hover-s", type=float, default=10.0, help="hover time over each new marker, sim s")
    ap.add_argument("--max-search-s", type=float, default=600.0, help="search time before going home, sim s")
    ap.add_argument("--max-sortie-s", type=float, default=1080.0, help="go home at this flight time whatever else, sim s")
    ap.add_argument("--ground-z", type=float, default=0.0, help="flat ground height in the ENU frame (home elevation)")
    ap.add_argument("--px-sigma", type=float, default=1.0)
    ap.add_argument("--pose-sigma", type=float, default=0.2, help="m, from the W1.2 EKF-against-truth measurement")
    ap.add_argument("--queue", type=int, default=30, help="frame queue length per drone")
    ap.add_argument("--save-every", type=int, default=100)
    ap.add_argument("--save-hits", type=int, default=40)
    ap.add_argument("--tick", type=float, default=0.1)
    ap.add_argument("--source-system", type=int, default=250)
    args = ap.parse_args()

    import cv2

    out = Path(args.out)
    (out / "frames").mkdir(parents=True, exist_ok=True)
    f_link = (out / "link.jsonl").open("w", encoding="utf-8")
    f_det = (out / "detections.jsonl").open("w", encoding="utf-8")
    f_frm = (out / "frames.jsonl").open("w", encoding="utf-8")

    def log(ev: dict) -> None:
        f_link.write(json.dumps(ev, default=float) + "\n")

    manifest = load_manifest_file(args.manifest)
    veh = manifest.vehicle(args.vehicle) if args.vehicle else manifest.vehicles[0]
    sc = load_scenario(args.scenario)
    hfov = sc.num("sensors.rgb.hfov_rad")
    decoder = ArucoDecoder(manifest.marker_dictionary, manifest.marker_ids)
    pad = veh.spawn_enu
    log({"ev": "start", "vehicle": veh.name, "manifest_sha256": manifest.sha256, "args": vars(args)})

    link = MavLink(veh, source_system=args.source_system, log=log)
    feed = CameraFeed([veh], queue_len=args.queue)
    S: dict = {"vehicle": veh.name, "decoder_api": decoder.api, "dictionary": manifest.marker_dictionary,
               "visited": [], "hovers": [], "frames_processed": 0, "decodes": 0, "frames_with_decode": 0}
    cam: CameraModel | None = None
    ok = False
    try:
        feed.start()
        link.connect()
        link.request_rates({"LOCAL_POSITION_NED": 10, "ATTITUDE": 10, "GLOBAL_POSITION_INT": 5,
                            "EXTENDED_SYS_STATE": 2})
        S["autopilot_params"] = {}
        for n in SAFETY_PARAMS:
            try:
                S["autopilot_params"][n] = link.param_get(n)
            except Exception as e:
                S["autopilot_params"][n] = f"unread: {e}"
        link.wait_until(lambda: link.tel.pos is not None, 30.0, "first position")
        link.set_mode("GUIDED")
        link.arm()
        t_up = link.t
        S["t_armed"] = t_up
        link.takeoff(args.alt)
        link.wait_until(lambda: link.tel.pos[2] >= args.alt - 1.0, 120.0, "take-off height")
        link.gimbal_pitch(-90.0)
        link.wait_sim(2.0)
        S["gimbal_pitch_deg"] = link.tel.gimbal_pitch_deg
        feed.take(veh.name)                                    # discard frames from before nadir

        # camera model: declared HFOV (scenario) and the real frame size
        while cam is None:
            link.pump(block=True)
            fr = feed.take(veh.name)
            if fr:
                cam = CameraModel.from_fov(fr[-1].width, fr[-1].height, hfov)
        foot_w, foot_l = cam.footprint_m(args.alt)
        spacing = foot_w * (1.0 - args.overlap)
        wps = lanes(manifest.extent_enu, spacing, args.margin)
        S.update(camera={"width": cam.width_px, "height": cam.height_px, "fx": cam.fx, "hfov_rad": hfov,
                         "source": cam.source},
                 footprint_m=(foot_w, foot_l), lane_spacing_m=spacing, lanes=len(wps) // 2)
        log({"ev": "plan", "waypoints": wps, "spacing": spacing})

        phase, wi = "search", 0
        t_search0 = link.t
        hover = None                    # {"id", "target", "t_start"}
        last_tick = [-math.inf]
        yaw_cmd = math.pi / 2
        saved_hits = 0
        dets_this_hover: list[dict] = []

        def steer(tx: float, ty: float, tz: float, cap: float, yaw: float) -> tuple[float, float]:
            p = link.tel.pos
            ex, ey, ez = tx - p[0], ty - p[1], tz - p[2]
            vx, vy, vz = args.gain * ex, args.gain * ey, args.gain * ez
            h = math.hypot(vx, vy)
            if h > cap:
                vx, vy = vx * cap / h, vy * cap / h
            vz = max(-cap, min(cap, vz))
            link.velocity_enu(vx, vy, vz, yaw)
            log({"ev": "tick", "phase": phase, "t": link.t, "cmd_vel": (vx, vy, vz), "pos": p, "vel": link.tel.vel})
            return math.hypot(ex, ey), abs(ez)

        while True:
            link.pump(block=True)
            # ---- frames
            for fr in feed.take(veh.name):
                S["frames_processed"] += 1
                dets = decoder.decode(fr.gray)
                pose, att = link.pose_at(fr.t), link.attitude_at(fr.t)
                if pose is None or att is None:
                    continue
                save = (fr.seq % args.save_every == 0) or (dets and saved_hits < args.save_hits)
                if save:
                    name = f"f{fr.seq:06d}.png"
                    cv2.imwrite(str(out / "frames" / name), fr.gray)
                    saved_hits += 1 if dets else 0
                    f_frm.write(json.dumps({"seq": fr.seq, "t": fr.t, "t_proc": link.t, "pos": pose.pos,
                                            "yaw": att.yaw, "roll": att.roll, "pitch": att.pitch,
                                            "ids": [d.marker_id for d in dets], "file": name}) + "\n")
                if dets:
                    S["frames_with_decode"] += 1
                for d in dets:
                    S["decodes"] += 1
                    obs = marker_obs(veh.name, fr.t, d, cam, pose.pos, att.yaw, args.ground_z,
                                     args.px_sigma, args.pose_sigma)
                    row = {"t": fr.t, "t_proc": link.t, "seq": fr.seq, "id": d.marker_id, "px": d.centre_px,
                           "side_px": d.side_px, "pos": pose.pos, "vel": pose.vel, "yaw": att.yaw,
                           "roll": att.roll, "pitch": att.pitch, "est": obs.est_xy, "sigma": obs.sigma_m,
                           "phase": phase, "hover_id": hover["id"] if hover else None}
                    f_det.write(json.dumps(row) + "\n")
                    if phase == "hover" and hover and d.marker_id == hover["id"] and hover["t_start"] is not None:
                        dets_this_hover.append(row)
                    if phase == "search" and d.marker_id not in S["visited"]:
                        phase = "hover"
                        hover = {"id": d.marker_id, "target": obs.est_xy, "t_seen": fr.t, "t_start": None}
                        dets_this_hover = []
                        log({"ev": "hover_begin", "t": link.t, "id": d.marker_id, "target": obs.est_xy})
            # ---- control
            if link.t - last_tick[0] < args.tick:
                continue
            last_tick[0] = link.t
            flight = link.t - t_up
            if phase in ("search", "hover") and (flight > args.max_sortie_s or link.t - t_search0 > args.max_search_s
                                                  or len(S["visited"]) == len(manifest.marker_ids)):
                phase = "home"
                log({"ev": "go_home", "t": link.t, "flight_s": flight})
            if phase == "search":
                if wi >= len(wps):
                    phase = "home"
                    continue
                tx, ty = wps[wi]
                p = link.tel.pos
                if math.hypot(tx - p[0], ty - p[1]) > args.tol:
                    yaw_cmd = math.atan2(ty - p[1], tx - p[0]) if math.hypot(tx - p[0], ty - p[1]) > 5 else yaw_cmd
                eh, _ = steer(tx, ty, args.alt, args.speed, yaw_cmd)
                if eh <= args.tol:
                    wi += 1
            elif phase == "hover":
                tx, ty = hover["target"]
                eh, ez = steer(tx, ty, args.alt, args.speed, yaw_cmd)
                v = link.tel.vel
                if hover["t_start"] is None and eh <= args.hover_tol and math.hypot(v[0], v[1]) < 0.3:
                    hover["t_start"] = link.t
                if hover["t_start"] is not None and link.t - hover["t_start"] >= args.hover_s:
                    ests = [r["est"] for r in dets_this_hover]
                    mean = (sum(e[0] for e in ests) / len(ests), sum(e[1] for e in ests) / len(ests)) if ests else None
                    rec = {"id": hover["id"], "first_est": hover["target"], "t_seen": hover["t_seen"],
                           "t_hover_start": hover["t_start"], "t_hover_end": link.t, "n": len(ests),
                           "mean_est": mean, "hover_pos": link.tel.pos}
                    S["hovers"].append(rec)
                    S["visited"].append(hover["id"])
                    log({"ev": "hover_end", **rec})
                    phase, hover = "search", None
            elif phase == "home":
                eh, ez = steer(pad[0], pad[1], args.alt, args.speed,
                               math.atan2(pad[1] - link.tel.pos[1], pad[0] - link.tel.pos[0])
                               if math.hypot(pad[0] - link.tel.pos[0], pad[1] - link.tel.pos[1]) > 5 else yaw_cmd)
                v = link.tel.vel
                if eh <= 0.5 and math.hypot(v[0], v[1]) < 0.2:
                    break
        S["t_land_cmd"] = link.t
        S["search_s"] = link.t - t_search0
        S["lanes_done"] = wi // 2
        link.land_here()
        link.wait_until(lambda: not link.tel.armed, 180.0, "landed and disarmed",
                        tick=lambda: feed.take(veh.name))
        p = link.tel.pos
        S["t_disarmed"] = link.t
        S["flight_s"] = link.t - t_up
        S["landing_error_m"] = math.hypot(p[0] - pad[0], p[1] - pad[1])
        ok = True
    except Exception as e:
        S["error"] = f"{type(e).__name__}: {e}"
        log({"ev": "error", "t": link.t, "error": S["error"]})
        try:
            if link.tel.armed:
                link.land_here()
                S["emergency_land"] = "commanded at current position"
        except Exception as e2:
            S["emergency_land"] = f"failed: {e2}"
    finally:
        S["camera_stats"] = feed.stats()
        S["camera_errors"] = feed.errors[:10]
        S["rejected_ids"] = decoder.rejected_ids
        S["statustext_tail"] = [s for _, s in list(link.tel.statustext)[-10:]]
        (out / "summary.json").write_text(json.dumps(S, indent=1, default=float), encoding="utf-8")
        for f in (f_link, f_det, f_frm):
            f.close()
        feed.stop()
        link.close()
    print(json.dumps({k: S.get(k) for k in ("visited", "decodes", "frames_processed", "camera_stats",
                                            "landing_error_m", "flight_s", "error")}, default=float))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
