"""B04 review: re-flown flights against the worker's recorded results, field by field (refly.sh)."""
import json, sys
from pathlib import Path
W = Path("/Users/aryankalra/Desktop/iitb")
E = W / "b04_review/eval_results"
KEYS = ["connectivity", "in_deadline", "sites_found", "min_sep_m", "separation_violations", "collisions", "geofence_exits",
        "out_of_charge", "sortie_overtime", "longest_sortie_s", "safety_interventions_acting", "all_home", "turns_missed",
        "drone_lost_alarms"]
def last_json(p):
    s = Path(p).read_text(); i = s.rfind("\n{") if not s.startswith("{") else 0
    return json.loads(s[s.find("{", i):])
pairs = [
    ("S7 before 5d96b44 noise_s2", W / "b04rv_5d96b44/s7_noise_s2.log", E / "b04_worker3_20261119/s7/before_5d96b44/noise_s2.json"),
    ("S7 after a6e25fe noise_s2", W / "b04rv_a6e25fe/s7_noise_s2.log", E / "b04_worker3_20261119/s7/after_a6e25fe/noise_s2.json"),
    ("BER 1e-3 r50 s1 340991c", W / "b04rv_340991c/runs/b04rv/bercurve_1e-3_s1_r50.json", E / "w4_ber_20261119/after/bercurve_1e-3_s1_r50.json"),
    ("BER 3e-2 r100 s1 340991c", W / "b04rv_340991c/runs/b04rv/bercurve_3e-2_s1_r100.json", E / "w4_ber_20261119/after/bercurve_3e-2_s1_r100.json"),
    ("emergency r100 s1 770c7a2", W / "b04rv_770c7a2/runs/b04rv/emergency_s1_r100.json", E / "b04_worker3_20261119/step5/after_770c7a2/emergency_s1_r100.json"),
    ("final fail2 r50 s3 50744d4", W / "b04_fly_50744d4/runs/b04rv/fail2_s3_r50.json", E / "w4_20261119/flight_results/fail2_s3_r50.json"),
]
for name, a, b in pairs:
    try:
        x, y = last_json(a), json.loads(b.read_text())
    except Exception as ex:
        print(f"{name}: cannot compare ({ex})"); continue
    diffs = []
    for k in KEYS + ["acting"]:
        if k in x or k in y:
            if x.get(k) != y.get(k): diffs.append(f"{k} {y.get(k)} -> {x.get(k)}")
    xm, ym = x.get("metrics") or {}, y.get("metrics") or {}
    for k in ("emergency_response_s", "pdr_report", "conveyor_losses"):
        if (k in xm or k in ym) and xm.get(k) != ym.get(k): diffs.append(f"metrics.{k} differ")
    print(f"{name}: " + ("identical on every compared field" if not diffs else "; ".join(diffs)))
