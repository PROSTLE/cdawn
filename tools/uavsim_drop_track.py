#!/usr/bin/env python3
"""B05 review F2 (07 D181): a `uavsim` flight with a live T_MAX_BATTERY drop, judged against the schedule the drones
held after it.

    python tools/uavsim_drop_track.py <archive.tar.gz> <events.jsonl[.gz]> --manifest <manifest.json>
           --params <params.yaml> --conveyor-json <conveyor_check.json> [--json out]

After the run (S17), from the judges' pose log and our runner's event log. `tools/uavsim_conveyor_check.py` rebuilds
the schedule the line started with, so after a drop it compares every drone with a plan nobody flew any more. Here
that schedule is replayed as the drones changed it: every sweep turn the GCS logged (`sweep_turn` with `turn` true,
`Schedule.with_turn`), then the drop (`conveyor_tmax_gcs` at its runner time, `Schedule.with_tmax` with the limit the
drones logged). The replay is checked against what the drones logged (`conveyor_tmax`: effect step, kind, line,
pauses, successor start) and refused if it differs.

Then, from the drop on, for every drone on the replayed schedule (a drone given a land-out route, 07 D142, or a bridge,
07 D144, flies its own route and is left out here; `uavsim_apron_gap.py` times the bridge):
- its distance from its scheduled point (`Schedule.where`, 3-D, pose log at 2 Hz while airborne), by schedule phase,
  and the worst sample of each phase (F2's gate: no drone flying home more than 10 m off its schedule);
- each landing: scheduled descent start (`Schedule.descent_start` of the replayed schedule) -> disarm (`Disarming`
  status text), against 07 D129's tripwire (H5, 34.5 s).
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
from uavsim_conveyor_check import flown_schedule, interp  # noqa: E402

from cdawn.autonomy import conveyor as cv  # noqa: E402
from cdawn.config import LiveParams, load_manifest_file, load_params, load_scenario  # noqa: E402


def replay(s0: "cv.Schedule", ev: list[dict]) -> tuple["cv.Schedule", float, dict]:
    """The schedule after the drop, from the one the line started with and the logged turns and drop; the drop's
    runner time; and what the drones logged at the drop (the first `conveyor_tmax`)."""
    s = s0
    for e in ev:
        if e.get("ev") == "sweep_turn" and e.get("turn") and e.get("t_c") is not None:
            s = s.with_turn(float(e["t_c"]))
    g = next(e for e in ev if e.get("ev") == "conveyor_tmax_gcs")
    a = next(e for e in ev if e.get("ev") == "conveyor_tmax")
    new = s.with_tmax(g["t"], a["t_max_s"])
    J = new.changes[-1][3]
    got = {"effect_step": J, "kind": new.changes[-1][0], "n_line": new.changes[-1][4], "pauses": new.changes[-1][5],
           "successor_t0": None if new.successor is None else round(new.successor.clock.t0, 1)}
    want = {k: a.get(k) for k in got}
    if got != want:
        raise AssertionError(f"the replayed drop differs from the drones' log: {got} against {want}")
    return new, g["t"], a


def track(new, t_drop, ev, tracks, pads, off, z_min, skip):
    """Distance from the replayed schedule after the drop, by phase (2 Hz while airborne), worst sample per phase."""
    entries = defaultdict(list)
    for e in ev:
        if e.get("ev") == "conveyor_entry":
            entries[e["drone"]].append((e["t"], e["entry"]))

    def entry_at(n, tr):
        en = [x for x in entries.get(n, []) if x[0] <= tr + 1e-6]
        return en[-1][1] if en else None

    err, worst = defaultdict(list), {}
    for n, tr_ in tracks.items():
        if n in skip:
            continue
        for tp, x in tr_[::5]:
            tr = tp - off
            if tr < t_drop or x[2] <= z_min[n] + AIRBORNE_M:
                continue
            e = entry_at(n, tr)
            if e is None:
                continue
            sp = new.where(tr, e, pads[n][:2])
            p = (sp.pos[0], sp.pos[1], pads[n][2] + sp.pos[2])
            d = math.dist(p, x)
            ph = cv.PHASE_NAME[sp.phase]
            err[ph].append(d)
            if d > worst.get(ph, (0.0,))[0]:
                worst[ph] = (round(d, 2), {"drone": n, "entry": e, "runner_t": round(tr, 1), "sched": [round(c, 1) for c in p],
                                           "pose": [round(c, 1) for c in x]})
    return ({ph: {"n": len(v), "median": round(sorted(v)[len(v) // 2], 2), "max": round(max(v), 2)}
             for ph, v in sorted(err.items())}, {ph: w[1] | {"m": w[0]} for ph, w in sorted(worst.items())})


def landings(new, t_drop, ev, skip):
    """Every disarm after the drop of a drone on the replayed schedule: scheduled descent start -> disarm."""
    entries = defaultdict(list)
    for e in ev:
        if e.get("ev") == "conveyor_entry":
            entries[e["drone"]].append((e["t"], e["entry"]))
    out = []
    for e in ev:
        if (e.get("ev") != "statustext" or "Disarming" not in e.get("text", "") or e["t"] < t_drop
                or e.get("drone") in skip):
            continue
        n = e["drone"]
        en = [x for x in entries.get(n, []) if x[0] <= e["t"]]
        if not en:
            continue
        k = en[-1][1]
        ds = new.descent_start(k)
        out.append({"drone": n, "entry": k, "descent_start_t": round(ds, 2), "disarm_t": e["t"],
                    "descent_start_to_disarm_s": round(e["t"] - ds, 2)})
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("archive", type=Path)
    ap.add_argument("events", type=Path)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--params", required=True)
    ap.add_argument("--conveyor-json", required=True, type=Path)
    ap.add_argument("--home-limit-m", type=float, default=10.0, help="B05 review F2's gate")
    ap.add_argument("--tripwire-s", type=float, default=34.5, help="07 D129")
    ap.add_argument("--scenario", default="uavsim_forest_1000")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()

    sc = load_scenario(a.scenario).with_overrides({"policy": {"mode": "conveyor"}})
    live = LiveParams.from_eval(load_params(a.params), sc.num("comms.r_comm_ceiling_m"))
    man = load_manifest_file(a.manifest)
    pads = {v.name: tuple(v.spawn_enu[:3]) for v in man.vehicles}
    raw = (gzip.decompress(a.events.read_bytes()).decode("utf-8") if a.events.suffix == ".gz"
           else a.events.read_text(encoding="utf-8"))
    ev = [json.loads(x) for x in raw.splitlines() if x.strip()]
    cs = next(e for e in ev if e.get("ev") == "conveyor_schedule")
    s0, how = flown_schedule(sc, man, live, cs)
    new, t_drop, logged = replay(s0, ev)
    off = json.loads(a.conveyor_json.read_text(encoding="utf-8"))["clock"]["pose_minus_runner_s"]
    with tempfile.TemporaryDirectory() as tmp:
        samples = read_poses(find_bag(a.archive, Path(tmp)))
    names = sorted({n for _, p in samples for n in p if n in pads})
    tracks = {n: [(t, p[n]) for t, p in samples if n in p] for n in names}
    z_min = {n: min(x[2] for _, x in tracks[n]) for n in names}
    skip = {e["drone"] for e in ev if e.get("ev") == "conveyor_land_out_planned" and e.get("route")}
    skip |= {e["drone"] for e in ev if e.get("ev") in ("bridge_launch", "switch_route_handed")}
    by_phase, worst = track(new, t_drop, ev, tracks, pads, off, z_min, skip)
    lands = landings(new, t_drop, ev, skip)
    home = [ph for ph in by_phase if ph not in ("STATION", "PAD")]
    home_max = max((by_phase[ph]["max"] for ph in home), default=0.0)
    res = {"schedule_rebuilt_with": how, "drop_runner_t": t_drop, "logged_at_drop": logged,
           "left_out": sorted(skip), "tracking_after_drop_m": by_phase, "worst": worst,
           "off_schedule_flying_home_max_m": home_max, "home_limit_m": a.home_limit_m,
           "home_pass": home_max <= a.home_limit_m,
           "landings_after_drop": lands, "tripwire_s": a.tripwire_s,
           "landings_over_tripwire": [x for x in lands if x["descent_start_to_disarm_s"] > a.tripwire_s]}
    txt = [f"schedule rebuilt with formation.{how}; drop at runner {t_drop}: replay agrees with the drones' log "
           f"(effect step {logged['effect_step']}, {logged['kind']}, successor {logged['successor_t0']})",
           f"left out (own routes): {[n.rsplit('_', 1)[-1] for n in sorted(skip)]}",
           "distance from the replayed schedule after the drop, by phase (m):"]
    for ph, st in by_phase.items():
        txt.append(f"  {ph:<10} n {st['n']:>5}  median {st['median']:>6}  max {st['max']:>6}   worst {worst[ph]}")
    txt.append(f"flying home (every phase but STATION): max {home_max} m against {a.home_limit_m:g} m: "
               f"{'PASS' if res['home_pass'] else 'FAIL'}")
    txt.append(f"landings after the drop: {len(lands)}; scheduled descent start -> disarm max "
               f"{max((x['descent_start_to_disarm_s'] for x in lands), default=None)} s; over {a.tripwire_s:g} s: "
               f"{len(res['landings_over_tripwire'])}")
    for x in lands:
        txt.append(f"  {x['drone'].rsplit('_', 1)[-1]:>3} entry {x['entry']:>3}  descent {x['descent_start_t']:>8}  "
                   f"disarm {x['disarm_t']:>9}  {x['descent_start_to_disarm_s']:>6} s")
    print("\n".join(txt))
    if a.json:
        a.json.write_text(json.dumps(res, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
