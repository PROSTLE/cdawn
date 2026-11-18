"""B02 sixth review: the review flights (runs/*/*.json) beside the worker's flight of the same case."""
import glob, json, sys
from pathlib import Path
H = Path(__file__).resolve().parent
E = H.parent
REF = {  # review flight -> worker's flight of the same case (commit in brackets)
    "plain/baseline_s1_r100.json": ["w33_20261118/runs/baseline_s1_r100.json", "b02_worker6_20261118/check_f2/baseline_s1_r100.json"],
    "plain/baseline_s1_r50.json": ["w33_20261118/runs/baseline_s1_r50.json", "b02_worker6_20261118/check_f2/baseline_s1_r50.json"],
    "delayed/baseline_s1_r100.json": ["w33_20261118/extra/delayed/baseline_s1_r100.json", "b02_worker6_20261118/check_f2/delayed/baseline_s1_r100.json"],
    "delayed/baseline_s1_r50.json": ["w33_20261118/extra/delayed/baseline_s1_r50.json", "b02_worker6_20261118/check_f2/delayed/baseline_s1_r50.json"],
    "drops/drop_rot900_s1_r100.json": ["b02_worker6_20261118/f2_try2/drop_rot900_s1_r100.json"],
}
K = ["connectivity", "in_deadline", "sites_found", "min_sep_m", "separation_violations", "collisions", "geofence_exits",
     "out_of_charge", "sortie_overtime", "longest_sortie_s", "safety_interventions_acting", "all_home", "alive_at_end",
     "chain_full_first_s", "last_down_s", "battery_short"]
print("| flight | source | " + " | ".join(K) + " |")
print("|---|---|" + "---|" * len(K))
for f in sorted(glob.glob(str(H / "runs/*/*.json"))):
    rel = str(Path(f).relative_to(H / "runs"))
    for src, p in [("review 487ddea", Path(f))] + [(r.split("/")[0], E / r) for r in REF.get(rel, [])]:
        if not p.exists():
            print(f"| {rel} | {src} | missing |"); continue
        r = json.load(open(p))
        print(f"| {rel} | {src} | " + " | ".join(str(r.get(k)) for k in K) + " |")
