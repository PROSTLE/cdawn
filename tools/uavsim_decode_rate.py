#!/usr/bin/env python3
"""W1.5: ArUco decode rate on real frames against height and ground speed (docs/05 W1.5, docs/10 §8).

Run inside the organisers' container while `uavsim up` is running (one drone):

    python3 tools/uavsim_decode_rate.py --out <dir> [--heights 15,20,25,30,35] [--speeds 0,3,6,10]

1. Search: north–south lanes at the first height until a manifest marker is decoded; hover over
   **our own estimate** of it and average the estimates (S17: no site knowledge).
2. Passes: for each repeat, height and speed, fly a straight north–south line through that
   estimate (`--run-in` metres before and after) at that speed, or hover over it for `--hover-s`
   at speed 0. Lines alternate direction.
3. Every frame: project our estimate into the image with the pose and yaw at the frame's time; the
   marker is "in view" when the projected plate lies wholly inside the frame. Count in-view frames
   and those in which that id was decoded.
4. Go home over the own pad and land when the set is done or `--max-flight-s` is reached.

Writes `passes.jsonl` (one row per pass), `frames.jsonl` (one row per in-view frame: height,
speed, pixel position, apparent size, decoded or not), `summary.json` (the table, the estimate,
flight timeline). Truth is checked afterwards: `tools/uavsim_marker_error.py`-style comparison of
the estimate is in `summary.json` only when `--truth` is given **after** `uavsim down`.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cdawn.backends.uavsim.camera import CameraFeed  # noqa: E402
from cdawn.backends.uavsim.detect import ArucoDecoder, marker_obs  # noqa: E402
from cdawn.backends.uavsim.link import MavLink  # noqa: E402
from cdawn.config import load_scenario  # noqa: E402
from cdawn.config.geometry import CameraModel  # noqa: E402
from cdawn.config.manifest import load_manifest_file  # noqa: E402
from uavsim_marker_test import lanes  # noqa: E402


def pixel_of(cam: CameraModel, xy, cam_pos, yaw: float, ground_z: float) -> tuple[float, float]:
    """Inverse of detect.ground_point_nadir: world (x, y) on the ground → pixel (u, v)."""
    h = cam_pos[2] - ground_z
    dx, dy = xy[0] - cam_pos[0], xy[1] - cam_pos[1]
    c, s = math.cos(yaw), math.sin(yaw)
    fwd, right = dx * c + dy * s, dx * s - dy * c
    return cam.cx + right * cam.fx / h, cam.cy - fwd * cam.fy / h


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--manifest")
    ap.add_argument("--scenario", default="uavsim_forest_1000")
    ap.add_argument("--heights", default="15,20,25,30,35")
    ap.add_argument("--speeds", default="0,3,6,10")
    ap.add_argument("--offsets", default="0", help="across-track offsets of the pass line from the marker, m "
                    "(east of it; the marker then crosses the image off-centre: lane spacing)")
    ap.add_argument("--repeats", type=int, default=2)
    ap.add_argument("--markers", type=int, default=1, help="measure this many different markers, one after another")
    ap.add_argument("--save-heights", default="", help="save in-view frames (grey PNG) at these heights, for offline "
                    "detector tuning")
    ap.add_argument("--save-every", type=int, default=3, help="every n-th in-view frame at a save height")
    ap.add_argument("--run-in", type=float, default=40.0, help="metres of straight line before and after the marker")
    ap.add_argument("--hover-s", type=float, default=8.0)
    ap.add_argument("--search-speed", type=float, default=8.0)
    ap.add_argument("--transit-speed", type=float, default=6.0)
    ap.add_argument("--gain", type=float, default=0.8)
    ap.add_argument("--tol", type=float, default=1.5)
    ap.add_argument("--max-flight-s", type=float, default=1200.0,
                    help="the battery limit, sim s: the drone heads home when flight time + time to fly back at "
                         "--transit-speed + --land-margin-s reaches it (run 3 overran a fixed 1080 s cut-off)")
    ap.add_argument("--land-margin-s", type=float, default=120.0, help="landing time allowed (W2.1: 55-114 s)")
    ap.add_argument("--ground-z", type=float, default=0.0)
    ap.add_argument("--tick", type=float, default=0.1)
    ap.add_argument("--source-system", type=int, default=250)
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    f_link = (out / "link.jsonl").open("w", encoding="utf-8")
    f_pass = (out / "passes.jsonl").open("w", encoding="utf-8")
    f_frm = (out / "frames.jsonl").open("w", encoding="utf-8")

    def log(ev: dict) -> None:
        f_link.write(json.dumps(ev, default=float) + "\n")

    manifest = load_manifest_file(args.manifest)
    veh = manifest.vehicles[0]
    sc = load_scenario(args.scenario)
    hfov = sc.num("sensors.rgb.hfov_rad")
    plate = manifest.marker_size_m
    heights = [float(x) for x in args.heights.split(",")]
    speeds = [float(x) for x in args.speeds.split(",")]
    offsets = [float(x) for x in args.offsets.split(",")]
    save_h = {float(x) for x in args.save_heights.split(",") if x}
    if save_h:
        (out / "frames").mkdir(exist_ok=True)
    import cv2
    decoder = ArucoDecoder(manifest.marker_dictionary, manifest.marker_ids)
    pad = veh.spawn_enu
    link = MavLink(veh, source_system=args.source_system, log=log)
    feed = CameraFeed([veh], queue_len=60)
    S: dict = {"vehicle": veh.name, "heights": heights, "speeds": speeds, "offsets": offsets,
               "repeats": args.repeats, "passes": 0}
    cam = None
    state = {"target": None, "id": None, "pass": None, "est": []}
    visited: set[int] = set()
    S["markers"] = []
    last = [-math.inf]
    yaw_cmd = [math.pi / 2]

    def steer(tx, ty, tz, cap, yaw=None):
        p = link.tel.pos
        ex, ey, ez = tx - p[0], ty - p[1], tz - p[2]
        vx, vy = args.gain * ex, args.gain * ey
        h = math.hypot(vx, vy)
        if h > cap:
            vx, vy = vx * cap / h, vy * cap / h
        vz = max(-2.0, min(2.0, args.gain * ez))
        if yaw is not None:
            yaw_cmd[0] = yaw
        link.velocity_enu(vx, vy, vz, yaw_cmd[0])
        return math.hypot(ex, ey), abs(ez)

    def frames() -> None:
        """Decode waiting frames; feed the search estimate and the current pass's counts."""
        nonlocal cam
        for fr in feed.take(veh.name):
            if cam is None:
                cam = CameraModel.from_fov(fr.width, fr.height, hfov)
            pose, att = link.pose_at(fr.t), link.attitude_at(fr.t)
            if pose is None or att is None or pose.pos[2] - args.ground_z < 3.0:
                continue
            dets = decoder.decode(fr.gray)
            if state["id"] is None:
                for d in [d for d in dets if d.marker_id not in visited]:
                    o = marker_obs(veh.name, fr.t, d, cam, pose.pos, att.yaw, args.ground_z, 1.0, 0.2)
                    state["id"], state["target"] = d.marker_id, o.est_xy
                    log({"ev": "found", "t": fr.t, "id": d.marker_id, "est": o.est_xy})
                    break
                continue
            mine = [d for d in dets if d.marker_id == state["id"]]
            if state.get("refine") and mine:
                o = marker_obs(veh.name, fr.t, mine[0], cam, pose.pos, att.yaw, args.ground_z, 1.0, 0.2)
                state["est"].append(o.est_xy)
            ps = state["pass"]
            if ps is None or state["target"] is None:
                continue
            u, v = pixel_of(cam, state["target"], pose.pos, att.yaw, args.ground_z)
            half = 0.5 * plate * cam.fx / (pose.pos[2] - args.ground_z)
            if half <= u <= cam.width_px - half and half <= v <= cam.height_px - half:
                ps["in_view"] += 1
                hit = bool(mine)
                ps["decoded"] += hit
                fname = None
                if ps["h"] in save_h and ps["in_view"] % args.save_every == 0:
                    fname = f"m{state['id']}_h{ps['h']:.0f}_v{ps['v']:.0f}_{fr.seq:06d}.png"
                    cv2.imwrite(str(out / "frames" / fname), fr.gray)
                f_frm.write(json.dumps({"t": fr.t, "id": state["id"], "file": fname,
                                        "h": ps["h"], "v": ps["v"], "off": ps["off"], "rep": ps["rep"],
                                        "agl": round(pose.pos[2] - args.ground_z, 2),
                                        "speed": round(math.hypot(pose.vel[0], pose.vel[1]), 2),
                                        "u": round(u, 1), "v_px": round(v, 1), "plate_px": round(2 * half, 1),
                                        "decoded": hit,
                                        "side_px": round(mine[0].side_px, 1) if mine else None}) + "\n")

    def time_up() -> bool:
        p = link.tel.pos
        back = math.hypot(p[0] - pad[0], p[1] - pad[1]) / args.transit_speed
        return link.t - t_up + back + args.land_margin_s >= args.max_flight_s

    def run_until(done, tick_fn, timeout, what):
        def tick():
            frames()
            if link.t - last[0] >= args.tick:
                last[0] = link.t
                tick_fn()
        link.wait_until(done, timeout, what, tick=tick)

    ok = False
    try:
        feed.start()
        link.connect()
        link.request_rates({"LOCAL_POSITION_NED": 10, "ATTITUDE": 10, "GLOBAL_POSITION_INT": 5,
                            "EXTENDED_SYS_STATE": 2})
        link.wait_until(lambda: link.tel.pos is not None, 30.0, "first position")
        link.set_mode("GUIDED")
        link.arm()
        t_up = link.t
        h0 = heights[0]
        link.takeoff(h0)
        link.wait_until(lambda: link.tel.pos[2] >= h0 - 1.0, 120.0, "take-off height")
        link.gimbal_pitch(-90.0)
        link.wait_sim(2.0)
        feed.take(veh.name)
        S["gimbal_pitch_deg"] = link.tel.gimbal_pitch_deg

        # ---- 1. search until a marker is decoded
        link.pump(block=True)
        while cam is None:
            link.pump(block=True)
            frames()
        wps = lanes(manifest.extent_enu, cam.footprint_m(h0)[0] * 0.75, 10.0)
        wi = [0]

        def search_tick():
            if wi[0] < len(wps):
                tx, ty = wps[wi[0]]
                p = link.tel.pos
                yaw = math.atan2(ty - p[1], tx - p[0]) if math.hypot(tx - p[0], ty - p[1]) > 5 else None
                if steer(tx, ty, h0, args.search_speed, yaw)[0] <= args.tol:
                    wi[0] += 1
        stop = False
        for k in range(args.markers):
          state.update(id=None, target=None, est=[])
          state["pass"] = None
          run_until(lambda: state["id"] is not None or wi[0] >= len(wps) or time_up(),
                    search_tick, args.max_flight_s, "a marker")
          if state["id"] is None:
              if k == 0:
                  raise RuntimeError("no marker decoded during the search")
              break
          if k == 0:
              S["marker_id"], S["t_found"] = state["id"], link.t
          rec = {"id": state["id"], "t_found": link.t, "passes": 0}

          # ---- refine: hover over the first estimate at h0
          state["refine"] = True
          tx, ty = state["target"]
          run_until(lambda: math.hypot(link.tel.pos[0] - tx, link.tel.pos[1] - ty) < 0.5
                    and math.hypot(*link.tel.vel[:2]) < 0.2, lambda: steer(tx, ty, h0, args.transit_speed), 60, "over marker")
          t_r = link.t
          run_until(lambda: link.t - t_r >= args.hover_s, lambda: steer(tx, ty, h0, args.transit_speed), 30, "refine")
          state["refine"] = False
          if state["est"]:
              state["target"] = (sum(e[0] for e in state["est"]) / len(state["est"]),
                                 sum(e[1] for e in state["est"]) / len(state["est"]))
          rec["estimate"], rec["estimate_n"] = state["target"], len(state["est"])
          if k == 0:
              S["estimate"], S["estimate_n"] = state["target"], len(state["est"])
          mx, my = state["target"]
          log({"ev": "estimate", "t": link.t, "est": state["target"], "n": len(state["est"])})

          # ---- 2. passes
          direction = 1.0
          for rep in range(args.repeats):
              for h in heights:
                  for v, off in [(v, o) for v in speeds for o in (offsets if v > 0 else [0.0])]:
                      if time_up():
                          stop = True
                          break
                      ps = {"id": state["id"], "rep": rep, "h": h, "v": v, "off": off, "in_view": 0, "decoded": 0,
                            "t0": None}
                      lx = mx + off
                      if v == 0:
                          run_until(lambda: math.hypot(link.tel.pos[0] - mx, link.tel.pos[1] - my) < 0.7
                                    and abs(link.tel.pos[2] - h) < 0.7 and math.hypot(*link.tel.vel[:2]) < 0.2,
                                    lambda: steer(mx, my, h, args.transit_speed), 90, "hover point")
                          ps["t0"] = link.t
                          state["pass"] = ps
                          run_until(lambda: link.t - ps["t0"] >= args.hover_s,
                                    lambda: steer(mx, my, h, args.transit_speed), 30, "hover")
                      else:
                          y0, y1 = my - direction * args.run_in, my + direction * args.run_in
                          yaw = math.pi / 2 if direction > 0 else -math.pi / 2
                          run_until(lambda: math.hypot(link.tel.pos[0] - lx, link.tel.pos[1] - y0) < args.tol
                                    and abs(link.tel.pos[2] - h) < 0.7 and math.hypot(*link.tel.vel[:2]) < 0.3,
                                    lambda: steer(lx, y0, h, args.transit_speed, yaw), 120, "pass start")
                          ps["t0"] = link.t
                          state["pass"] = ps

                          def pass_tick(y1=y1, lx=lx):
                              p = link.tel.pos
                              ex, ez = lx - p[0], h - p[2]
                              vy = direction * v
                              vx = max(-1.0, min(1.0, args.gain * ex))
                              link.velocity_enu(vx, vy, max(-1.0, min(1.0, args.gain * ez)), yaw)
                          run_until(lambda y1=y1: direction * (link.tel.pos[1] - y1) >= 0, pass_tick,
                                    2 * args.run_in / v + 30, "pass end")
                          direction = -direction
                      state["pass"] = None
                      ps["t1"] = link.t
                      ps["rate"] = ps["decoded"] / ps["in_view"] if ps["in_view"] else None
                      f_pass.write(json.dumps(ps) + "\n")
                      f_pass.flush()
                      S["passes"] += 1
                      rec["passes"] += 1
                      log({"ev": "pass", **ps})
                  if stop:
                      break
              if stop:
                  break
          visited.add(state["id"])
          S["markers"].append(rec)
          if stop:
              break
        S["stopped_early"] = stop

        # ---- 3. home and land on the own pad
        run_until(lambda: math.hypot(link.tel.pos[0] - pad[0], link.tel.pos[1] - pad[1]) < 0.3
                  and math.hypot(*link.tel.vel[:2]) < 0.2,
                  lambda: steer(pad[0], pad[1], heights[1] if len(heights) > 1 else h0, args.transit_speed), 300,
                  "over pad")
        link.land_here()
        link.wait_until(lambda: not link.tel.armed, 180.0, "landed", tick=lambda: feed.take(veh.name))
        p = link.tel.pos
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
        (out / "summary.json").write_text(json.dumps(S, indent=1, default=float), encoding="utf-8")
        for f in (f_link, f_pass, f_frm):
            f.close()
        feed.stop()
        link.close()
    print(json.dumps({k: S.get(k) for k in ("marker_id", "markers", "estimate", "passes", "stopped_early", "flight_s",
                                            "landing_error_m", "error")}, default=float))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
