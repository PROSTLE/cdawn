#!/usr/bin/env python3
"""Brief B10 step 2: the checks a split chain (07 D133, D135) needs, for a conveyor flight in the organisers' simulator.

    python tools/uavsim_split_check.py <archive.tar.gz> <events.jsonl[.gz]> --manifest <manifest.json>
           --params <params.yaml> --conveyor-json <conveyor_check.json> [--scenario uavsim_forest_1000]
           [--markers 0,1,6,9] [--json out.json]

Run `tools/uavsim_conveyor_check.py` first: this tool takes its clock origin (`t_start`) and pose-log offset, and
rebuilds the schedule the runner flew the same way (`flown_schedule`). After the run (S17) it reads the judges' pose
log and `ground_truth.json` from the archive and our runner's event log. In a split chain the relay / search label of a
slot follows the sweep (`formation.is_link(ch, w, q)`); every role below is that label at the sample's sweep
coordinate `w` (`Schedule.w_at`). The drones of the chain are ordered by slot coordinate `q`, which is the chain's own
order on both designs (on a split chain slot q sits (q - 1) x `split_hop_m` along one curve gate -> arm -> line).

- S4: each pose sample's closest pair of airborne drones **on the same layer** (both within LAYER_TOL_M of the search
  or the return layer above their own pads; 3D distance), the closest few with where they happened (sweep position,
  schedule phase, role);
- S5: distance from `Schedule.where` on station, split into: still on a slot, during a slide (q between slots),
  at the sweep's ends (`w` within ENDS_M of `w_lo` or `w_hi`, where the arm straightens), and by role;
- S6: hops of the chain (mast, a drone at the waiting point or entering after its step time, then drones on station by
  `q`): the longest hop between two drones on station, with their roles; seconds with such a hop over `R_COMM` and the
  longest unbroken span of it; the mast -> waiting entrant hop apart, and the mast -> first drone on station;
- S7: the safety layer's interventions from the runner's `mission_end` (brief B10 step 1): count, acting count (some
  `dv` component over 0.01 m/s, the twin's rule), by `tag` and by sweep position; for each acting one, the other drone
  (the nearest airborne one in the pose log at that moment) and how far apart the two drones' scheduled points were;
- S2: for each marker in `--markers`, the closest a drone on a search slot (role search, on station, on the search
  layer) came to it horizontally, against the camera footprint's half-sizes at the search height;
- S10: `design_wall_s` from the `conveyor_schedule` event (what the schedule took to build on the machine);
- H3: every pose of every vehicle against the analyser's fence (`ChainInputs.fence`, recomputed from the run's manifest):
  the poses' extent and the margin to each side;
- H5: per conveyor landing, the scheduled descent start (`Schedule.descent_start`) -> ArduPilot's own `Disarming motors`
  status text (runner clock both), against `--tripwire-s` (07 D129, 34.5 s); the runner's `sortie_end` comes later.
"""
from __future__ import annotations

import argparse
import gzip
import itertools
import json
import math
import sys
import tarfile
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from uavsim_bag_check import AIRBORNE_M, find_bag, read_poses  # noqa: E402
from uavsim_conveyor_check import flown_schedule, interp, stats  # noqa: E402

from cdawn.autonomy import conveyor as cv  # noqa: E402
from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import LiveParams, load_manifest_file, load_params, load_scenario  # noqa: E402

