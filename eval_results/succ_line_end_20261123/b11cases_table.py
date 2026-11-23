"""07 D211: B11's announced-change cases before (base) and with the fix (new), from b11cases/<tree>/<tag>.json."""
import glob
import json
from pathlib import Path

H = ("case", "tree", "refused/crash", "announced (t, last entry, successor t0)", "launches (after change)",
     "hard events (sep / coll / fence / flat / overtime)", "closest pair m", "connectivity", "found", "inside 10 s",
     "last landing s", "all home")
print("| " + " | ".join(H) + " |\n|" + "---|" * len(H))
for tag in sorted({p.stem for p in Path("b11cases/base").glob("*.json")}):
    for tree in ("base", "new"):
        r = json.loads(Path(f"b11cases/{tree}/{tag}.json").read_text())
        jl = glob.glob(f"b11cases/{tree}/logs/{tag}/*/judge.jsonl")     # the last landing from the judge log
        r["last_sortie_end_t"] = max((json.loads(x)["t"] for x in open(jl[0]) if '"sortie"' in x), default=None)
        m = r.get("metrics") or {}
        bad = r.get("refused") or r.get("crash") or ""
        ann = "; ".join(f"{a['t']:.1f}, {a['last_entry']}, {a['successor_t0']}" for a in r.get("announced", []))
        hard = " / ".join(str(m.get(k)) for k in ("separation_violations", "collisions", "geofence_exits",
                                                    "out_of_charge", "sortie_overtime"))
        print(f"| {tag} | {tree} | {bad} | {ann} | {r.get('launches')} ({r.get('launches_after_change')}) | {hard} | "
              f"{r.get('min_sep_m')} | {m.get('connectivity')} | {m.get('sites_found')} | {m.get('in_deadline')} | "
              f"{r.get('last_sortie_end_t')} | {m.get('all_home')} |")
