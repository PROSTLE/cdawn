"""Review of brief B02's fourth session: the flown runs recomputed from the raw logs, without
cdawn.eval.metrics. From the 1 s state log and the judge log of each run folder given:

- closest pair of airborne drones (3D, 1 s samples: coarser than the simulator's own every-tick figure);
- connectivity (airborne drone-seconds with a route to the GCS / airborne drone-seconds, topology rows);
- appearance -> first detection per marker, and the mean;
- longest sortie (judge log);
- how far each drone was from the point the clock schedule gives for it (the schedule rebuilt from the
  scenario; entry steps from the `conveyor_entry` events), per schedule phase;
- slots held over time: when the chain was first whole, and every later interval with a hole.

    python eval_results/b02_review4_20261117/recompute.py --rcomm 100 <run folder> [...]
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from cdawn.autonomy import conveyor as cv  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402


def rows(d: Path, name: str):
    f = d / name
    op = gzip.open(str(f) + ".gz", "rt", encoding="utf-8") if not f.exists() else open(f, encoding="utf-8")
    with op as fh:
        return [json.loads(line) for line in fh]


def schedule(r_comm: float, fleet: int, t_max_s: float | None = None):
    """The schedule the run flew: built from a manifest of `fleet` vehicles, as the simulator does (the
    period and the fill period depend on which pads are in the manifest)."""
    sc = load_scenario("uavsim_forest_500")
    ep = load_params()
    w = build_world(sc, 1)
    man = parse_manifest(make_manifest(sc, w, fleet), "<review>")
    s = cv.schedule_from_scenario(sc, man, r_comm, ep.r_safe_m, t_max_s or ep.t_max_battery_s)
    pads = {f"uav_{i}": (v.spawn_enu[0], v.spawn_enu[1]) for i, v in enumerate(sorted(man.vehicles, key=lambda v: v.sysid))}
    return s, pads, ep


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rcomm", type=float, required=True)
    ap.add_argument("dirs", nargs="+")
    a = ap.parse_args()
    for d in map(Path, a.dirs):
        fleet = int(re.search(r"_n(\d+)_", d.name).group(1))
        s, pads, ep = schedule(a.rcomm, fleet)
        n = s.ch.n_slots
        print(f"\nschedule: fleet {fleet}, {n} slots, period {s.ch.period_s:.2f} s, fill period {s.tm.fill_period_s:.2f} s, "
              f"step = climb {s.tm.climb_s:.1f} + slide {s.tm.slide_s:.1f} + enter {s.tm.enter_s:.1f} s, "
              f"R_SAFE {ep.r_safe_m:g} m, minimum planned separation {s.inp.min_sep_m:g} m")
        ev, jd = rows(d, "events.jsonl"), rows(d, "judge.jsonl")
        st = [e for e in ev if e.get("ev") == "state" and "drones" in e]
        tp = [e for e in ev if e.get("ev") == "topology"]
        print(f"== {d.name}")
        # closest airborne pair, 1 s samples
        best = (math.inf, None)
        below = 0
        for e in st:
            fl = [(k, v["pos"]) for k, v in e["drones"].items() if v["status"] == "ok" and v["pos"][2] > 0.3]
            for i in range(len(fl)):
                for j in range(i + 1, len(fl)):
                    dd = math.dist(fl[i][1], fl[j][1])
                    if dd < best[0]:
                        best = (dd, (e["t"], fl[i][0], fl[j][0], fl[i][1], fl[j][1]))
                    if dd < ep.r_safe_m:
                        below += 1
        print(f"closest airborne pair (1 s samples): {best[0]:.2f} m at {best[1]}; pair-seconds below R_SAFE: {below}")
        air = sum(len(e["airborne"]) for e in tp)
        con = sum(len(set(e["connected"]) & set(e["airborne"])) for e in tp)
        print(f"connectivity: {con} / {air} airborne drone-seconds = {100.0 * con / max(air, 1):.1f} %")
        # the same, split at the time the chain was first whole
        occ = [(e["t"], sum(1 for v in e["drones"].values() if v["state"] == "WORKING" and v["status"] == "ok")) for e in st]
        full = next((t for t, k in occ if k >= n), None)
        if full is not None:
            for lab, lo, hi in (("fill", 0.0, full), ("after", full, 1e9)):
                aa = sum(len(e["airborne"]) for e in tp if lo <= e["t"] < hi)
                cc = sum(len(set(e["connected"]) & set(e["airborne"])) for e in tp if lo <= e["t"] < hi)
                print(f"   {lab:5s}: {100.0 * cc / max(aa, 1):.1f} % of {aa} drone-seconds")
        # appearance -> detection
        spawn = {j["marker_id"]: j["t"] for j in jd if j["ev"] == "site_spawned"}
        first = {}
        for e in ev:
            if e.get("ev") == "detection" and e.get("marker_id") in spawn:
                first.setdefault(e["marker_id"], e["t"])
        lat = {m: round(first[m] - spawn[m], 1) for m in sorted(first)}
        rep = {}
        for e in ev:
            if e.get("ev") == "gcs_image_complete":
                rep.setdefault(e["key"], e)
        print(f"markers spawned {len(spawn)}, detected {len(first)}; appearance -> detection per marker "
              f"(appear s: wait s): { {round(spawn[m]): lat[m] for m in lat} }")
        if lat:
            print(f"   mean {sum(lat.values()) / len(lat):.1f} s; appearing after the chain was whole ({full}): "
                  f"{[lat[m] for m in lat if full is not None and spawn[m] >= full]}")
        so = [j for j in jd if j["ev"] == "sortie"]
        print(f"sorties {len(so)}, longest {max(j['duration_s'] for j in so):.1f} s, "
              f"over T_MAX: {sum(1 for j in so if j['duration_s'] > j['t_max_s'] and not j.get('tolerated'))}, "
              f"airborne at the end: {sum(1 for j in so if j['end'] != 'landed')}")
        print(f"chain first whole at {full} s; intervals with a hole after that: {_holes(occ, full, n)}")
        # tracking error against the clock schedule
        entries = defaultdict(list)
        for e in ev:
            if e.get("ev") == "conveyor_entry":
                entries[e["drone"]].append((e["t"], e["entry"]))
        err = defaultdict(list)
        worst = (0.0, None)
        for e in st:
            for k, v in e["drones"].items():
                if v["status"] != "ok" or v["pos"][2] <= 0.3:
                    continue
                en = [x for x in entries.get(k, []) if x[0] <= e["t"]]
                if not en:
                    continue
                sp = s.where(e["t"], en[-1][1], pads[k])
                dd = math.dist(sp.pos, v["pos"])
                err[cv.PHASE_NAME[sp.phase]].append(dd)
                if dd > worst[0]:
                    worst = (dd, (e["t"], k, cv.PHASE_NAME[sp.phase], v["state"], [round(x, 1) for x in sp.pos], v["pos"]))
        print("distance from the scheduled point, by schedule phase (median / 95 % / max m, samples):")
        for ph, xs in sorted(err.items()):
            xs.sort()
            print(f"   {ph:8s} {xs[len(xs) // 2]:6.2f} {xs[int(0.95 * (len(xs) - 1))]:6.2f} {xs[-1]:6.2f}  {len(xs)}")
        print(f"   worst: {worst[0]:.2f} m at {worst[1]}")
        extra = {k: sum(1 for e in ev if e.get("ev") == k) for k in
                 ("conveyor_turn_missed", "conveyor_early_exit", "drone_lost_detected", "out_of_contact")}
        me = next(e for e in ev if e["ev"] == "mission_end")
        print(f"events: {extra}; simulator's every-tick closest pair {me.get('min_sep_m')} m {me.get('min_sep_pair')}; "
              f"safety layer {me.get('safety_interventions')} flagged / {me.get('safety_interventions_acting')} acting; "
              f"home {sum(me['home'].values())} of {len(me['home'])}")
    return 0


def _holes(occ, full, n):
    if full is None:
        return None
    out, start = [], None
    for t, k in occ:
        if t < full:
            continue
        if k < n and start is None:
            start = t
        elif k >= n and start is not None:
            out.append((start, t))
            start = None
    if start is not None:
        out.append((start, "end"))
    # a step empties the last slot for a few seconds every period: keep only holes longer than 30 s
    return [(a, b) for a, b in out if b == "end" or b - a > 30.0]


if __name__ == "__main__":
    raise SystemExit(main())
