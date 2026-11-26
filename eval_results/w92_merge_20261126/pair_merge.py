"""Merge check (twin): pair records/w92merge/ (the W9.2 merge into main) with records/w92tip/ (the W9.2 branch tip 859fe73).

Each flight's events.jsonl (without its provenance line, which carries the commit and wall clock) and judge.jsonl are
read from the worktree that flew it and hashed; the pair is event-identical when both hashes match. Sites found,
inside 10 s, route to the mast and hard-constraint events are recomputed from the logs with `cdawn.eval.metrics`.

    python pair_merge.py [--md table.md]
"""
import argparse, glob, hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
from cdawn.config.loader import load_scenario          # noqa: E402
from cdawn.eval.metrics import from_logs               # noqa: E402

HARD = ("collision", "separation_violation", "geofence_exit", "out_of_charge", "sortie_overtime")
ROOTS = {"w92merge": REPO.parent / "cdawn_w92merge", "w92tip": REPO.parent / "cdawn_w92tip"}
ap = argparse.ArgumentParser()
ap.add_argument("--md")
a = ap.parse_args()
sc = load_scenario("uavsim_forest_1000")
SCORING, TYPES, DL = sc.section("scoring"), list(sc.get("sites.types")), sc.num("comms.report_deadline_s")


def flight(side, p):
    rec = json.loads(Path(p).read_text())
    if "error" in rec:
        return {"error": rec["error"].strip().splitlines()[-1]}
    d = ROOTS[side] / rec["run_dir"]
    ev_l = open(d / "events.jsonl", encoding="utf-8").readlines()
    jd_l = open(d / "judge.jsonl", encoding="utf-8").readlines()
    ev, jd = [json.loads(x) for x in ev_l], [json.loads(x) for x in jd_l]
    m = from_logs(ev, jd, SCORING, TYPES, DL)
    end = next(e for e in reversed(ev) if e.get("ev") == "mission_end")
    return {"commit": ev[0].get("code_version"), "n": len(ev_l) - 1, "found": m["sites_found"], "in10": m["in_deadline"],
            "conn": m["connectivity"], "minsep": end.get("min_sep_m"),
            "hard": sum(e.get("ev") in HARD for e in jd + ev),
            "h": hashlib.sha256("".join(ev_l[1:]).encode() + b"|" + "".join(jd_l).encode()).hexdigest()[:12]}


md = ["Twin, W9.2 merge into main against the W9.2 branch tip, recomputed from each run's events.jsonl + judge.jsonl.", "",
      "| flight | merge commit | tip commit | events | sites found | inside 10 s | route to the mast | closest pair (m) | "
      "hard-constraint events | hash merge / tip | event-identical |", "|---|---|---|---|---|---|---|---|---|---|---|"]
ok = True
for p in sorted(glob.glob(str(HERE / "records" / "w92merge" / "*.json"))):
    q = HERE / "records" / "w92tip" / Path(p).name
    m, t = flight("w92merge", p), flight("w92tip", q) if q.exists() else {"error": "missing"}
    if "error" in m or "error" in t:
        md.append(f"| {Path(p).stem} | ERROR {m.get('error')} | {t.get('error')} |"); ok = False
        continue
    same = m["h"] == t["h"]
    ok &= same and m["hard"] == 0
    md.append(f"| {Path(p).stem} | {m['commit']} | {t['commit']} | {m['n']} / {t['n']} | {m['found']} / {t['found']} | "
              f"{m['in10']} / {t['in10']} | {m['conn']:.4f} / {t['conn']:.4f} | {m['minsep']} / {t['minsep']} | "
              f"{m['hard']} / {t['hard']} | {m['h']} / {t['h']} | {'yes' if same else 'no'} |")
md += ["", f"All event-identical with 0 hard-constraint events: {'yes' if ok else 'NO'}"]
text = "\n".join(md)
print(text)
if a.md:
    Path(a.md).write_text(text + "\n")
