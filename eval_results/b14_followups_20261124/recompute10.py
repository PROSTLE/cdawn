"""B14 review: the twin table recomputed from the records and, where the raw logs are on disk, from events.jsonl and
judge.jsonl, with no project code (standard library only). Twin only.

    python3 recompute.py <records dir> [<repo root holding runs/>] ...

For each record: the metrics as written, then from the raw logs: sites found (first GCS report per marker_id within
MATCH_M of its site), reports inside 10 s (that report's image complete within the deadline), longest sortie and
sorties over t_max (judge.jsonl), drones lost. Prints per-cell means, per-seed values and any disagreement.
"""
import json, math, sys, statistics
from collections import defaultdict
from pathlib import Path

MATCH_M = 15.0          # loose match radius for the check; the metric's own radius is the scenario's scoring.match_r
DEADLINE_S = 10.0       # the report deadline (03 S#: reports inside 10 s); judged on the image's latency as metrics.py
import os; SEED_MAX = int(os.environ.get("SEED_MAX", "5"))


def raw(run_dir: Path):
    sites, reports, images, sorties = {}, {}, {}, []
    for line in open(run_dir / "judge.jsonl"):
        e = json.loads(line)
        if e["ev"] == "site_spawned":
            sites[e["marker_id"]] = e["xy"]
        elif e["ev"] == "sortie":
            sorties.append(e)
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
    longest = max((s["duration_s"] for s in sorties), default=0.0)
    over = sum(1 for s in sorties if s["duration_s"] > s["t_max_s"] + 1e-6 and not s.get("tolerated"))
    ends = defaultdict(int)
    for s in sorties:
        ends[s["end"]] += 1
    return dict(found=len(reports), inside=inside, longest=longest, over=over, ends=dict(ends))


def main():
    recs = Path(sys.argv[1])
    roots = [Path(a) for a in sys.argv[2:]] or [Path(".")]
    cells = defaultdict(list)
    for f in sorted(recs.glob("*.json")):
        r = json.loads(f.read_text())
        if "metrics" not in r:
            print(f.name, "NO METRICS", r.get("error", "")[:200]); continue
        m = r["metrics"]
        if r["seed"] > SEED_MAX:
            continue
        hard = (m["collisions"], m["separation_violations"], m["geofence_exits"], m["out_of_charge"], m["sortie_overtime"])
        row = dict(seed=r["seed"], found=m["sites_found"], inside=m["in_deadline"], conn=m["connectivity"],
                   sep=m["min_sep_m"], sortie=m["longest_sortie_s"], fence=m.get("fence_margin_m"), hard=hard,
                   code=r["provenance"]["code_version"])
        rd = next((root / r["run_dir"] for root in roots if (root / r["run_dir"] / "judge.jsonl").exists()), None)
        if rd is not None:
            x = raw(rd)
            row["raw"] = x
            if (x["found"], x["inside"]) != (row["found"], row["inside"]) or abs(x["longest"] - row["sortie"]) > 0.5 \
                    or x["over"] != hard[4]:
                print("DISAGREE", f.name, x, row)
        cells[(r["R_COMM"], r["profile"])].append(row)
    for (rc, prof), rows in sorted(cells.items()):
        rows.sort(key=lambda z: z["seed"])
        mean = lambda k: statistics.mean(z[k] for z in rows)
        n_raw = sum(1 for z in rows if "raw" in z)
        print(f"R_COMM {rc:g} {prof:8s} n={len(rows)} raw={n_raw} found {mean('found'):.2f} inside {mean('inside'):.2f} "
              f"conn {mean('conn'):.3f} minsep {min(z['sep'] for z in rows):.2f} sortie {max(z['sortie'] for z in rows):.1f} "
              f"fence {min(z['fence'] for z in rows if z['fence'] is not None):.2f} "
              f"hard {sum(sum(z['hard']) for z in rows)} codes {sorted(set(z['code'] for z in rows))}")
        print("    per seed found/inside:", " ".join(f"s{z['seed']} {z['found']}/{z['inside']}" for z in rows))


main()
