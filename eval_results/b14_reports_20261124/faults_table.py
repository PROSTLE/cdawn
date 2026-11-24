"""B14-3 task 2: the pivot line under the fault profiles, one row per (R_COMM, profile), against the undisturbed flights
of the same seeds. Standard library only (no project code). Twin only.

    python3 faults_table.py <fault records dir> <baseline records dir> [<baseline records dir> ...] --roots R [R ...]

Sites found and reports inside 10 s are recomputed from the raw events.jsonl / judge.jsonl (first GCS report per
marker_id within 15 m, its image inside 10 s: recompute10.py's rule) and checked against the record. Route to the mast
(`connectivity`), 07 D121's recovery (`conveyor_recovery_s`: seconds until every slot is held again; None = never
before the line's end), closest pair, longest sortie and the hard-constraint counts are the record's metrics.
"""
import json, math, sys, statistics
from collections import defaultdict
from pathlib import Path

MATCH_M, DEADLINE_S = 15.0, 10.0


def raw(run_dir: Path):
    sites, reports, images = {}, {}, {}
    for line in open(run_dir / "judge.jsonl"):
        e = json.loads(line)
        if e["ev"] == "site_spawned":
            sites[e["marker_id"]] = e["xy"]
    for line in open(run_dir / "events.jsonl"):
        if '"gcs_report"' not in line and '"gcs_image_complete"' not in line:
            continue
        e = json.loads(line)
        if e["ev"] == "gcs_report":
            m = e.get("marker_id")
            if m in sites and m not in reports and math.dist(sites[m], e["xy"]) <= MATCH_M:
                reports[m] = e
        elif e["ev"] == "gcs_image_complete":
            images.setdefault(e["key"], e["latency_s"])
    inside = sum(1 for r in reports.values() if images.get(r["key"]) is not None and images[r["key"]] <= DEADLINE_S)
    return len(reports), inside


def load(d: Path, roots):
    out = {}
    for f in sorted(d.glob("*.json")):
        r = json.loads(f.read_text())
        if "metrics" not in r:
            print("NO METRICS", f.name, (r.get("error") or "")[-300:])
            continue
        m = r["metrics"]
        rd = next((root / r["run_dir"] for root in roots if (root / r["run_dir"] / "judge.jsonl").exists()), None)
        found, inside = (m["sites_found"], m["in_deadline"])
        if rd is not None:
            x = raw(rd)
            if x != (found, inside):
                print("DISAGREE", f.name, x, (found, inside))
            found, inside = x
        hard = sum(m[k] for k in ("collisions", "separation_violations", "geofence_exits", "out_of_charge",
                                   "sortie_overtime"))
        out[(r["R_COMM"], r["profile"], r["seed"])] = dict(
            found=found, inside=inside, conn=m["connectivity"], rec=m.get("conveyor_recovery_s"),
            sep=m["min_sep_m"], sortie=m["longest_sortie_s"], hard=hard, raw=rd is not None,
            code=r["provenance"]["code_version"], losses=m.get("conveyor_losses"), home=m.get("all_home"))
    return out


def fmt_rec(recs):
    flat = [x for rs in recs for x in (rs or [])]
    if not flat:
        return "no loss"
    never = sum(1 for x in flat if x is None)
    vals = sorted(x for x in flat if x is not None)
    s = f"{len(vals)} of {len(flat)} recovered"
    if vals:
        s += f" ({vals[0]:.0f}–{vals[-1]:.0f} s, median {statistics.median(vals):.0f})"
    if never:
        s += f", {never} never"
    return s


def main():
    args = sys.argv[1:]
    k = args.index("--roots")
    dirs, roots = [Path(a) for a in args[:k]], [Path(a) for a in args[k + 1:]]
    faults = load(dirs[0], roots)
    base = {}
    for d in dirs[1:]:
        for key, v in load(d, roots).items():
            base.setdefault(key, v)
    cells = defaultdict(list)
    for (rc, prof, seed), v in faults.items():
        cells[(rc, prof)].append((seed, v))
    print("| R_COMM | profile | seeds | sites found (base) | inside 10 s (base) | route to the mast (base) | "
          "07 D121 recovery per loss | closest pair (m) | longest sortie (s) | hard-constraint events | all home | raw logs |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for (rc, prof) in sorted(cells):
        rows = sorted(cells[(rc, prof)])
        seeds = [s for s, _ in rows]
        b = [base.get((rc, "baseline", s)) for s in seeds]
        mean = lambda xs, key: statistics.mean(x[key] for x in xs)
        vs = [v for _, v in rows]
        bb = [x for x in b if x is not None]
        bs = lambda key, f: f"{mean(bb, key):{f}}" if len(bb) == len(vs) else "n/a"
        print(f"| {rc:g} | {prof} | {seeds[0]}–{seeds[-1]} | {mean(vs, 'found'):.2f} ({bs('found', '.2f')}) | "
              f"{mean(vs, 'inside'):.2f} ({bs('inside', '.2f')}) | {mean(vs, 'conn'):.3f} ({bs('conn', '.3f')}) | "
              f"{fmt_rec([v['rec'] for v in vs])} | {min(v['sep'] for v in vs):.2f} | "
              f"{max(v['sortie'] for v in vs):.1f} | {sum(v['hard'] for v in vs)} | "
              f"{sum(1 for v in vs if v['home'])}/{len(vs)} | {sum(v['raw'] for v in vs)}/{len(vs)} |")
        print(f"|  |  | per seed found/inside (base) | " + " ".join(
            f"s{s} {v['found']}/{v['inside']} ({'-' if bq is None else str(bq['found']) + '/' + str(bq['inside'])})"
            for (s, v), bq in zip(rows, b)) + " | | | | | | | |")
    codes = sorted({v["code"] for v in faults.values()})
    print(f"\nfault flights' code: {codes}; baseline codes: {sorted({v['code'] for v in base.values()})}")


main()
