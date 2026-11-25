"""A B14 `uavsim` flight's layout replayed in the twin (pattern of `../b05_airbridge_20261122/fly_layout_flight1.py`):
fleet 24, the flight's R_COMM, R_SAFE 20, T_MAX_BATTERY 20 min, conveyor (the console's start), undisturbed, with the
flight's own pads and GCS (checked against the twin's `uavsim_forest_1000`) and its ten markers at their positions and
appearance times from its `ground_truth.json`, read after the run (S17). `uavsim` times a site's appearance in sim
seconds from the simulator's start; our mission clock starts at the runner's `t_start`, so each appearance is moved to
`appear_s - t_start` mission seconds. The twin's trees, ground and radio draws stay its own (`--seed`, default 1).
The twin stops at `mission.duration_s` (2400 s), where the twin's batch stops; the flight's runner flew on to the line's
last landing, but its planners still read 2400 s (`--duration` changes only the runner's loop), so a longer twin run would
plan more outer-search pieces than the flight did. Compare the flight's reports by mission 2400 s. Writes `<out>/layout_r<R_COMM><tag>.json`.
    python fly_layout_b14.py --root <worktree> --manifest M --sites S --rcomm 50 --t-start 50.808 --out <dir>
"""
import argparse, json, sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--root", required=True, help="the worktree whose cdawn/ is flown")
ap.add_argument("--manifest", required=True)
ap.add_argument("--sites", required=True, help="sites JSON extracted from the flight's ground_truth.json")
ap.add_argument("--rcomm", type=float, required=True)
ap.add_argument("--t-start", type=float, required=True, help="the flight's runner t_start (sim s)")
ap.add_argument("--duration", type=float, default=2400.0, help="keep 2400: the planners read it")
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--out", required=True)
ap.add_argument("--tag", default="")
a = ap.parse_args()
sys.path.insert(0, str(Path(a.root).resolve()))
from cdawn.eval import batch  # noqa: E402
from cdawn.twin import sim as tsim  # noqa: E402
from cdawn.twin.world import Site  # noqa: E402

man = json.loads(Path(a.manifest).read_text())
sites = json.loads(Path(a.sites).read_text())["sites"]
orig_build = tsim.build_world


def build_world(sc, seed):
    w = orig_build(sc, seed)
    pads = [tuple(v["spawn"]["enu"][:2]) for v in man["vehicles"]]
    assert [tuple(p[:2]) for p in w.pads[:len(pads)]] == pads, "the manifest's pads are not the twin's"
    assert tuple(man["gcs"]["pose_enu"][:2]) == tuple(w.gcs_pose[:2]), "the manifest's GCS is not the twin's"
    w.sites = [Site(index=s["index"], marker_id=s["marker_id"], type=s["type"], x=s["marker_enu"][0],
                    y=s["marker_enu"][1], z=w.ground_z(*s["marker_enu"]),
                    appear_s=max(0.0, s["appear_s"] - a.t_start) if s["appear_s"] else 0.0, under_canopy=False,
                    vertical_transmittance=1.0) for s in sites]
    return w


tsim.build_world = build_world
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
tag = f"r{a.rcomm:g}{a.tag}"
job = {"scenario": "uavsim_forest_1000", "seed": a.seed, "profile": "baseline", "schedule": [], "fleet": 24,
       "params": {"R_COMM": a.rcomm, "R_SAFE": 20.0, "T_MAX_BATTERY": 20.0},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": a.duration}},
       "log_dir": str(out / f"logs_{tag}"), "use_tuned": False}
keep, orig = {}, batch.make_sim


def make(job_):
    sim = keep["sim"] = orig(job_)
    return sim


batch.make_sim = make
r = batch.run_one(job)
m = r["metrics"]
ev = keep["sim"].rec.events
reps = {}
for e in ev:
    if e.get("ev") == "gcs_report" and e["marker_id"] not in reps:
        reps[e["marker_id"]] = (e["t"], e["latency_s"])
res = {"run_dir": r["run_dir"], "rcomm": a.rcomm, "duration": a.duration, "t_start_shift": a.t_start,
       **{k: m.get(k) for k in ("connectivity", "sites_found", "in_deadline", "detect_to_gcs_p95_s", "min_sep_m",
                                "separation_violations", "collisions", "geofence_exits", "out_of_charge",
                                "longest_sortie_s", "sortie_overtime", "all_home", "safety_interventions_acting")},
       "reports_by_2400": sum(t <= 2400.0 for t, _ in reps.values()),
       "inside_10s_by_2400": sum(t <= 2400.0 and lat <= 10.0 for t, lat in reps.values()),
       "reports": {k: [round(t, 2), lat] for k, (t, lat) in sorted(reps.items())},
       "line_takeoffs": sum(e["ev"] == "conveyor_entry" for e in ev),
       "outer_launches": sum(e["ev"] == "excursion_launch" for e in ev),
       "last_event_t": ev[-1]["t"] if ev else None}
(out / f"layout_{tag}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
print(json.dumps(res, indent=1, default=str))
