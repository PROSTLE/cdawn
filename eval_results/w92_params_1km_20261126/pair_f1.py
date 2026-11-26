"""Pair the F1-fix check flights (twin) from their raw logs: records_pair/<before>/ against records_pair/<after>/.

For every flight it reads the run's events.jsonl + judge.jsonl from the worktree that flew it and recomputes the scored
metrics with `cdawn.eval.metrics.from_logs` (sites found, inside 10 s, route to the mast = `connectivity`), the closest
airborne pair from `mission_end.min_sep_m` and the hard-constraint events from judge.jsonl. It also hashes both logs
(events without the provenance line, which carries the commit and wall clock) to say whether two flights are
event-identical, and names the first differing event when they are not.

    python pair_f1.py --before 0f7bbf6 --after 8be7946 [--md out.md]
"""
import argparse, glob, hashlib, json, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
from cdawn.config.loader import load_scenario          # noqa: E402
from cdawn.eval.metrics import from_logs               # noqa: E402

HARD = ("collision", "separation_violation", "geofence_exit", "out_of_charge", "sortie_overtime")
ap = argparse.ArgumentParser()
ap.add_argument("--before", required=True)
ap.add_argument("--after", required=True)
ap.add_argument("--md")
a = ap.parse_args()
sc = load_scenario("uavsim_forest_1000")
SCORING, TYPES, DL = sc.section("scoring"), list(sc.get("sites.types")), sc.num("comms.report_deadline_s")


def lines(p):
    with open(p, encoding="utf-8") as f:
        return f.readlines()


def flight(commit, rec_path):
    rec = json.loads(Path(rec_path).read_text())
    if "error" in rec:
        return {"error": rec["error"].strip().splitlines()[-1]}
    root = REPO.parent / f"cdawn_w92pair_{commit}"
    d = root / rec["run_dir"]
    ev_l, jd_l = lines(d / "events.jsonl"), lines(d / "judge.jsonl")
    ev = [json.loads(x) for x in ev_l]
    jd = [json.loads(x) for x in jd_l]
    assert ev[0]["ev"] == "provenance" and ev[0]["code_version"] == commit, (rec_path, ev[0].get("code_version"))
    m = from_logs(ev, jd, SCORING, TYPES, DL)
    end = next(e for e in reversed(ev) if e.get("ev") == "mission_end")
    sched = next((e for e in ev if e.get("ev") == "conveyor_schedule"), {})
    hard = defaultdict(int)
    for e in jd + ev:
        if e.get("ev") in HARD:
            hard[e["ev"]] += 1
    return {"found": m["sites_found"], "spawned": m["sites_spawned"], "in10": m["in_deadline"],
            "conn": m["connectivity"], "minsep": end.get("min_sep_m"), "hard": sum(hard.values()),
            "hard_by": dict(hard), "apron": rec.get("line", {}).get("apron_mode"),
            "entries": sum(e.get("ev") == "conveyor_entry" for e in ev),
            "outer": sum(e.get("ev") == "excursion_launch" for e in ev),
            "landed_out": sum(e.get("ev") == "conveyor_landed_out" for e in ev),
            "ev_lines": ev_l[1:], "jd_lines": jd_l,
            "h": hashlib.sha256("".join(ev_l[1:]).encode() + b"|" + "".join(jd_l).encode()).hexdigest()[:12],
            "rec_metrics": {k: rec["metrics"].get(k) for k in ("sites_found", "in_deadline", "connectivity", "min_sep_m")},
            "schedule_roster": sched.get("roster") or sched.get("sysids")}


def first_diff(x, y):
    for i, (p, q) in enumerate(zip(x, y)):
        if p != q:
            return i + 2, p.strip()[:160], q.strip()[:160]     # +2: 1-based and the dropped provenance line
    return min(len(x), len(y)) + 2, f"len {len(x)}", f"len {len(y)}"


