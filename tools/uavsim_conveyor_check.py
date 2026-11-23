#!/usr/bin/env python3
"""Brief B08: a conveyor flight in the organisers' simulator against its own clock schedule.

    python tools/uavsim_conveyor_check.py <archive.tar.gz> <events.jsonl[.gz]> --manifest <manifest.json>
           --params <params.yaml> [--scenario uavsim_forest_1000] [--json out.json]

Reads the judges' pose log (the archive, `tools/uavsim_bag_check.py`'s reader) and our runner's event
log, after the run (S17). Rebuilds the schedule the runner flew (`schedule_from_scenario` with the
run's manifest and parameters, clock origin `t_start` from the `conveyor_schedule` event; checked
against the turns that event lists) and reports:

- the offset between the pose log's clock and the runner's (fitted on the runner's 1 s telemetry);
- per drone and sortie (judges' airborne definition): take-off, landing, duration, sorties over
  `T_MAX_BATTERY`;
- distance of each airborne drone from `Schedule.where` for its entry step, by schedule phase
  (median, 95 %, max), and the worst at a turn of the sweep (scheduled heading changes by more than
  TURN_DEG within TURN_WINDOW_S);
- lag behind the schedule on station and on a slide: the along-track error ÷ scheduled speed, where
  the scheduled speed exceeds MOVING_MPS (positive = behind);
- take-off: `pilot_arming` against `takeoff_at`, `pilot_takeoff` → within AT_POINT_M of the waiting
  point; landing: arrival over the pad (within OVER_PAD_M, on the return layer, where the schedule
  holds a drone until its descent start) → disarm (`sortie_end`) and → on the ground in the pose log;
  the scheduled descent start → on the ground and → disarm, against the planned touchdown;
- the schedule phase of both drones at each of the closest encounters (where on the line it was);
- the runner's clock spread between drones (`clock_spread_s` in its state events).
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

from uavsim_bag_check import AIRBORNE_M, _encounters, find_bag, read_poses  # noqa: E402

from cdawn.autonomy import conveyor as cv  # noqa: E402
from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import LiveParams, load_manifest_file, load_params, load_scenario  # noqa: E402

# analysis thresholds (not world values)
TURN_DEG, TURN_WINDOW_S = 60.0, 6.0
MOVING_MPS = 1.0
AT_POINT_M = 2.0
OVER_PAD_M = 1.0


def q(xs, f):
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(f * (len(xs) - 1)))], 2) if xs else None


def stats(xs):
    return {"n": len(xs), "median": q(xs, 0.5), "p95": q(xs, 0.95), "max": q(xs, 1.0)} if xs else {"n": 0}


def interp(track, t):
    """Linear interpolation of a [(t, xyz)] track (sorted)."""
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


def _rebuild(sc, man, live, t_start):
    base = cv.schedule_from_scenario(sc, man, live.r_comm_m, live.r_safe_m, live.t_max_battery_s)
    if hasattr(base, "shifted"):                 # keeps the end rule's line end (B09 flight 2)
        return base.shifted(t_start)
    return cv.Schedule(base.ch, base.inp, base.tm, base.clock.t0 + t_start, base.roster, base.descent,  # before the
                       base.landing_budget, base.swap)                                                  # end rule (B08)


def _matches(s, cs) -> bool:
    if "split" in cs and bool(getattr(s.ch, "split", False)) != bool(cs["split"]):
        return False
    return all(abs(s.takeoff_at(tr["step"]) - cs["t_start"] - tr["takeoff"]) < 0.02 for tr in cs["turns"])


def flown_schedule(sc, man, live, cs):
    """The schedule the runner flew, rebuilt after the run from its manifest and parameters with the clock origin of
    its `conveyor_schedule` event `cs`, and checked against the turns (and, since brief B10, the `split` flag) that
    event lists. The code checking may plan differently from the code that flew: since the split chain (07 D135,
    `7110f51`) `formation.design` plans a split chain where flights up to B09's flight 3 flew today's line. If the
    analyser's own choice does not match, the line before the split chain (`formation._design_classic`) is tried.
    Returns (schedule, which design rebuilt it); raises if neither matches."""
    s = _rebuild(sc, man, live, cs["t_start"])
    if _matches(s, cs):
        return s, "design"
    if hasattr(fm, "_design_classic") and hasattr(fm, "_design"):
        keep = fm._design
        fm._design = fm._design_classic
        try:
            s = _rebuild(sc, man, live, cs["t_start"])
        finally:
            fm._design = keep
        if _matches(s, cs):
            return s, "_design_classic"
    raise AssertionError("no design rebuilds the schedule this run flew (conveyor_schedule turns)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("archive", type=Path)
    ap.add_argument("events", type=Path)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--params", required=True)
    ap.add_argument("--scenario", default="uavsim_forest_1000")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()

    sc = load_scenario(a.scenario).with_overrides({"policy": {"mode": "conveyor"}})
    man = load_manifest_file(a.manifest)
    ep = load_params(a.params)
    live = LiveParams.from_eval(ep, sc.num("comms.r_comm_ceiling_m"))
    raw = (gzip.decompress(a.events.read_bytes()).decode("utf-8") if a.events.suffix == ".gz"
           else a.events.read_text(encoding="utf-8"))
    ev = [json.loads(x) for x in raw.splitlines() if x.strip()]
    cs = next(e for e in ev if e.get("ev") == "conveyor_schedule")
    t_start = cs["t_start"]
    s, how = flown_schedule(sc, man, live, cs)              # the schedule the runner flew, checked on its turns
    print(f"schedule rebuilt with formation.{how}", file=sys.stderr)
    pads = {v.name: tuple(v.spawn_enu[:3]) for v in man.vehicles}
    res: dict = {"t_start": t_start, "schedule": {k: cs[k] for k in ("n_slots", "n_link", "period_s", "fill_period_s",
                                                                    "takeoff_s", "landing_budget_s", "swap_s")}}

    with tempfile.TemporaryDirectory() as tmp:
        samples = read_poses(find_bag(a.archive, Path(tmp)))
    names = sorted({n for _, p in samples for n in p if n in pads})
    tracks = {n: [(t, p[n]) for t, p in samples if n in p] for n in names}
    z_min = {n: min(x[2] for _, x in tracks[n]) for n in names}

    # clock offset: pose time = runner time + off, fitted on airborne telemetry
    st = [e for e in ev if e.get("ev") == "state" and "drones" in e]
    pts = [(e["t"], n, tuple(d["pos"])) for e in st for n, d in e["drones"].items()
           if n in tracks and d.get("pos") and d.get("phase") in ("AIR",)]
    pts = pts[:: max(1, len(pts) // 3000)]

    def cost(off):
        ds = sorted(math.dist(interp(tracks[n], t + off), p) for t, n, p in pts)
        return ds[len(ds) // 2] if ds else math.inf
    best = min((cost(o / 10.0), o / 10.0) for o in range(-100, 101))
    fine = min((cost(best[1] + o / 100.0), best[1] + o / 100.0) for o in range(-10, 11))
    off = fine[1]
    res["clock"] = {"pose_minus_runner_s": round(off, 2), "median_fit_m": round(fine[0], 3),
                    "runner_clock_spread_s": stats([e["clock_spread_s"] for e in st if e.get("clock_spread_s") is not None])}

    # entries and pilot events, on pose time
    entries = defaultdict(list)
    for e in ev:
        if e.get("ev") == "conveyor_entry":
            entries[e["drone"]].append((e["t"] + off, e["entry"]))
    pil = defaultdict(list)
    for e in ev:
        if e.get("ev") in ("pilot_arming", "pilot_takeoff", "pilot_air", "pilot_centre", "pilot_land", "sortie_end",
                           "conveyor_turn_withheld", "conveyor_turn_missed", "conveyor_early_exit"):
            pil[e["drone"]].append({**e, "tp": e["t"] + off})

    def entry_at(n, tp):
        en = [x for x in entries.get(n, []) if x[0] <= tp + 1e-6]
        return en[-1][1] if en else None

    def sched(n, tp, e):                                    # scheduled point in world ENU at pose time tp
        sp = s.where(tp - off, e, pads[n][:2])
        return sp, (sp.pos[0], sp.pos[1], pads[n][2] + sp.pos[2])

    # sorties (judges' airborne definition)
    sorties = []
    for n in names:
        up, t_up = False, None
        for t, x in tracks[n]:
            air = x[2] > z_min[n] + AIRBORNE_M
            if air and not up:
                t_up = t
            if up and not air:
                sorties.append({"drone": n, "up": round(t_up, 2), "down": round(t, 2), "s": round(t - t_up, 2),
                                "entry": entry_at(n, t_up + 1.0)})
            up = air
        if up:
            sorties.append({"drone": n, "up": round(t_up, 2), "down": None, "s": round(tracks[n][-1][0] - t_up, 2),
                            "entry": entry_at(n, t_up + 1.0), "airborne_at_end": True})
    tmax = live.t_max_battery_s
    res["sorties"] = {"count": len(sorties), "longest_s": max((x["s"] for x in sorties), default=None),
                      "over_t_max": [x for x in sorties if x["s"] > tmax], "t_max_s": tmax, "list": sorties}

    # distance from the schedule, by phase; lag; turns
    err = defaultdict(list)
    lag = defaultdict(list)
    worst = defaultdict(lambda: (0.0, None))
    turn_err = []
    for n in names:
        for t, x in tracks[n][::5]:                         # 2 Hz
            if x[2] <= z_min[n] + AIRBORNE_M:
                continue
            e = entry_at(n, t)
            if e is None:
                continue
            sp, p = sched(n, t, e)
            ph = cv.PHASE_NAME[sp.phase]
            d = math.dist(p, x)
            err[ph].append(d)
            if d > worst[ph][0]:
                worst[ph] = (round(d, 2), {"t_pose": round(t, 1), "mission_t": round(t - off - t_start, 1), "drone": n,
                                            "entry": e, "sched": [round(c, 1) for c in p], "pose": [round(c, 1) for c in x]})
            _, pa = sched(n, t - 0.5, e)
            _, pb = sched(n, t + 0.5, e)
            v = [pb[i] - pa[i] for i in range(3)]
            sv = math.hypot(v[0], v[1])
            if sp.phase == cv.STATION:
                slide = abs(sp.q - round(sp.q)) > 1e-3
                kind = "slide" if slide else "station"
                if sv > MOVING_MPS:
                    along = ((p[0] - x[0]) * v[0] + (p[1] - x[1]) * v[1]) / sv
                    lag[kind].append(along / sv)
                _, p1 = sched(n, t - TURN_WINDOW_S / 2, e)
                _, p2 = sched(n, t - TURN_WINDOW_S / 2 + 0.5, e)
                _, p3 = sched(n, t + TURN_WINDOW_S / 2 - 0.5, e)
                _, p4 = sched(n, t + TURN_WINDOW_S / 2, e)
                h1 = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
                h2 = math.atan2(p4[1] - p3[1], p4[0] - p3[0])
                dh = abs((h2 - h1 + math.pi) % (2 * math.pi) - math.pi)
                if (math.hypot(p2[0] - p1[0], p2[1] - p1[1]) > 0.2 and math.hypot(p4[0] - p3[0], p4[1] - p3[1]) > 0.2
                        and math.degrees(dh) > TURN_DEG):
                    turn_err.append((d, {"drone": n, "mission_t": round(t - off - t_start, 1), "entry": e}))
    res["tracking_m"] = {ph: stats(xs) for ph, xs in sorted(err.items())}
    res["tracking_worst"] = {ph: w for ph, w in worst.items()}
    res["turns"] = {"samples": len(turn_err), **stats([d for d, _ in turn_err]),
                    "worst": max(turn_err, key=lambda z: z[0])[1] if turn_err else None}
    res["lag_s"] = {k: {**stats(v), "mean": round(sum(v) / len(v), 2) if v else None} for k, v in lag.items()}

    # take-offs and landings, per sortie
    tos, lands = [], []
    for n in names:
        for e in pil[n]:
            if e["ev"] == "pilot_arming":
                ent = entry_at(n, e["tp"] + 0.5)
                to = next((x for x in pil[n] if x["ev"] == "pilot_takeoff" and x["tp"] >= e["tp"]), None)
                rec = {"drone": n, "entry": ent, "arming_late_s": round(e["t"] - s.takeoff_at(ent), 2) if ent else None}
                if to and ent:
                    rec["arm_to_takeoff_cmd_s"] = round(to["tp"] - e["tp"], 2)
                    wx, wy = s.tm.entry_xy
                    wp = (wx, wy, pads[n][2] + s.zs)
                    at = next((t for t, x in tracks[n] if t >= to["tp"] and math.dist(x, wp) <= AT_POINT_M), None)
                    rec["takeoff_cmd_to_waiting_point_s"] = round(at - to["tp"], 2) if at else None
                    rec["waiting_point_vs_step_time_s"] = round(at - off - s.clock.step_time(ent), 2) if at else None
                tos.append(rec)
            if e["ev"] == "sortie_end":
                ent = entry_at(n, e["tp"] - 1.0)
                if ent is None:
                    continue
                t_ds = s.descent_start(ent) + off
                arr = next((t for t, x in tracks[n] if t >= t_ds - 120 and t <= e["tp"]
                            and math.dist(x[:2], pads[n][:2]) <= OVER_PAD_M and x[2] > z_min[n] + 10.0), None)
                ground = next((t for t, x in tracks[n] if arr and t >= arr and x[2] <= z_min[n] + AIRBORNE_M), None)
                t_down = s.descent_start(ent) + fm.leg_time(s.zr, s.descent, s.inp.a_max_mps2) + off
                lands.append({"drone": n, "entry": ent, "how": e.get("how"), "pad_err_m": e.get("pad_err_m"),
                              "arrival_vs_descent_start_s": round(arr - t_ds, 2) if arr else None,
                              "arrival_to_disarm_s": round(e["tp"] - arr, 2) if arr else None,
                              "arrival_to_ground_s": round(ground - arr, 2) if (arr and ground) else None,
                              "descent_start_to_ground_s": round(ground - t_ds, 2) if ground else None,
                              "descent_start_to_disarm_s": round(e["tp"] - t_ds, 2),
                              "ground_vs_planned_touchdown_s": round(ground - t_down, 2) if ground else None,
                              "disarm_mission_t": round(e["t"] - t_start, 1)})
    res["takeoffs"] = tos
    res["landings"] = lands
    res["landing_arrival_to_disarm_s"] = stats([x["arrival_to_disarm_s"] for x in lands if x["arrival_to_disarm_s"]])
    res["landing_descent_start_to_disarm_s"] = stats([x["descent_start_to_disarm_s"] for x in lands])
    res["landing_descent_start_to_ground_s"] = stats([x["descent_start_to_ground_s"] for x in lands
                                                      if x["descent_start_to_ground_s"] is not None])

    # encounters with schedule phases
    encs = _encounters(samples, z_min, live.r_safe_m + 15.0, 8)
    for c in encs:
        for k in ("a", "b"):
            n = c[k]
            e = entry_at(n, c["t_s"])
            c[k + "_phase"] = cv.PHASE_NAME[sched(n, c["t_s"], e)[0].phase] if e is not None else None
            c[k + "_entry"] = e
        c["mission_t"] = round(c["t_s"] - off - t_start, 1)
    res["encounters"] = encs
    res["events"] = {k: sum(1 for e in ev if e.get("ev") == k) for k in
                     ("conveyor_entry", "conveyor_turn_missed", "conveyor_early_exit", "conveyor_turn_withheld",
                      "drone_lost_detected", "runner_error")}
    end = next((e for e in ev if e.get("ev") == "mission_end"), None)
    res["mission_end"] = {k: end.get(k) for k in ("t", "why", "phases")} if end else None

    print(json.dumps({k: v for k, v in res.items() if k not in ("takeoffs", "landings")}, indent=1, default=str)[:20000])
    print("takeoffs:")
    for x in tos:
        print("  ", json.dumps(x))
    print("landings:")
    for x in lands:
        print("  ", json.dumps(x))
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
