#!/usr/bin/env python3
"""Brief B09 flight 3 (B02 sixth review, 07 D131): landings against take-offs from pads near them.

    python tools/uavsim_apron_gap.py <archive.tar.gz> <events.jsonl[.gz]> --manifest <manifest.json>
           --params <params.yaml> --conveyor-json <conveyor_check.json> [--scenario uavsim_forest_1000] [--json out]

After the run (S17), from the judges' pose log and our runner's event log. For every conveyor landing
(the `landings` of `tools/uavsim_conveyor_check.py`, with its clock offset):

1. scheduled descent start -> disarm, against D129's tripwire (`--tripwire-s`, 34.5 s);
2. the gap from that landing's disarm to the next take-off from another pad within R_SAFE + buffer
   (`policy.separation_buffer_m`) of the lander's pad: `pilot_arming`, `pilot_takeoff` and lift-off
   (pose log, the judges' airborne height) each minus the disarm. "Next" is the first such arming after
   the lander's scheduled descent start, so a take-off that starts while the lander is still coming
   down gives a negative gap.

And every overlap: a take-off from a pad within that radius whose climb (arming -> `pilot_air`) overlaps
the lander's descent (scheduled descent start -> disarm), with the two drones' closest 3-D distance in
the overlap and the take-off drone's largest horizontal distance from its own pad while below the
search layer. This runner (`487ddea`) does not log the safety layer's interventions, so an overlap is
where a command change could have happened, not proof that one did; with no overlap the lander was
never airborne traffic for that take-off (parked beacons are not traffic, `SafetyLayer.filter`).

Since 07 D180 (B05 review F1) it also times every bridge spare's landing against the apron window its own route
reserved (`bridge_landings`): H5 for a bridge is disarm <= `land_hold_s` - 2 s from its scheduled descent start.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from uavsim_bag_check import AIRBORNE_M, find_bag, read_poses  # noqa: E402

from cdawn.config import LiveParams, load_manifest_file, load_params, load_scenario  # noqa: E402

LOOKBACK_S = 120.0    # analysis window: take-offs armed up to this long before a landing's descent start are ignored
WINDOW_MARGIN_S = 2.0  # H5 (07 D129, D180): the disarm comes this long before the end of the reserved apron window


def bridge_landings(ev: list[dict], land_hold_of=None, margin_s: float = WINDOW_MARGIN_S) -> list[dict]:
    """07 D180 (B05 review F1): every bridge spare's landing against the apron window its own route reserved.

    The route is the last `bridge_recalled` before the landing (07 D175: `t_desc`, `t_land`), else the
    `bridge_ordered` route, whose event logs `t_land` and the cruise layer `z` but not `t_desc`: there
    `t_desc = t_land - land_hold_of(z)`, the hold `bridge.plan` reserves (the line's landing budget plus the
    extra height at the descent rate). The disarm is the drone's first `Disarming` status text after its
    `bridge_launch`. Pass: disarm - t_desc <= (t_land - t_desc) - margin_s. All times runner time."""
    orders = {}                                        # entry -> bridge_ordered (the GCS's), the latest one
    for e in ev:
        if e.get("ev") == "bridge_ordered":
            orders[e["entry"]] = e
    rows = []
    for e in ev:
        if e.get("ev") != "bridge_launch":
            continue
        n, entry, t_launch = e["drone"], e["entry"], e["t"]
        dis = next((x["t"] for x in ev if x.get("ev") == "statustext" and x.get("drone") == n and x["t"] > t_launch
                    and "Disarming" in x.get("text", "")), None)
        end = dis if dis is not None else math.inf
        rec = [x for x in ev if x.get("ev") == "bridge_recalled" and x.get("drone") == n and x.get("entry") == entry
               and t_launch <= x["t"] <= end]
        row = {"drone": n, "entry": entry, "launch_t": t_launch, "disarm_t": dis}
        if rec and rec[-1].get("dropped"):
            row.update({"source": "bridge_recalled", "dropped": True})
            rows.append(row)
            continue
        if rec:
            r = rec[-1]
            t_desc, t_land, src, spot = r["t_desc"], r["t_land"], "bridge_recalled", r.get("spot")
        else:
            o = orders.get(entry)
            if o is None or o.get("drone") != n:
                row.update({"source": None})
                rows.append(row)
                continue
            if land_hold_of is None:
                raise ValueError("an ordered bridge's descent start needs land_hold_of (the schedule's hold)")
            t_land, src, spot = o["t_land"], "bridge_ordered", None
            t_desc = t_land - land_hold_of(o["z"])
        hold = t_land - t_desc
        row.update({"source": src, "t_desc": round(t_desc, 2), "t_land": round(t_land, 2), "land_hold_s": round(hold, 2),
                    "spot": spot, "limit_s": round(hold - margin_s, 2)})
        if dis is not None:
            row.update({"descent_start_to_disarm_s": round(dis - t_desc, 2),
                        "disarm_before_window_end_s": round(t_land - dis, 2),
                        "over_window": dis - t_desc > hold - margin_s + 1e-9})
        rows.append(row)
    return rows


def interp(track, t):
    lo, hi = 0, len(track) - 1
    if t <= track[0][0]:
        return track[0][1]
    if t >= track[-1][0]:
        return track[-1][1]
    while hi - lo > 1:
        m = (lo + hi) // 2
        if track[m][0] <= t:
            lo = m
        else:
            hi = m
    (t0, a), (t1, b) = track[lo], track[hi]
    f = (t - t0) / (t1 - t0) if t1 > t0 else 0.0
    return tuple(a[i] + f * (b[i] - a[i]) for i in range(3))


def res_over(rows, tripwire_s):
    return [r for r in rows if r["descent_start_to_disarm_s"] > tripwire_s]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("archive", type=Path)
    ap.add_argument("events", type=Path)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--params", required=True)
    ap.add_argument("--conveyor-json", required=True, type=Path)
    ap.add_argument("--tripwire-s", type=float, default=34.5, help="07 D129")
    ap.add_argument("--scenario", default="uavsim_forest_1000")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()

    sc = load_scenario(a.scenario).with_overrides({"policy": {"mode": "conveyor"}})
    live = LiveParams.from_eval(load_params(a.params), sc.num("comms.r_comm_ceiling_m"))
    radius = live.r_safe_m + sc.num("policy.separation_buffer_m")
    search_agl = sc.num("policy.search_agl_m")
    man = load_manifest_file(a.manifest)
    pads = {v.name: tuple(v.spawn_enu[:3]) for v in man.vehicles}
    cj = json.loads(a.conveyor_json.read_text(encoding="utf-8"))
    off, t_start = cj["clock"]["pose_minus_runner_s"], cj["t_start"]
    raw = (gzip.decompress(a.events.read_bytes()).decode("utf-8") if a.events.suffix == ".gz"
           else a.events.read_text(encoding="utf-8"))
    ev = [json.loads(x) for x in raw.splitlines() if x.strip()]

    with tempfile.TemporaryDirectory() as tmp:
        samples = read_poses(find_bag(a.archive, Path(tmp)))
    names = sorted({n for _, p in samples for n in p if n in pads})
    tracks = {n: [(t, p[n]) for t, p in samples if n in p] for n in names}
    z_min = {n: min(x[2] for _, x in tracks[n]) for n in names}

    # take-offs, runner time
    pil = defaultdict(list)
    for e in ev:
        if e.get("ev") in ("pilot_arming", "pilot_takeoff", "pilot_air"):
            pil[e["drone"]].append(e)
    tos = []
    for n, es in pil.items():
        for i, e in enumerate(es):
            if e["ev"] != "pilot_arming":
                continue
            nxt = es[i + 1:]
            cmd = next((x["t"] for x in nxt if x["ev"] == "pilot_takeoff"), None)
            air = next((x["t"] for x in nxt if x["ev"] == "pilot_air"), None)
            lift = next((t - off for t, x in tracks.get(n, []) if t - off >= e["t"] and x[2] > z_min[n] + AIRBORNE_M),
                        None) if n in tracks else None
            tos.append({"drone": n, "arm": e["t"], "cmd": cmd, "air": air, "lift": lift})

    def mt(t):                                             # runner time -> mission time
        return None if t is None else round(t - t_start, 2)

    rows, overlaps = [], []
    for L in cj["landings"]:
        n = L["drone"]
        t_dis = L["disarm_mission_t"] + t_start                  # runner time
        t_ds = t_dis - L["descent_start_to_disarm_s"]
        near = [(math.dist(pads[n][:2], pads[o["drone"]][:2]), o) for o in tos
                if o["drone"] != n and math.dist(pads[n][:2], pads[o["drone"]][:2]) <= radius
                and o["arm"] >= t_ds - LOOKBACK_S]
        after = sorted((o["arm"], d, o) for d, o in near if o["arm"] >= t_ds)
        row = {"drone": n, "entry": L["entry"], "descent_start_to_disarm_s": L["descent_start_to_disarm_s"],
               "over_tripwire": L["descent_start_to_disarm_s"] > a.tripwire_s, "disarm_mission_t": L["disarm_mission_t"]}
        if after:
            _, d, o = after[0]
            row.update({"next_takeoff_drone": o["drone"], "pad_distance_m": round(d, 2),
                        "gap_arming_s": round(o["arm"] - t_dis, 2),
                        "gap_takeoff_cmd_s": round(o["cmd"] - t_dis, 2) if o["cmd"] is not None else None,
                        "gap_liftoff_s": round(o["lift"] - t_dis, 2) if o["lift"] is not None else None})
        rows.append(row)
        for d, o in near:                                        # every climb overlapping this descent
            end = o["air"] if o["air"] is not None else o["arm"] + 60.0
            lo, hi = max(o["arm"], t_ds), min(end, t_dis)
            if lo >= hi:
                continue
            ts = [lo + k * 0.1 for k in range(int((hi - lo) / 0.1) + 1)]
            dmin = min(math.dist(interp(tracks[n], t + off), interp(tracks[o["drone"]], t + off)) for t in ts)
            pb = pads[o["drone"]]
            dev = 0.0
            for t, x in tracks[o["drone"]]:
                if o["arm"] + off <= t <= end + off and x[2] < z_min[o["drone"]] + search_agl - 1.0:
                    dev = max(dev, math.dist(x[:2], pb[:2]))
            overlaps.append({"lander": n, "lander_entry": L["entry"], "takeoff_drone": o["drone"],
                             "pad_distance_m": round(d, 2), "overlap_mission_t": [mt(lo), mt(hi)],
                             "overlap_s": round(hi - lo, 2), "closest_m": round(dmin, 2),
                             "takeoff_max_horizontal_from_pad_m": round(dev, 2)})

    # 07 D180: bridge landings against their own reserved window (land_hold_s - 2 s), not the 45 m layer's 34.5 s
    hold_cache = {}

    def land_hold_of(z):
        if "s" not in hold_cache:
            from uavsim_conveyor_check import flown_schedule
            cs = next(e for e in ev if e.get("ev") == "conveyor_schedule")
            hold_cache["s"] = flown_schedule(sc, man, live, cs)[0]
        s = hold_cache["s"]
        return s.landing_budget + (z - s.zr) / max(s.descent, 1e-6)      # bridge.plan's land_hold_s

    bridges = bridge_landings(ev, land_hold_of)
    b_over = [b for b in bridges if b.get("over_window")]
    b_untimed = [b for b in bridges if "descent_start_to_disarm_s" not in b]

    gaps = [r["gap_arming_s"] for r in rows if "gap_arming_s" in r]
    res = {"radius_m": radius, "tripwire_s": a.tripwire_s, "landings": len(rows),
           "over_tripwire": [r for r in rows if r["over_tripwire"]],
           "descent_start_to_disarm_max_s": max((r["descent_start_to_disarm_s"] for r in rows), default=None),
           "with_next_takeoff_nearby": len(gaps),
           "gap_arming_s": {"min": min(gaps), "median": sorted(gaps)[len(gaps) // 2], "max": max(gaps)} if gaps else None,
           "negative_gaps": [r for r in rows if r.get("gap_arming_s", 0.0) < 0.0],
           "overlaps": overlaps, "rows": rows,
           "bridge_landings": bridges, "bridge_over_window": b_over, "bridge_untimed": b_untimed,
           "h5_pass": not res_over(rows, a.tripwire_s) and not b_over and not b_untimed}
    txt = [f"radius {radius:g} m (R_SAFE + buffer), tripwire {a.tripwire_s:g} s, {len(rows)} landings",
           f"descent start -> disarm max {res['descent_start_to_disarm_max_s']} s; over the tripwire: {len(res['over_tripwire'])}",
           f"landings followed by a take-off from a pad within {radius:g} m: {len(gaps)}; "
           f"gap disarm -> arming: {res['gap_arming_s']}",
           f"negative gaps: {len(res['negative_gaps'])}; climbs overlapping a descent: {len(overlaps)}", ""]
    txt.append("drone entry ds->disarm  next  pad_m  gap_arm  gap_cmd  gap_lift")
    for r in rows:
        txt.append(f"{r['drone'].rsplit('_', 1)[-1]:>5} {r['entry']:>5} {r['descent_start_to_disarm_s']:>11} "
                   f"{r.get('next_takeoff_drone', '-').rsplit('_', 1)[-1]:>5} {r.get('pad_distance_m', '-'):>6} "
                   f"{r.get('gap_arming_s', '-'):>8} {r.get('gap_takeoff_cmd_s', '-'):>8} {r.get('gap_liftoff_s', '-'):>8}")
    for o in overlaps:
        txt.append(f"OVERLAP {o}")
    txt += ["", f"bridge landings (07 D180: disarm at least {WINDOW_MARGIN_S:g} s before the end of the window the "
                f"route reserved, from its scheduled descent start): {len(bridges)}, over their window: {len(b_over)}, "
                f"not timed: {len(b_untimed)}",
            "drone entry source           t_desc   t_land  hold   disarm  ds->disarm  limit  before_end  spot"]
    for b in bridges:
        txt.append(f"{b['drone'].rsplit('_', 1)[-1]:>5} {b['entry']:>5} {str(b.get('source')):<16} "
                   f"{b.get('t_desc', '-'):>8} {b.get('t_land', '-'):>8} {b.get('land_hold_s', '-'):>5} "
                   f"{b.get('disarm_t', '-')!s:>8} {b.get('descent_start_to_disarm_s', '-')!s:>11} "
                   f"{b.get('limit_s', '-')!s:>6} {b.get('disarm_before_window_end_s', '-')!s:>11}  {b.get('spot')}"
                   + ("  DROPPED" if b.get("dropped") else ""))
    txt.append(f"H5 (conveyor landings <= {a.tripwire_s:g} s, bridge landings <= their hold - {WINDOW_MARGIN_S:g} s): "
               f"{'PASS' if res['h5_pass'] else 'FAIL'}")
    print("\n".join(txt))
    if a.json:
        a.json.write_text(json.dumps(res, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