# analysis thresholds (not world values; set by brief B10)
LAYER_TOL_M = 2.0        # "on a layer": within this of the search or the return layer above the own pad
ENDS_M = 25.0            # "at the sweep's ends": the outer 25 m of the sweep
SAMPLE_DT_S = 0.5        # sampling of the chain and of the tracking
ACTING_DV = 0.01         # the twin's rule for an intervention that changed the command (cdawn/twin/sim.py::finish)
TOP = 8


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("archive", type=Path)
    ap.add_argument("events", type=Path)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--params", required=True)
    ap.add_argument("--conveyor-json", required=True, type=Path)
    ap.add_argument("--scenario", default="uavsim_forest_1000")
    ap.add_argument("--markers", default="", help="marker ids to check against the search poses, e.g. 0,1,6,9")
    ap.add_argument("--tripwire-s", type=float, default=34.5, help="07 D129")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()

    sc = load_scenario(a.scenario).with_overrides({"policy": {"mode": "conveyor"}})
    man = load_manifest_file(a.manifest)
    live = LiveParams.from_eval(load_params(a.params), sc.num("comms.r_comm_ceiling_m"))
    cj = json.loads(a.conveyor_json.read_text(encoding="utf-8"))
    t_start, off = cj["t_start"], cj["clock"]["pose_minus_runner_s"]
    raw = (gzip.decompress(a.events.read_bytes()).decode("utf-8") if a.events.suffix == ".gz"
           else a.events.read_text(encoding="utf-8"))
    ev = [json.loads(x) for x in raw.splitlines() if x.strip()]
    cs = next(e for e in ev if e.get("ev") == "conveyor_schedule")
    s, how = flown_schedule(sc, man, live, cs)
    ch = s.ch
    pads = {v.name: tuple(v.spawn_enu[:3]) for v in man.vehicles}
    gx, gy, gz = man.gcs_pose_enu
    mast = (gx, gy, gz + sc.num("comms.gcs_antenna_m"))
    R = live.r_comm_m
    res: dict = {"schedule_rebuilt_with": f"formation.{how}", "split": bool(getattr(ch, "split", False)),
                 "n_slots": ch.n_slots, "w_lo": round(ch.w_lo, 2), "w_hi": round(ch.w_hi, 2),
                 "sweep_t0_mission_s": round(s.sweep_t0 - t_start, 2), "line_end_mission_s":
                 round(s.line_end_t - t_start, 2) if getattr(s, "line_end_t", None) is not None else None,
                 "design_wall_s": cs.get("design_wall_s"), "layers_agl_m": [s.zs, s.zr], "r_comm_m": R}

    with tempfile.TemporaryDirectory() as tmp:
        samples = read_poses(find_bag(a.archive, Path(tmp)))
        with tarfile.open(a.archive) as tf:
            gt_m = next(m for m in tf.getmembers() if m.name.endswith("ground_truth.json"))
            gt = json.load(tf.extractfile(gt_m))
    names = sorted({n for _, p in samples for n in p if n in pads})
    tracks = {n: [(t, p[n]) for t, p in samples if n in p] for n in names}
    z_min = {n: min(x[2] for _, x in tracks[n]) for n in names}
    entries = defaultdict(list)
    for e in ev:
        if e.get("ev") == "conveyor_entry":
            entries[e["drone"]].append((e["t"] + off, e["entry"]))

    def entry_at(n, tp):
        en = [x for x in entries.get(n, []) if x[0] <= tp + 1e-6]
        return en[-1][1] if en else None

    def sched(n, tp, e):                                    # scheduled point (world ENU) at pose time tp
        sp = s.where(tp - off, e, pads[n][:2])
        return sp, (sp.pos[0], sp.pos[1], pads[n][2] + sp.pos[2])

    def w_at(tp):
        return s.w_at(tp - off)

    def where_on_sweep(tp):
        if tp - off < s.sweep_t0:
            return "fill (sweep held)"
        w = w_at(tp)
        return "end" if (w - ch.w_lo <= ENDS_M or ch.w_hi - w <= ENDS_M) else "middle"

    def role(tp, q):
        return "link" if fm.is_link(ch, w_at(tp), q) else "search"

    def layer(n, x):
        h = x[2] - pads[n][2]
        if abs(h - s.zs) <= LAYER_TOL_M:
            return "search"
        if abs(h - s.zr) <= LAYER_TOL_M:
            return "return"
        return None

    def mt(tp):
        return round(tp - off - t_start, 1)

    def describe(n, tp):
        e = entry_at(n, tp)
        if e is None:
            return {"drone": n}
        sp, _ = sched(n, tp, e)
        d = {"drone": n, "entry": e, "phase": cv.PHASE_NAME[sp.phase]}
        if sp.phase == cv.STATION:
            d.update(q=round(sp.q, 2), role=role(tp, sp.q))
        return d

    # ---- S4: closest pair on the same layer, every pose sample (10 Hz)
    best_layer: dict = {}
    per_pair: dict = {}
    for t, poses in samples:
        groups = defaultdict(list)
        for n in names:
            x = poses.get(n)
            if x is None or x[2] <= z_min[n] + AIRBORNE_M:
                continue
            lay = layer(n, x)
            if lay:
                groups[lay].append(n)
        for lay, ns in groups.items():
            for p, q in itertools.combinations(sorted(ns), 2):
                d = math.dist(poses[p], poses[q])
                k = (lay, p, q)
                if k not in per_pair or d < per_pair[k][0]:
                    per_pair[k] = (d, t)
                if lay not in best_layer or d < best_layer[lay][0]:
                    best_layer[lay] = (d, t, p, q)
    closest = sorted(per_pair.items(), key=lambda kv: kv[1][0])[:TOP]
    res["same_layer_closest"] = {lay: round(v[0], 2) for lay, v in best_layer.items()}
    res["same_layer_pairs"] = [{"m": round(d, 2), "layer": lay, "t_pose": round(t, 1), "mission_t": mt(t),
                                "sweep": where_on_sweep(t), "w": round(w_at(t), 1),
                                "a": describe(p, t), "b": describe(q, t)}
                               for (lay, p, q), (d, t) in closest]

    # ---- S5 and S6: sample the chain and the tracking
    track = defaultdict(list)
    worst = {}
    hops_dd, over_s, span, longest_span, spans = [], 0.0, None, (0.0, None), []
    mast_wait, mast_first, worst_dd = [], [], (0.0, None)
    t, t_hi = samples[0][0], samples[-1][0]
    while t <= t_hi:
        on, waiting = [], []
        for n in names:
            x = interp(tracks[n], t)
            if x[2] <= z_min[n] + AIRBORNE_M:
                continue
            e = entry_at(n, t)
            if e is None:
                continue
            sp, p = sched(n, t, e)
            if sp.phase == cv.STATION:
                d = math.dist(p, x)
                slide = abs(sp.q - round(sp.q)) > 1e-3
                pos = where_on_sweep(t)
                rl = role(t, sp.q)
                for key in (("slide" if slide else "on_slot"), f"sweep_{pos.split(' ')[0]}", f"role_{rl}", "station_all"):
                    track[key].append(d)
                    if key not in worst or d > worst[key][0]:
                        worst[key] = (d, {"drone": n, "mission_t": mt(t), "q": round(sp.q, 2), "role": rl,
                                          "sweep": pos})
                on.append((sp.q, n, x, rl))
            elif sp.phase in (cv.WAIT, cv.ENTER) and s.clock.step_time(e) + off <= t:
                waiting.append((n, x))
        on.sort()
        if waiting:
            mast_wait.append(min(math.dist(mast, x) for _, x in waiting))
        if on:
            mast_first.append(math.dist(mast, on[0][2]))
        dd = [(math.dist(on[k][2], on[k + 1][2]), on[k], on[k + 1]) for k in range(len(on) - 1)]
        if dd:
            h = max(dd, key=lambda z: z[0])
            hops_dd.append(h[0])
            if h[0] > worst_dd[0]:
                worst_dd = (h[0], {"mission_t": mt(t), "sweep": where_on_sweep(t), "from": h[1][1], "to": h[2][1],
                                   "q": [round(h[1][0], 2), round(h[2][0], 2)], "roles": [h[1][3], h[2][3]]})
            if h[0] > R:
                over_s += SAMPLE_DT_S
                span = span or {"from_mission_t": mt(t), "q": [round(h[1][0], 2), round(h[2][0], 2)]}
                span["to_mission_t"] = mt(t)
            elif span:
                spans.append(span)
                span = None
        t += SAMPLE_DT_S
    if span:
        spans.append(span)
    for sp_ in spans:
        sp_["s"] = round(sp_["to_mission_t"] - sp_["from_mission_t"] + SAMPLE_DT_S, 1)
    res["tracking_station_m"] = {k: {**stats(v), "worst": worst[k][1]} for k, v in sorted(track.items())}
    res["hops"] = {"between_drones_on_station_m": {**stats(hops_dd), "worst": worst_dd[1]},
                   "station_hop_over_r_comm_s": over_s,
                   "longest_span_over_r_comm_s": max((x["s"] for x in spans), default=0.0),
                   "spans_over_r_comm": spans[:20],
                   "mast_to_waiting_entrant_m": stats(mast_wait),
                   "mast_to_first_on_station_m": stats(mast_first)}

    # ---- S7: the safety layer's interventions (runner's mission_end, brief B10 step 1)
    end = next((e for e in ev if e.get("ev") == "mission_end"), None)
    iv = (end or {}).get("safety_intervention_list")
    if iv is None:
        res["safety"] = {"logged": False}
    else:
        acting = [x for x in iv if max(abs(c) for c in x["dv"]) > ACTING_DV]
        rows = []
        for x in acting:
            tp = x["t"] + off
            me = interp(tracks[x["drone"]], tp) if x["drone"] in tracks else None
            other, od = None, math.inf
            for n in names:
                if n == x["drone"] or me is None:
                    continue
                y = interp(tracks[n], tp)
                if y[2] <= z_min[n] + AIRBORNE_M:
                    continue
                d = math.dist(me, y)
                if d < od:
                    other, od = n, d
            sd = None
            ea, eb = entry_at(x["drone"], tp), (entry_at(other, tp) if other else None)
            if ea is not None and eb is not None:
                sd = round(math.dist(sched(x["drone"], tp, ea)[1], sched(other, tp, eb)[1]), 2)
            rows.append({"mission_t": round(x["t"] - t_start, 1), "drone": x["drone"], "tag": x.get("tag"),
                         "dv": x["dv"], "min_cpa_m": x["min_cpa_m"], "other": other,
                         "pose_distance_m": round(od, 2) if other else None, "scheduled_points_m": sd,
                         "sweep": where_on_sweep(tp), "a": describe(x["drone"], tp),
                         "b": describe(other, tp) if other else None})
        res["safety"] = {"logged": True, "count": len(iv), "acting": len(acting),
                         "count_in_mission_end": end.get("safety_interventions"),
                         "acting_in_mission_end": end.get("safety_interventions_acting"),
                         "by_tag": dict(Counter(x.get("tag") for x in iv)),
                         "acting_by_tag": dict(Counter(x.get("tag") for x in acting)),
                         "acting_by_sweep": dict(Counter(r["sweep"] for r in rows)),
                         "acting_scheduled_under_25m": sum(1 for r in rows if r["scheduled_points_m"] is not None
                                                           and r["scheduled_points_m"] < 25.0),
                         "acting_list": rows}

    # ---- H3: every pose against the analyser's fence
    fx = s.inp.fence
    xs = [x[0] for _, p in samples for x in p.values()]
    ys = [x[1] for _, p in samples for x in p.values()]
    res["fence"] = {"box": [round(c, 2) for c in fx], "poses_x": [round(min(xs), 2), round(max(xs), 2)],
                    "poses_y": [round(min(ys), 2), round(max(ys), 2)],
                    "margin_m": {"west": round(min(xs) - fx[0], 2), "east": round(fx[1] - max(xs), 2),
                                 "south": round(min(ys) - fx[2], 2), "north": round(fx[3] - max(ys), 2)}}
    res["fence"]["exit"] = min(res["fence"]["margin_m"].values()) < 0.0

    # ---- H5: scheduled descent start -> ArduPilot's own disarm
    dis = defaultdict(list)
    for e in ev:
        if e.get("ev") == "statustext" and e.get("text") == "Disarming motors":
            dis[e["drone"]].append(e["t"])
    land = []
    for n in names:
        for _, en in entries.get(n, []):
            ds = s.descent_start(en)
            d = [x for x in dis.get(n, []) if x > ds]
            land.append({"drone": n, "entry": en, "descent_start_mission_s": round(ds - t_start, 2),
                         "to_ardupilot_disarm_s": round(d[0] - ds, 2) if d else None})
    got = [x["to_ardupilot_disarm_s"] for x in land if x["to_ardupilot_disarm_s"] is not None]
    res["landings_ardupilot"] = {"landings": len(land), "with_disarm": len(got), **stats(got),
                                 "min": round(min(got), 2) if got else None,
                                 "over_tripwire": [x for x in land if x["to_ardupilot_disarm_s"] is not None
                                                   and x["to_ardupilot_disarm_s"] > a.tripwire_s],
                                 "tripwire_s": a.tripwire_s,
                                 "without_disarm": [x for x in land if x["to_ardupilot_disarm_s"] is None]}

    # ---- S2: markers against the search poses
    if a.markers:
        hfov = sc.num("sensors.rgb.hfov_rad")
        half_w = s.zs * math.tan(hfov / 2.0)
        res["footprint_at_search_m"] = {"half_across_hfov": round(half_w, 2),
                                         "half_short_side_4x3": round(half_w * 3.0 / 4.0, 2)}
        rois = {int(r["marker"]["aruco_id"]): r for r in gt.get("rois", [])}      # appear_s: pose-log clock
        want = [int(m) for m in a.markers.split(",") if m.strip()]
        out = {}
        for mid in want:
            r = rois.get(mid)
            if r is None:
                out[mid] = None
                continue
            mx, my = r["marker"]["enu"][:2]                 # the plate, not the site's centre
            appear = r.get("appear_s")
            best = (math.inf, None)
            for n in names:
                for tp, x in tracks[n][::2]:
                    if x[2] <= z_min[n] + AIRBORNE_M or layer(n, x) != "search":
                        continue
                    if appear is not None and tp < appear:
                        continue
                    e = entry_at(n, tp)
                    if e is None:
                        continue
                    sp, _ = sched(n, tp, e)
                    if sp.phase != cv.STATION or role(tp, sp.q) != "search":
                        continue
                    d = math.hypot(x[0] - mx, x[1] - my)
                    if d < best[0]:
                        best = (d, {"drone": n, "mission_t": mt(tp), "q": round(sp.q, 2)})
            out[mid] = {"xy": [round(mx, 1), round(my, 1)], "appear_s": appear,
                        "closest_search_pose_m": round(best[0], 2) if best[1] else None, **(best[1] or {})}
        res["markers"] = out

    print(json.dumps(res, indent=1, default=str)[:30000])
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
