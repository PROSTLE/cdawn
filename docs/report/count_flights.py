"""How many flights stand behind the report: distinct twin flights recorded under eval_results/ (one per run folder name,
so a record copied into two batches counts once; records without a run folder are left out) and archived uavsim runs.
    python docs/report/count_flights.py        from the repository root; writes docs/report/tables/flight_counts.json"""
import glob
import json
import os
import subprocess
import tarfile

import yaml

def airborne_s(m):
    """Airborne drone-seconds of a flight: downtime is the airborne time without a route, connectivity the share with one."""
    c, d = m.get("connectivity"), m.get("downtime_s")
    return d / (1 - c) if isinstance(c, (int, float)) and isinstance(d, (int, float)) and c < 1 else None


seen, air = {}, {}
for f in subprocess.check_output(["git", "ls-files", "eval_results"], text=True).split("\n"):
    if not (f.endswith(".json") or (f.endswith(".jsonl") and "runs" in os.path.basename(f))) or not os.path.exists(f):
        continue
    try:
        d = [json.loads(x) for x in open(f) if x.strip()] if f.endswith(".jsonl") else json.load(open(f))
    except ValueError:
        continue
    for r in d if isinstance(d, list) else [d]:
        if not isinstance(r, dict) or "seed" not in r or not ("metrics" in r or "sites_found" in r or "min_sep_m" in r):
            continue
        prov = r.get("provenance") if isinstance(r.get("provenance"), dict) else {}
        run = r.get("run_dir") or r.get("run_id") or r.get("log_dir")
        if run and (r.get("backend") or prov.get("backend")) != "uavsim":
            k = str(run).rstrip("/").split("/")[-1]; seen[k] = str(r.get("scenario"))
            if seen[k] == "uavsim_forest_1000" and airborne_s(r.get("metrics") or r):
                air[k] = airborne_s(r.get("metrics") or r)
out = {"twin_1km_airborne_drone_hours": round(sum(air.values()) / 3600), "twin_1km_flights_with_airborne_time": len(air), "twin_1km": sum(v == "uavsim_forest_1000" for v in seen.values())}
F = json.load(open("docs/report/tables/flights.json"))
ua = [airborne_s(f["mission"]) for f in F.values() if f.get("mission") and airborne_s(f["mission"])]
out |= {"uavsim_1km_airborne_drone_hours": round(sum(ua) / 3600), "uavsim_1km_flights_with_airborne_time": len(ua)}
runs = []
for f in sorted(glob.glob("../uavsim_runs/*.tar.gz")):
    t = tarfile.open(f); sc, md = None, None
    for m in t:
        if m.name.endswith("scenario.yaml"): sc = yaml.safe_load(t.extractfile(m))
        if m.name.endswith("bag/metadata.yaml"): md = yaml.safe_load(t.extractfile(m))
        if sc and md: break
    s = md["rosbag2_bagfile_information"]["duration"]["nanoseconds"] / 1e9 if md else 0.0
    runs.append((os.path.basename(f), sc["world"]["gcs_pose"][0] == -615 if sc else False, s))
if runs:
    km = [r for r in runs if r[1] and r[2] > 60]           # Q0 was refused before take-off: 29 s
    out |= {"uavsim_archives": len(runs), "uavsim_sim_hours": round(sum(r[2] for r in runs) / 3600, 1),
            "uavsim_1km_flights": len(km), "uavsim_1km_sim_hours": round(sum(r[2] for r in km) / 3600, 1)}
json.dump(out, open("docs/report/tables/flight_counts.json", "w"), indent=1); print(out)
