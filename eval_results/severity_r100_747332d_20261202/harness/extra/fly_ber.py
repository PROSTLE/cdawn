"""A mid-flight bit-error jump (a judge dragging the panel's BER slider live, 03 S25), twin only. Runs h1km/fly15.py
unchanged, with three additions, all outside cdawn/:
1. Two profiles added where fly.py loads scenarios/eval_profiles.yaml (the archived code/ is not edited):
     berjump_1e-1:  BER 0 until 1200 s, then 1e-1 on every link to the end
     berpulse_1e-1: BER 1e-1 from 1200 s to 1500 s, then 0
   Both are plain `set_param ber` steps, the panel command bercurve_* and combined already use (no vary_t: same time
   on every seed). Any other profile (baseline) is the yaml's own.
2. `Simulation(..., mission_log=True)` (logging only; 4 flights at 1 km and 500 m gave metrics identical to the same
   flights without it, eval_results/final_extra_20261130/README.md), for windowed telemetry delivery.
3. After the flight, an `after_ber` section is added to the record, computed from the twin's own events and mission
   log: what the drones do after the jump, when the last one lands, where each ends (on its pad or landed out), and
   route to the mast, telemetry delivery and reports per time window.
    python extra/fly_ber.py h1km/fly15.py <repo> <mode> <R_COMM> <seed> <profile> <out dir> [overrides JSON]"""
import json, math, runpy, sys
from collections import Counter
from pathlib import Path

HARNESS = sys.argv[1]
REPO = Path(sys.argv[2]).resolve(); sys.path.insert(0, str(REPO))
import yaml
import cdawn.eval.batch as b

T_JUMP, T_BACK = 1200.0, 1500.0
EXTRA = {"berjump_1e-1": [{"t": T_JUMP, "cmd": "set_param", "name": "ber", "value": 0.1}],
         "berpulse_1e-1": [{"t": T_JUMP, "cmd": "set_param", "name": "ber", "value": 0.1},
                           {"t": T_BACK, "cmd": "set_param", "name": "ber", "value": 0.0}]}
_load = yaml.safe_load


def safe_load(s):
    d = _load(s)
    if isinstance(d, dict) and "bercurve_1e-1" in d:          # scenarios/eval_profiles.yaml
        d = {**d, **EXTRA}
    return d


yaml.safe_load = safe_load
HOLD = {}


def make_sim(job: dict):
    from cdawn.twin.sim import Simulation
    HOLD["sim"] = Simulation(job["scenario"], seed=job["seed"], fleet=job.get("fleet"),
                             log_dir=job.get("log_dir", False), params_override=job.get("params") or None,
                             overrides=job.get("overrides") or None, use_tuned=job.get("use_tuned", True),
                             run_tag=b.run_tag(job), vary=bool(job.get("vary")), mission_log=True)
    return HOLD["sim"]


b.make_sim = make_sim
sys.argv = [HARNESS] + sys.argv[2:]
runpy.run_path(HARNESS, run_name="__main__")


def windows(profile):
    """The same windows for every profile, so a jump, a pulse and the baseline compare window by window."""
    return [(0, T_JUMP), (T_JUMP, T_BACK), (T_BACK, T_BACK + 300), (T_BACK + 300, 3500)]


