"""Compare the I35 check flights, before (main) and after (fix): every result .json compared whole apart from run_dir
and wall_s; for flights that differ, the hard-constraint counts and the headline metrics side by side."""
import json, sys
from pathlib import Path
base, fix = Path(sys.argv[1]), Path(sys.argv[2])
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
HEAD = ("connectivity", "sites_found", "in_deadline", "min_sep_m", "longest_sortie_s", "all_home")
def strip(o):
    if isinstance(o, dict):
        return {k: strip(v) for k, v in o.items() if k not in ("run_dir", "wall_s", "log_dir")}
    if isinstance(o, list):
        return [strip(v) for v in o]
    return o
def flat(d, out=None, pre=""):
    out = {} if out is None else out
    for k, v in d.items():
        if isinstance(v, dict):
            flat(v, out, pre + k + ".")
        else:
            out[pre + k] = v
    return out
same = diff = missing = 0
hard_after = 0
rows = []
for fb in sorted(base.rglob("*.json")):
    rel = fb.relative_to(base)
    ff = fix / rel
    if not ff.exists():
        missing += 1; rows.append(f"MISSING after: {rel}"); continue
    a, b = json.loads(fb.read_text()), json.loads(ff.read_text())
    fa, fbb = flat(strip(a)), flat(strip(b))
    for k, v in fbb.items():
        if k.split(".")[-1] in HARD and isinstance(v, (int, float)) and v:
            hard_after += 1; rows.append(f"HARD after: {rel} {k}={v}")
    if strip(a) == strip(b):
        same += 1; continue
    diff += 1
    keys = [k for k in fa if k.split(".")[-1] in HEAD + HARD and fa.get(k) != fbb.get(k)]
    changed = sorted(k for k in set(fa) | set(fbb) if fa.get(k) != fbb.get(k))
    rows.append(f"DIFF {rel}: " + "; ".join(f"{k} {fa.get(k)} -> {fbb.get(k)}" for k in keys) + f"  ({len(changed)} fields differ)")
print(f"identical {same}, differ {diff}, missing after {missing}, hard-constraint counts > 0 after: {hard_after}")
print("\n".join(rows))
