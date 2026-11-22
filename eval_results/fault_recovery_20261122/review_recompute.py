# Independent recompute (reviewer): hard-constraint counts over every committed flight json, and extra downtime
# for the headline rows from the raw undisturbed events.jsonl (own integration: state at a topology event holds
# until the next one).
import json, glob, sys, os
from pathlib import Path
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
tot = 0; bad = []; minsep = 1e9; longest = 0
for p in sorted(glob.glob("step*/*.json")):
    j = json.load(open(p)); tot += 1
    if any(j.get(k, 0) for k in HARD) or not j.get("all_not_off_home", j.get("all_home", True)):
        bad.append(p)
    minsep = min(minsep, j.get("min_sep_m", 1e9)); longest = max(longest, j.get("longest_sortie_s", 0))
print(f"flights {tot}, with a hard-constraint event or a drone not home: {len(bad)} {bad[:5]}; min sep {minsep} m; longest sortie {longest} s")
def dt_after(run_dir, t0, roots):
    for r in roots:
        f = Path(r) / run_dir / "events.jsonl"
        if f.exists(): break
    else:
        return None
    prev = None; tot = 0.0
    for line in open(f):
        e = json.loads(line)
        if e.get("ev") != "topology": continue
        t = e["t"]; n = len(set(e["airborne"]) - set(e["connected"]))
        if prev is not None:
            a, b = max(prev[0], t0), t
            if b > a: tot += (b - a) * prev[1]
        prev = (t, n)
    return tot
roots = sys.argv[1:]
for d, cases in (("step2_302ea8a", ["pad_t500_s1_r50", "pad_t1000_s1_r50", "pad_t1500_s1_r50"]),
                 ("step3_302ea8a", ["pad_t500_s1_r50_grounded", "pad_second-padat900_t500_s1_r50", "link_mast_t1000_s1_r50_grounded"]),
                 ("step3_e6d9d0b", ["pad_t500_s1_r50_grounded", "pad_t1000_s1_r50_grounded", "pad_t1500_s1_r50_grounded",
                                    "search_t500_s1_r50_grounded", "link_far_t500_s1_r50_grounded", "link_mast_t500_s1_r50_grounded",
                                    "pad_second-padat900_t500_s1_r50", "pad_second-searchat900_t500_s1_r50", "link_mast_t1000_s1_r50_grounded"])):
    base = json.load(open(f"{d}/none_t0_s1_r50.json"))
    for c in cases:
        j = json.load(open(f"{d}/{c}.json"))
        tf = max(x["t"] for x in j["picked"]) if "second" not in c else min(x["t"] for x in j["picked"])
        tf = min(x["t"] for x in j["picked"])
        if j.get("ground_spare"): tf = min(x["t"] for x in j["picked"])
        b = dt_after(base["run_dir"], tf, roots)
        print(f"{d}/{c}: t0 {tf}, downtime_after {j['downtime_after_s']}, undisturbed after t0 {b and round(b,1)}, "
              f"extra {b is not None and round(j['downtime_after_s']-b)}, conn {j['connectivity']}, skips {len(j.get('skips',[]))}, rec {j['conveyor_recovery_s']}")
