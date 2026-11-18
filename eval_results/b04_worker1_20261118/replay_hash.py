"""Brief B04 step 0 gate: does a flight replay bit for bit? Flies one run with the `cdawn` of the tree this script
is run from (pass the tree's root as the first argument) and prints a SHA-256 of its event and truth logs.

    python eval_results/b04_worker1_20261118/replay_hash.py <tree> <frontier|conveyor> <profile> <R_COMM> <seed> [vary]

The provenance record is left out (it names the commit and the scenario file's hash). For a comparison across
commits, `--strip-new` drops what step 0 adds to the logs without changing the flight: the slot keys of a
`uav_failure` record, and `mission_end.home` (F10 counts drones run flat there)."""
import hashlib
import json
import sys
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import yaml  # noqa: E402

from cdawn.eval import batch  # noqa: E402

mode, prof, rc, seed = sys.argv[2], sys.argv[3], float(sys.argv[4]), int(sys.argv[5])
vary = "vary" in sys.argv[6:]
strip = "--strip-new" in sys.argv
profiles = yaml.safe_load((tree / "scenarios" / "eval_profiles.yaml").read_text(encoding="utf-8"))
job = {"scenario": "uavsim_forest_500", "seed": seed, "profile": prof, "schedule": profiles[prof] or [],
       "params": {"R_COMM": rc}, "log_dir": False}
if mode == "conveyor":
    job.update(fleet={50.0: 19, 75.0: 18, 100.0: 18}[rc], use_tuned=False, overrides={"policy": {"mode": "conveyor"}})
if vary:
    job["vary"] = True
keep = {}
orig = batch.make_sim


def mk(j):
    s = orig(j)
    keep["sim"] = s
    return s


batch.make_sim = mk
r = batch.run_one(job)
sim = keep["sim"]
ev = []
for e in sim.rec.events:
    if e.get("ev") == "provenance":
        continue
    if strip:
        e = dict(e)
        if e.get("ev") == "disturbance":
            for k in ("phase", "slot", "slot_kind"):
                e.pop(k, None)
        if e.get("ev") == "mission_end":
            e.pop("home", None)
    ev.append(e)
blob = json.dumps({"events": ev, "judge": sim.rec.judge}, sort_keys=True, default=str).encode()
m = r["metrics"]
print(json.dumps({"tree": tree.name, "mode": mode, "profile": prof, "r_comm": rc, "seed": seed, "vary": vary,
                  "events": len(ev), "sha256": hashlib.sha256(blob).hexdigest()[:16],
                  "connectivity": m["connectivity"], "found": m["sites_found"], "min_sep_m": m["min_sep_m"],
                  "losses": m.get("conveyor_losses"), "all_home": m["all_home"],
                  "schedule": r.get("schedule_flown")}, default=str))
