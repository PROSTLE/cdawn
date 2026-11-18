#!/usr/bin/env python3
"""Brief B09: the quantities B08 did not measure, for a conveyor flight in the organisers' simulator.

    python tools/uavsim_line_check.py <archive.tar.gz> <events.jsonl[.gz]> --manifest <manifest.json>
           --params <params.yaml> --conveyor-json <conveyor_check.json> [--scenario uavsim_forest_500]
           [--json out.json]

Run `tools/uavsim_conveyor_check.py` first: this tool takes the clock origin (`t_start`) and the
pose-log offset (`clock.pose_minus_runner_s`) from its JSON, rebuilds the same schedule, and reads
the judges' pose log and `ground_truth.json` from the archive and our runner's event log, after the
run (S17). It reports:

- per take-off: the speed 5 m before the waiting point (`Schedule.tm.entry_xy`) and how far past it
  the drone went, along the direction to the gate (`ch.gate_xy`) and in distance, between first
  coming within REACHED_M of it and the scheduled start of its entry to the line;
- arming -> `pilot_takeoff` and arming -> velocity control (`pilot_air`), per take-off;
- the slot keepers' distance from `Schedule.where` while another drone enters: from the entrant's
  step time to the end of its scheduled entry plus SETTLE_S, for the drone in slot 1 and for any
  drone on station;
- neighbours in the line: the mast, then a drone waiting at or entering from the waiting point (it
  relays while slot 1 is empty), then the drones on station by slot coordinate (all by
  `Schedule.where`, airborne in the pose log): smallest and largest hop, and the seconds in which any
  hop is longer than `R_COMM` (3D distance; the radio model's range test; the smallest hop is
  between two drones, the mast hop counts for the largest), before and after
  `--launch-until` (after it the line unwinds: no end rule on `main`);
- the sites reported to the GCS (`gcs_report`): first report per marker id, appearance
  (`ground_truth.json`, read after the run) -> report on the pose-log clock, and the sites that had
  appeared by the end of the pose log but were never reported.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import sys
import tarfile
import tempfile
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from uavsim_bag_check import AIRBORNE_M, find_bag, read_poses  # noqa: E402
from uavsim_conveyor_check import interp, stats  # noqa: E402

from cdawn.autonomy import conveyor as cv  # noqa: E402
from cdawn.config import LiveParams, load_manifest_file, load_params, load_scenario  # noqa: E402

# analysis thresholds (not world values)
REACHED_M = 3.0          # "came to the waiting point" (B08 review's overshoot script)
SPEED_AT_M = 5.0         # speed this far before the waiting point (B08 review's arrival table)
SETTLE_S = 5.0           # keep watching the slot keepers this long after an entry ends
HOP_DT_S = 0.5           # sampling of the line


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("archive", type=Path)
    ap.add_argument("events", type=Path)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--params", required=True)
    ap.add_argument("--conveyor-json", required=True, type=Path)
    ap.add_argument("--launch-until", type=float, default=None, help="the run's launch cut-off, mission seconds")
    ap.add_argument("--scenario", default="uavsim_forest_500")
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
    base = cv.schedule_from_scenario(sc, man, live.r_comm_m, live.r_safe_m, live.t_max_battery_s)
    if hasattr(base, "shifted"):                 # keeps the end rule's line end (B09 flight 2)
        s = base.shifted(t_start)
    else:                                          # code from before the end rule (B08, scouting flight)
        s = cv.Schedule(base.ch, base.inp, base.tm, base.clock.t0 + t_start, base.roster, base.descent,
                        base.landing_budget, base.swap)
    pads = {v.name: tuple(v.spawn_enu[:3]) for v in man.vehicles}
    gx, gy, gz = man.gcs_pose_enu
    mast = (gx, gy, gz + sc.num("comms.gcs_antenna_m"))
    R = live.r_comm_m
    W, G = s.tm.entry_xy, s.ch.gate_xy
    dW = math.dist(W, G)
    ux, uy = (G[0] - W[0]) / dW, (G[1] - W[1]) / dW
    res: dict = {"t_start": t_start, "pose_minus_runner_s": off, "waiting_point_xy": [round(c, 2) for c in W],
                 "gate_xy": [round(c, 2) for c in G], "waiting_point_to_gate_m": round(dW, 2),
                 "mast_enu": [round(c, 2) for c in mast], "r_comm_m": R}

    with tempfile.TemporaryDirectory() as tmp:
        samples = read_poses(find_bag(a.archive, Path(tmp)))
        with tarfile.open(a.archive) as tf:
            gt_m = next(m for m in tf.getmembers() if m.name.endswith("ground_truth.json"))
            gt = json.load(tf.extractfile(gt_m))
    names = sorted({n for _, p in samples for n in p if n in pads})
    tracks = {n: [(t, p[n]) for t, p in samples if n in p] for n in names}
    z_min = {n: min(x[2] for _, x in tracks[n]) for n in names}
    t_end_pose = samples[-1][0]

    entries = defaultdict(list)
    for e in ev:
        if e.get("ev") == "conveyor_entry":
            entries[e["drone"]].append((e["t"] + off, e["entry"]))

    def entry_at(n, tp):
        en = [x for x in entries.get(n, []) if x[0] <= tp + 1e-6]
        return en[-1][1] if en else None

    def sched(n, tp, e):
        sp = s.where(tp - off, e, pads[n][:2])
        return sp, (sp.pos[0], sp.pos[1], pads[n][2] + sp.pos[2])

    # ---- take-offs: arming -> air, speed before the waiting point, overshoot
    tos = []
    for e in ev:
        if e.get("ev") != "pilot_arming":
            continue
        n, ta = e["drone"], e["t"]
        tk = next((x["t"] for x in ev if x.get("ev") == "pilot_takeoff" and x["drone"] == n and x["t"] >= ta), None)
        tair = next((x["t"] for x in ev if x.get("ev") == "pilot_air" and x["drone"] == n and x["t"] >= ta), None)
        ent = entry_at(n, ta + off + 0.5)
        rec = {"drone": n, "entry": ent, "arming_mission_t": round(ta - t_start, 1),
               "pad_to_waiting_point_m": round(math.dist(pads[n][:2], W), 1),
               "arm_to_takeoff_cmd_s": round(tk - ta, 2) if tk else None,
               "arm_to_velocity_control_s": round(tair - ta, 2) if tair else None}
        if ent is not None:
            enter_t = s.clock.step_time(ent) + s.tm.climb_s + s.tm.slide_s + off   # pose time
            seg = [(t, x) for t, x in tracks[n] if ta + off <= t <= enter_t]
            v5, reached, best_al, best_d = None, False, 0.0, 0.0
            for i in range(2, len(seg)):
                (t0, p0), (t1, p1) = seg[i - 2], seg[i]            # over two pose intervals (0.2 s)
                d = math.dist(p1[:2], W)
                if v5 is None and d <= SPEED_AT_M and t1 > t0:
                    v5 = math.dist(p0[:2], p1[:2]) / (t1 - t0)
                if d <= REACHED_M:
                    reached = True
                if reached:
                    al = (p1[0] - W[0]) * ux + (p1[1] - W[1]) * uy
                    best_al = max(best_al, al)
                    if al > 0:
                        best_d = max(best_d, d)
            rec.update({"speed_5m_before_mps": round(v5, 2) if v5 is not None else None,
                        "reached_waiting_point": reached,
                        "past_towards_line_m": round(best_al, 2), "past_distance_m": round(best_d, 2)})
        tos.append(rec)
    res["takeoffs"] = tos
    res["arm_to_velocity_control_s"] = stats([x["arm_to_velocity_control_s"] for x in tos
                                               if x["arm_to_velocity_control_s"] is not None])
    res["speed_5m_before_mps"] = stats([x["speed_5m_before_mps"] for x in tos if x.get("speed_5m_before_mps") is not None])
    res["past_distance_m"] = stats([x["past_distance_m"] for x in tos if "past_distance_m" in x])

    # ---- the line at each sample: who is on station, slot coordinate, pose
    t_lo, t_hi = samples[0][0], t_end_pose
    line = []                                   # (t, [(q, name, pose)])
    t = t_lo
    while t <= t_hi:
        on = []
        for n in names:
            x = interp(tracks[n], t)
            if x[2] <= z_min[n] + AIRBORNE_M:
                continue
            e = entry_at(n, t)
            if e is None:
                continue
            sp, p = sched(n, t, e)
            if sp.phase == cv.STATION:
                on.append((sp.q, n, x, math.dist(p, x)))
            elif sp.phase in (cv.WAIT, cv.ENTER) and s.clock.step_time(e) + off <= t:
                on.append((0.0, n, x, None))                    # at the gate end of the line, not a slot
        line.append((t, sorted(on)))
        t += HOP_DT_S

    # ---- slot keepers while another drone enters
    keep_all, keep_s1 = [], []
    worst_all = (0.0, None)
    for n in names:
        for tp, e in entries[n]:
            t0 = s.clock.step_time(e) + off
            t1 = t0 + s.tm.climb_s + s.tm.slide_s + s.tm.enter_s + SETTLE_S
            for tt, on in line:
                if not (t0 <= tt <= t1):
                    continue
                for q, m, x, d in on:
                    if m == n or d is None:
                        continue
                    keep_all.append(d)
                    if d > worst_all[0]:
                        worst_all = (d, {"keeper": m, "slot_q": round(q, 2), "entrant": n, "entry": e,
                                         "mission_t": round(tt - off - t_start, 1)})
                    if abs(q - 1.0) < 1e-6:
                        keep_s1.append(d)
    res["slot_keepers_while_entering_m"] = {"slot1": stats(keep_s1), "any_slot": stats(keep_all),
                                            "worst": {"m": round(worst_all[0], 2), **(worst_all[1] or {})}}

    # ---- neighbours in the line, before and after the launch cut-off
    cut = None if a.launch_until is None else t_start + a.launch_until + off      # pose time

    def hop_stats(t_from, t_to):
        hops_all, over_s, whole_s, line_s = [], 0.0, 0.0, 0.0
        worst_hop, over_spans, cur = (0.0, None), [], None
        least_hop, dd_all = (math.inf, None), []
        where_over = {}                                   # which hop is over R_COMM: its place from the mast, and slots
        for tt, on in line:
            if not (t_from <= tt < t_to):
                continue
            if not on:
                if cur:
                    over_spans.append(cur)
                    cur = None
                continue
            line_s += HOP_DT_S
            if sum(1 for q, *_ in on if q >= 1.0) == s.ch.n_slots:
                whole_s += HOP_DT_S
            pts = [("mast", mast)] + [(m, x) for _, m, x, _ in on]
            hops = [(math.dist(pts[k][1], pts[k + 1][1]), pts[k][0], pts[k + 1][0]) for k in range(len(pts) - 1)]
            hops_all.extend(h for h, _, _ in hops)
            hmax = max(hops)
            dd = [h for h in hops if h[1] != "mast"]           # between two drones (the mast is not a neighbour pair)
            dd_all.extend(h for h, _, _ in dd)
            hmin = min(dd) if dd else (math.inf, None, None)
            if hmin[0] < least_hop[0]:
                least_hop = (hmin[0], {"from": hmin[1], "to": hmin[2], "in_line": len(on),
                                        "phases": [q for q, *_ in on], "mission_t": round(tt - off - t_start, 1)})
            if hmax[0] > worst_hop[0]:
                worst_hop = (hmax[0], {"from": hmax[1], "to": hmax[2], "in_line": len(on),
                                        "mission_t": round(tt - off - t_start, 1)})
            if hmax[0] > R:
                over_s += HOP_DT_S
                k = hops.index(hmax)
                qs = [None] + [q for q, *_ in on]
                key = f"hop {k} (mast=0) of {len(hops)}, slots {qs[k] if qs[k] is None else round(qs[k], 1)}->{round(qs[k + 1], 1)}"
                where_over[key] = round(where_over.get(key, 0.0) + HOP_DT_S, 2)
                cur = cur or {"from_mission_t": round(tt - off - t_start, 1)}
                cur["to_mission_t"] = round(tt - off - t_start, 1)
            elif cur:
                over_spans.append(cur)
                cur = None
        if cur:
            over_spans.append(cur)
        return {"hop_m": {"min_between_drones": round(min(dd_all), 2) if dd_all else None,
                          **{k: v for k, v in stats(hops_all).items() if k not in ("max",)},
                          "max": round(max(hops_all), 2) if hops_all else None,
                          "worst": {"m": round(worst_hop[0], 2), **(worst_hop[1] or {})},
                          "closest": {"m": round(least_hop[0], 2), **(least_hop[1] or {})}},
                "line_present_s": line_s, "all_slots_held_s": whole_s, "a_hop_over_r_comm_s": over_s,
                "spans_over_r_comm": over_spans[:40],
                "over_r_comm_where_s": dict(sorted(where_over.items(), key=lambda kv: -kv[1])[:20])}

    res["line"] = {"whole_run": hop_stats(-math.inf, math.inf)}
    if cut is not None:
        res["line"]["to_launch_cutoff"] = hop_stats(-math.inf, cut)
        res["line"]["after_launch_cutoff"] = hop_stats(cut, math.inf)

    # ---- sites: appearance -> first report
    rois = gt.get("rois", [])
    first = {}
    for e in ev:
        if e.get("ev") == "gcs_report" and e.get("marker_id") is not None and e["marker_id"] not in first:
            first[e["marker_id"]] = e
    sites = []
    for r in rois:
        mid = (r.get("marker") or {}).get("aruco_id")
        rep = first.get(mid)
        rec = {"marker_id": mid, "type": r.get("type"), "enu": r.get("enu"), "appear_s": r.get("appear_s"),
               "appeared_in_run": r.get("appear_s") is not None and r["appear_s"] <= t_end_pose}
        if rep:
            tr = rep["t"] + off
            rec.update({"reported_mission_t": round(rep["t"] - t_start, 1), "by": rep.get("drone"),
                        "appear_to_report_s": round(tr - r["appear_s"], 1),
                        "detect_to_report_s": rep.get("latency_s"),
                        "report_xy_err_m": round(math.dist(rep["xy"], r["enu"][:2]), 2) if rep.get("xy") else None})
        sites.append(rec)
    res["sites"] = {"in_ground_truth": len(rois), "appeared_in_run": sum(1 for x in sites if x["appeared_in_run"]),
                    "reported": sum(1 for x in sites if "reported_mission_t" in x),
                    "appear_to_report_s": stats([x["appear_to_report_s"] for x in sites if "appear_to_report_s" in x]),
                    "list": sites, "pose_log_end_s": round(t_end_pose, 1)}

    print(json.dumps({k: v for k, v in res.items() if k != "takeoffs"}, indent=1, default=str)[:20000])
    print("takeoffs:")
    for x in tos:
        print("  ", json.dumps(x))
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
