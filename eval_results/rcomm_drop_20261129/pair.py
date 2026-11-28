"""Twin only. Pairs each flight of `jobs.txt` flown on the branch `rcomm-drop` (07 D260) with the same flight on `main`
(worktree `../cdawn_rcommdrop_base`), recomputing the numbers from each flight's own events.jsonl + judge.jsonl with
`cdawn.eval.metrics`, and hashing both logs (without the provenance line, which carries the commit and wall clock): a
pair is event-identical when the hashes match. Writes table.md and copies the per-flight records into records/.

    python pair.py
"""
import glob, hashlib, json, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
from cdawn.config.loader import load_scenario          # noqa: E402
from cdawn.eval.metrics import from_logs               # noqa: E402

ROOT = {"branch": REPO, "base": REPO.parent / "cdawn_rcommdrop_base"}
HARD = ("collision", "separation_violation", "geofence_exit", "out_of_charge", "sortie_overtime")
sc = load_scenario("uavsim_forest_1000")
SCORING, TYPES, DL = sc.section("scoring"), list(sc.get("sites.types")), sc.num("comms.report_deadline_s")


def flights(side):
    out = {}
    for p in glob.glob(str(HERE / "records" / f"w92_{side}" / "*.json")):
        r = json.loads(Path(p).read_text())
        out["w92 " + Path(p).stem] = (r, ROOT[side] / r["run_dir"] if "run_dir" in r else None)
    for p in glob.glob(str(HERE / "logs" / f"combo_{side}" / "twin_*.json")):
        r = json.loads(Path(p).read_text())
        dst = HERE / "records" / f"combo_{side}"
        dst.mkdir(parents=True, exist_ok=True)
        shutil.copy(p, dst / Path(p).name)
        out["combo " + Path(p).stem] = (r, HERE / r["run_dir"])
    return out


def read(rec, d):
    if d is None or not (d / "events.jsonl").exists():
        return {"error": (rec.get("error") or "no log").strip().splitlines()[-1]}
    ev_l = open(d / "events.jsonl", encoding="utf-8").readlines()
    jd_l = open(d / "judge.jsonl", encoding="utf-8").readlines()
    ev, jd = [json.loads(x) for x in ev_l], [json.loads(x) for x in jd_l]
    m = from_logs(ev, jd, SCORING, TYPES, DL)
    end = next((e for e in reversed(ev) if e.get("ev") == "mission_end"), {})
    reac = [e for e in ev if e.get("ev") in ("conveyor_change_kept", "conveyor_change_announced")]
    r = reac[0] if reac else {}
    succ = [e for e in ev if e.get("ev") == "conveyor_entry" and r and e["t"] > r["t"]]
    return {"commit": ev[0].get("code_version"), "n": len(ev_l) - 1, "found": m["sites_found"], "in10": m["in_deadline"],
            "conn": m["connectivity"], "minsep": end.get("min_sep_m", m.get("min_sep_m")),
            "sortie": m.get("longest_sortie_s"),
            "hard": sum(e.get("ev") in HARD for e in jd + ev),
            "react": (f"{r['t']} {r['ev'].replace('conveyor_change_', '')}"
                      + (f" ({r['why']})" if "why" in r else f", successor {r.get('successor_t0')}")) if r else "none",
            "h": hashlib.sha256("".join(ev_l[1:]).encode() + b"|" + "".join(jd_l).encode()).hexdigest()[:12]}


B, A = flights("branch"), flights("base")
md = ["Twin (`uavsim_forest_1000`, fleet 24), branch `rcomm-drop` against `main`, recomputed from each flight's "
      "events.jsonl + judge.jsonl. `w92`: `../w92_params_1km_20261126/fly_w92.py` (varied seeds); `combo`: "
      "`../flights_1km_20261127/fly_twin_combo.py` (flight A's layout, 2400 s).", "",
      "| flight | reaction to the change: branch / main | sites found | inside 10 s | route to the mast | closest pair (m) | "
      "longest sortie (s) | hard-constraint events | hash branch / main | event-identical |",
      "|---|---|---|---|---|---|---|---|---|---|"]
for k in sorted(B):
    b = read(*B[k])
    a = read(*A[k]) if k in A else {"error": "missing"}
    if "error" in b or "error" in a:
        md.append(f"| {k} | ERROR {b.get('error', '')} / {a.get('error', '')} |"); continue
    md.append(f"| {k} | {b['react']} / {a['react']} | {b['found']} / {a['found']} | {b['in10']} / {a['in10']} | "
              f"{b['conn']:.4f} / {a['conn']:.4f} | {b['minsep']} / {a['minsep']} | {b['sortie']} / {a['sortie']} | "
              f"{b['hard']} / {a['hard']} | {b['h']} / {a['h']} | {'yes' if b['h'] == a['h'] else 'no'} |")
text = "\n".join(md)
(HERE / "table.md").write_text(text + "\n", encoding="utf-8")
print(text)