rows = defaultdict(dict)
for c in (a.before, a.after):
    for p in sorted(glob.glob(str(HERE / "records_pair" / c / "*.json"))):
        key = Path(p).stem.replace("_pair", "")
        rows[key][c] = flight(c, p)

out = []
groups = defaultdict(list)
for key in sorted(rows, key=lambda k: (k.split("_s")[0], k.split("_")[4], int(k.rsplit("_s", 1)[1]))):
    b, f = rows[key].get(a.before), rows[key].get(a.after)
    if not b or not f:
        out.append(f"{key}: missing {'before' if not b else 'after'}")
        continue
    if "error" in b or "error" in f:
        out.append(f"{key}: ERROR {b.get('error')} | {f.get('error')}")
        continue
    for side in (b, f):                                   # the record's own numbers must match the raw logs
        rm = side["rec_metrics"]
        assert (rm["sites_found"], rm["in_deadline"], rm["min_sep_m"]) == (side["found"], side["in10"], side["minsep"]), key
        assert abs(rm["connectivity"] - side["conn"]) < 1e-9, key
    ident = b["h"] == f["h"]
    grp = key.rsplit("_s", 1)[0]
    groups[grp].append((b, f, ident))
    line = (f"| {key.rsplit('_s', 1)[1]} | {b['apron']} | {b['found']} → {f['found']} | {b['in10']} → {f['in10']} | "
            f"{b['conn']:.3f} → {f['conn']:.3f} | {b['minsep']} → {f['minsep']} | {b['hard']} → {f['hard']} | "
            f"{b['entries']} → {f['entries']} | {b['outer']} → {f['outer']} | {'yes' if ident else 'no'} |")
    out.append((grp, line))
    if not ident:
        de = first_diff(b["ev_lines"], f["ev_lines"]) if b["ev_lines"] != f["ev_lines"] else None
        dj = first_diff(b["jd_lines"], f["jd_lines"]) if b["jd_lines"] != f["jd_lines"] else None
        out.append((grp, f"<!-- {key} first diff: events {de} judge {dj} -->"))

md = [f"Twin, {a.before} → {a.after}, recomputed from each run's events.jsonl + judge.jsonl.", ""]
hdr = ("| seed | apron | sites found | inside 10 s | route to the mast | closest pair (m) | hard-constraint events | "
       "line take-offs | outer launches | event-identical |\n|---|---|---|---|---|---|---|---|---|---|")
cur = None
for o in out:
    if isinstance(o, str):
        md.append(o)
        continue
    grp, line = o
    if grp != cur:
        md += ["", f"**{grp}**", "", hdr]
        cur = grp
    md.append(line)
md += ["", "| set | flights | sites found / flight | Δ sites / flight | inside 10 s / flight | route to the mast | "
       "closest pair min (m) | hard-constraint events | event-identical |", "|---|---|---|---|---|---|---|---|---|"]
for grp, L in groups.items():
    n = len(L)
    sb, sf = sum(x[0]["found"] for x in L) / n, sum(x[1]["found"] for x in L) / n
    ib, if_ = sum(x[0]["in10"] for x in L) / n, sum(x[1]["in10"] for x in L) / n
    cb, cf = sum(x[0]["conn"] for x in L) / n, sum(x[1]["conn"] for x in L) / n
    md.append(f"| {grp} | {n} | {sb:.2f} → {sf:.2f} | {sf - sb:+.2f} | {ib:.2f} → {if_:.2f} | {cb:.3f} → {cf:.3f} | "
              f"{min(x[0]['minsep'] for x in L)} → {min(x[1]['minsep'] for x in L)} | "
              f"{sum(x[0]['hard'] for x in L)} → {sum(x[1]['hard'] for x in L)} | {sum(x[2] for x in L)}/{n} |")
text = "\n".join(md)
print(text)
if a.md:
    Path(a.md).write_text(text + "\n")
