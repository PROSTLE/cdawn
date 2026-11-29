"""Event identity, fix against base, for every seeded and Q flight of the gate (twin). Every event but the code version,
checkout paths and wall clock.  python identity.py <base tree> <fix tag>"""
import json, glob, sys
from pathlib import Path
B, FT = Path(sys.argv[1]), sys.argv[2]
H = Path(__file__).resolve().parent
F = H.parent.parent
BR = B / "eval_results/fast_refill_20261128"
META = ("code_version", "wall_start_utc", "scenario_sources", "params_path")


def ev(p):
    out = []
    for line in open(p):
        e = json.loads(line)
        for k in META:
            e.pop(k, None)
        out.append(e)
    return out


for prof in ("baseline", "fail1"):
    same, diff = 0, []
    for p in sorted(glob.glob(str(H / FT / f"conveyor_{prof}_*.json"))):
        r, a = json.load(open(p)), json.load(open(BR / "fix_daca61f" / Path(p).name))
        if ev(B / a["run_dir"] / "events.jsonl") == ev(F / r["run_dir"] / "events.jsonl"):
            same += 1
        else:
            diff.append(Path(p).stem)
    print(f"{prof}: identical {same}, differ {len(diff)} {diff}")
for q in ("q3_ab", "q3_b", "e16_t900", "q1_all", "q2_tmax", "q4_overlap", "q5_rise", "q6_rsafe25"):
    a = glob.glob(str(BR / f"q_fix_daca61f/twin_logs_{q}/*/events.jsonl"))[0]
    b = glob.glob(str(H / f"q_{FT}/twin_logs_{q}/*/events.jsonl"))[0]
    print(q, "identical" if ev(a) == ev(b) else "differ")
