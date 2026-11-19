"""B04 review: recompute the step 7 gate from the raw twin logs (events.jsonl, judge.jsonl), not from metrics.py.

    python eval_results/b04_review_20261119/recompute_final.py <runs/w4_final> <eval_results/w4_20261119/flight_results>

Reads only the log records; uses no cdawn code. Prints per-flight mismatches against the worker's json and a
per-profile table, then the gate.
"""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path

root, fr = Path(sys.argv[1]), Path(sys.argv[2])
HARD = ("collision", "separation_violation", "geofence_exit", "out_of_charge")
DROPS = ("drop_rot900", "drop_rot1200")
rows, mism, fails = [], [], []
for jf in sorted(fr.glob("*.json")):
    w = json.loads(jf.read_text())
    run = root.parent.parent / w["run_dir"] if not (root / Path(w["run_dir"]).name).exists() else None
    d = root / "logs" / Path(w["run_dir"]).name
    ev = [json.loads(l) for l in open(d / "events.jsonl")]
    jg = [json.loads(l) for l in open(d / "judge.jsonl")]
    kinds = Counter(r["ev"] for r in jg)
    hard = {k: kinds.get(k, 0) for k in HARD}
    sorties = [r for r in jg if r["ev"] == "sortie"]
    over = [r for r in sorties if r["duration_s"] > r["t_max_s"] + 1e-6]
    over_nt = [r for r in over if not r.get("tolerated")]
    ot_recs = [r for r in jg if r["ev"] == "sortie_overtime"]
    ot_nt = sum(1 for r in ot_recs if not r.get("tolerated"))
    ends = Counter(r["end"] for r in sorties)
    end = next(e for e in ev if e.get("ev") == "mission_end")
    home = end.get("home") or {}
    lost = {e["drone"] for e in ev if e.get("ev") == "disturbance" and e.get("kind") == "uav_failure"}
    # connectivity: airborne-time-weighted fraction connected, integrated over topology records
    air = conn = 0.0; last = None
    for e in ev:
        if e.get("ev") == "topology":
            if last is not None:
                dt = e["t"] - last; a = set(e["airborne"])
                air += dt * len(a); conn += dt * len(a & set(e["connected"]))
            last = e["t"]
    connectivity = conn / air if air else None
    # images inside 10 s: distinct marker ids whose first complete image was within the deadline
    rep_mid = {}
    for e in ev:
        if e.get("ev") == "gcs_report": rep_mid.setdefault(e["key"], e.get("marker_id"))
    first_img = {}
    for e in ev:
        if e.get("ev") == "gcs_image_complete":
            m = rep_mid.get(e["key"])
            if m is not None and m not in first_img: first_img[m] = e["within_deadline"]
    inside = sum(1 for v in first_img.values() if v)
    marks = [e for e in ev if e.get("ev") == "disturbance" and e.get("kind") == "emergency"]
    cov = [r for r in jg if r["ev"] == "emergency_covered"]
    em = round(cov[0]["t"] - marks[0]["t"], 1) if marks and cov else None
    m = w["metrics"]
    key = (w["profile"], w["r_comm"])
    chk = {
        "min_sep": (end.get("min_sep_m"), m.get("min_sep_m")),
        "connectivity": (round(connectivity, 4) if connectivity else None, m.get("connectivity")),
        "hard": (tuple(hard.values()), (m["collisions"], m["separation_violations"], m["geofence_exits"], m["out_of_charge"])),
        "overtime_nt": (ot_nt, m["sortie_overtime"]),
        "longest": (max(r["duration_s"] for r in sorties), m["longest_sortie_s"]),
        "all_home": (all(home.values()) if home else None, m["all_home"]),
        "in10": (inside, m["in_deadline"]),
        "emergency": (em, m.get("emergency_response_s")),
    }
    for k, (a, b) in chk.items():
        if k == "connectivity" and a is not None and b is not None and abs(a - b) < 2e-4: continue
        if k == "emergency" and a is not None and b is not None and abs(a - b) < 0.11: continue
        if a != b: mism.append(f"{jf.stem}: {k} raw {a} worker {b}")
    lost_in_home = sorted(lost & set(home))
    rows.append(dict(p=w["profile"], rc=w["r_comm"], seed=w["seed"], hard=hard, ot_nt=ot_nt, over_nt=len(over_nt),
                     over=len(over), ends=ends, home=all(home.values()) if home else None, lost=len(lost),
                     lost_in_home=lost_in_home, minsep=end.get("min_sep_m"), conn=connectivity, inside=inside,
                     longest=max(r["duration_s"] for r in sorties), em=em, code=ev[0].get("code_version")))
    tag = f"{jf.stem}"
    hard_n = sum(hard.values()) + ot_nt
    if w["profile"] in DROPS:
        if hard["separation_violation"] or hard["collision"] or hard["out_of_charge"] or ot_nt: fails.append(tag)
    elif hard_n or not all(home.values()): fails.append(tag)
    if w["r_comm"] == 100 and w["profile"] in ("baseline", "ber_1e-4") and (connectivity < 0.90 or inside < 9):
        fails.append(tag + " conn/in10")

print("code versions:", Counter(r["code"] for r in rows))
print(f"flights: {len(rows)}; mismatches raw vs worker json: {len(mism)}")
for x in mism: print("  ", x)
g = defaultdict(list)
for r in rows: g[(r["p"], r["rc"])].append(r)
print("\n| profile | R_COMM | n | coll/sep/fence/flat | overtime not tolerated (records / sorties > limit) | sorties > limit, all | sortie ends | longest s | closest m | conn % | in 10 s | all home | emergency s |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for (p, rc), rs in sorted(g.items()):
    h = [sum(r["hard"][k] for r in rs) for k in HARD]
    ends = sum((r["ends"] for r in rs), Counter())
    print(f"| {p} | {rc:g} | {len(rs)} | {'/'.join(map(str,h))} | {sum(r['ot_nt'] for r in rs)} / {sum(r['over_nt'] for r in rs)} | "
          f"{sum(r['over'] for r in rs)} | {dict(ends)} | {max(r['longest'] for r in rs):.1f} | {min(r['minsep'] for r in rs):.2f} | "
          f"{100*min(r['conn'] for r in rs):.1f}-{100*max(r['conn'] for r in rs):.1f} | {min(r['inside'] for r in rs)}-{max(r['inside'] for r in rs)} | "
          f"{sum(1 for r in rs if r['home'])}/{len(rs)} | {sorted(set(r['em'] for r in rs if r['em'] is not None)) or '–'} |")
print("\nlost drones listed in mission_end.home:", sum(len(r["lost_in_home"]) for r in rows))
print("Gate (recomputed from raw logs):", "PASS" if not fails else "FAIL " + ", ".join(fails))