def analyse(sim, rec):
    ev = sim.rec.events
    n = len(sim.vehicles)
    topo = [e for e in ev if e.get("ev") == "topology"]
    trans = [e for e in ev if e.get("ev") == "state" and "drone" in e]
    snaps = [e for e in ev if e.get("ev") == "state" and "drones" in e]
    air_at = next((e["airborne"] for e in topo if e["t"] >= T_JUMP), [])
    last_air = max((e["t"] for e in topo if e["airborne"]), default=None)
    after = [e for e in trans if e["t"] >= T_JUMP]
    lands = [e for e in after if e.get("why") in ("touchdown", "touchdown_out")]
    # end state: the twin's own home test (sim.finish: alive, on the ground, within pad_radius of its pad)
    end = {}
    for name, v in sim.vehicles.items():
        home = bool(v.alive and v.on_ground and math.dist(v.pos[:2], v.pad[:2]) < sim.world.pad_radius_m)
        st = snaps[-1]["drones"][name]["state"] if snaps else None
        end[name] = {"state": st, "on_ground": bool(v.on_ground), "home": home,
                     "pad_dist_m": round(math.dist(v.pos[:2], v.pad[:2]), 1), "injected": name in sim.injected}
    # telemetry delivered at the GCS by send time (every drone sends one per second: originated = fleet x seconds)
    tel = []
    run_dir = Path(rec["run_dir"]) if Path(rec["run_dir"]).is_absolute() else REPO / rec["run_dir"]
    with open(run_dir / "mission_log" / "mission.jsonl", encoding="utf-8") as f:
        for line in f:
            if '"telemetry"' in line:
                r = json.loads(line)
                if r.get("kind") == "comms" and r.get("type") == "telemetry":
                    tel.append(r["sim_time"] - (r.get("latency_s") or 0.0))
    det = {}
    for e in ev:
        if e.get("ev") == "detection":
            det.setdefault(e["key"], e["t_detect"])
    rx = {}
    for e in ev:
        if e.get("ev") == "gcs_report":
            rx.setdefault(e["key"], e["t"])
    win = []
    for a, z in windows(rec["profile"]):
        ts = [e for e in topo if a <= e["t"] < z]
        air = sum(len(e["airborne"]) for e in ts)
        con = sum(len(e["connected"]) for e in ts)
        ks = [k for k, t in det.items() if a <= t < z]
        lat = sorted(rx[k] - det[k] for k in ks if k in rx)
        win.append({"from_s": a, "to_s": z, "airborne_drone_s": air,
                    "route_share": round(con / air, 4) if air else None,
                    "telemetry_delivered": sum(1 for t in tel if a <= t < z),
                    "telemetry_pdr": round(sum(1 for t in tel if a <= t < z) / (n * (z - a)), 4),
                    "detections": len(ks), "detections_at_gcs": len(lat),
                    "detect_to_gcs_p50_s": round(lat[len(lat) // 2], 1) if lat else None,
                    "at_gcs_inside_10s": sum(1 for x in lat if x <= 10.0)})
    return {"t_jump_s": T_JUMP, "t_back_s": T_BACK if rec["profile"].startswith("berpulse") else None,
            "airborne_at_jump": len(air_at), "last_airborne_s": last_air,
            "takeoffs_after_jump": sum(1 for e in after if e.get("to") == "TAKEOFF"),
            "touchdowns_after_jump": {"pad": sum(1 for e in lands if e["why"] == "touchdown"),
                                      "open_ground": sum(1 for e in lands if e["why"] == "touchdown_out")},
            "transitions_after_jump": Counter(f"{e.get('to')}:{e.get('why')}" for e in after).most_common(),
            "end_home": sum(1 for x in end.values() if x["home"]),
            "end_landed_out": sum(1 for x in end.values() if x["state"] == "LANDED_OUT"),
            "end_states": Counter(x["state"] for x in end.values()).most_common(),
            "end": end, "windows": win}


sim = HOLD.get("sim")
MODE, RC, SEED, PROFILE, OUT = sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), sys.argv[5], Path(sys.argv[6])
X = json.loads(sys.argv[7]) if len(sys.argv) > 7 else {}
FLEET = int(X.get("fleet", 24))                       # the record's name, exactly as fly.py makes it
TAG = f"{MODE}_{PROFILE}_r{RC:g}_s{SEED}" + (f"_n{FLEET}" if FLEET != 24 else "") + (f"_{X['tag']}" if X.get("tag") else "")
p = OUT / f"{TAG}.json"
if sim is not None and p.exists():
    rec = json.loads(p.read_text())
    if "metrics" in rec:
        try:
            rec["after_ber"] = analyse(sim, rec)
        except Exception:
            import traceback
            rec["after_ber_error"] = traceback.format_exc()
        p.write_text(json.dumps(rec, default=str, indent=1))
        a = rec.get("after_ber") or {}
        print(TAG, "after_ber: airborne at jump", a.get("airborne_at_jump"), "last airborne", a.get("last_airborne_s"),
              "home", a.get("end_home"), "landed out", a.get("end_landed_out"), flush=True)
