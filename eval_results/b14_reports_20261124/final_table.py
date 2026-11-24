"""B14-3 task 3: the 20-seed twin table, the pivot line against main's band, paired by seed. Standard library only.

    python3 final_table.py --a DIR[,DIR...] --b DIR[,DIR...] --roots R[,R...] [--profiles baseline,fail1]

Each side is a list of record directories; a (R_COMM, profile, seed) record is taken from the first directory that has
it (so a newer directory listed first wins). Sites found and reports inside 10 s are recomputed from the raw
events.jsonl / judge.jsonl where they are on disk (recompute10.py's rule: first GCS report per marker_id within 15 m,
its image inside 10 s) and checked against the record; route to the mast, closest pair, longest sortie and the
hard-constraint counts are the record's metrics. Twin only.
"""
import json, math, statistics, sys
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
    return len(reports), sum(1 for r in reports.values() if images.get(r["key"]) is not None
                             and images[r["key"]] <= DEADLINE_S)


def side(dirs, roots, profiles):
    out, n_raw, bad = {}, 0, 0
    for d in dirs:
        for f in sorted(Path(d).glob("*.json")):
            r = json.loads(f.read_text())
            key = (r["R_COMM"], r["profile"], r["seed"])
            if key in out or r["profile"] not in profiles or "metrics" not in r or r.get("overrides_extra"):
                continue
            m = r["metrics"]
            found, inside = m["sites_found"], m["in_deadline"]
            rd = next((Path(root) / r["run_dir"] for root in roots
                       if (Path(root) / r["run_dir"] / "judge.jsonl").exists()), None)
            if rd is not None:
                n_raw += 1
                x = raw(rd)
                if x != (found, inside):
                    bad += 1
                    print("DISAGREE", f, x, (found, inside))
                found, inside = x
            hard = sum(m[k] for k in ("collisions", "separation_violations", "geofence_exits", "out_of_charge",
                                       "sortie_overtime"))
            out[key] = dict(found=found, inside=inside, conn=m["connectivity"], sep=m["min_sep_m"],
                            sortie=m["longest_sortie_s"], hard=hard, code=r["provenance"]["code_version"])
    return out, n_raw, bad


def main():
    a = dict(zip(sys.argv[1::2], sys.argv[2::2]))
    profiles = a.get("--profiles", "baseline,fail1").split(",")
    roots = a["--roots"].split(",")
    A, na, ba = side(a["--a"].split(","), roots, profiles)
    B, nb, bb = side(a["--b"].split(","), roots, profiles)
    print(f"pivot records {len(A)} ({na} from raw logs, {ba} disagree); band records {len(B)} ({nb} raw, {bb} disagree)")
    print("| R_COMM | profile | seeds (pairs) | sites found: band → pivot | paired Δ (worse on) | inside 10 s: band → pivot "
          "| paired Δ (worse on) | route to the mast: band → pivot | closest pair (m) band / pivot | longest sortie (s) "
          "| hard-constraint events band / pivot |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for rc in (50.0, 100.0):
        for prof in profiles:
            seeds = sorted(s for (r, p, s) in A if r == rc and p == prof and (r, p, s) in B)
            if not seeds:
                continue
            pa = [A[(rc, prof, s)] for s in seeds]
            pb = [B[(rc, prof, s)] for s in seeds]
            mean = lambda xs, k: statistics.mean(x[k] for x in xs)
            d_f = [x["found"] - y["found"] for x, y in zip(pa, pb)]
            d_i = [x["inside"] - y["inside"] for x, y in zip(pa, pb)]
            print(f"| {rc:g} | {prof} | {seeds[0]}–{seeds[-1]} ({len(seeds)}) | {mean(pb, 'found'):.2f} → "
                  f"**{mean(pa, 'found'):.2f}** | {statistics.mean(d_f):+.2f} (worse on {sum(1 for d in d_f if d < 0)}) | "
                  f"{mean(pb, 'inside'):.2f} → **{mean(pa, 'inside'):.2f}** | {statistics.mean(d_i):+.2f} "
                  f"(worse on {sum(1 for d in d_i if d < 0)}) | {mean(pb, 'conn'):.3f} → {mean(pa, 'conn'):.3f} | "
                  f"{min(x['sep'] for x in pb):.2f} / {min(x['sep'] for x in pa):.2f} | "
                  f"{max(x['sortie'] for x in pb):.1f} / {max(x['sortie'] for x in pa):.1f} | "
                  f"{sum(x['hard'] for x in pb)} / {sum(x['hard'] for x in pa)} |")
    print("\npivot codes:", sorted({v["code"] for v in A.values()}), " band codes:", sorted({v["code"] for v in B.values()}))


main()
