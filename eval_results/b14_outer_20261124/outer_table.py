"""Gate table for the outer-search rendezvous (07 D229), twin only, from the records and their raw logs (standard library).

    python outer_table.py <label>=<records dir>@<repo root holding runs/> [...]

Per (label, R_COMM, profile): flights; sites found and reports inside 10 s (means, as summarise.py); route to the mast
(connectivity, mean); late reports (first GCS report per marker, image latency > 10 s or never, as diagnose.py) per
flight and their median wait (detection -> image at the GCS; a report never completed counts as the mission's end);
rendezvous flown per flight (`excursion_taken` events' `rendezvous`); the closest airborne outer-search / line pair in
the 1 s state snapshots (role: the drone's last `excursion_launch` or `conveyor_entry`); hard-constraint events (sum).
Then, per label after the first, paired by (R_COMM, profile, seed) against the first: change in sites and inside 10 s."""
import json, math, statistics as st, sys
from collections import defaultdict
from pathlib import Path

DEADLINE_S, MATCH_M = 10.0, 15.0


def flight(rd: Path, t_end: float):
    sites, reports, images, dets = {}, {}, {}, {}
    for line in open(rd / "judge.jsonl"):
        e = json.loads(line)
        if e["ev"] in ("site_spawned", "site_layout"):
            sites.setdefault(e["marker_id"], e)
    role, rv, close = {}, 0, math.inf
    for line in open(rd / "events.jsonl"):
        e = json.loads(line)
        ev = e.get("ev")
        if ev == "conveyor_entry":
            role[e["drone"]] = "line"
        elif ev == "excursion_launch":
            role[e["drone"]] = "outer"
        elif ev == "excursion_taken":
            rv += len(e.get("rendezvous", []))
        elif ev == "gcs_report":
            m = e.get("marker_id")
            if m in sites and m not in reports and math.dist(sites[m]["xy"], e["xy"]) <= MATCH_M:
                reports[m] = e
        elif ev == "gcs_image_complete":
            images.setdefault(e["key"], e["latency_s"])
        elif ev == "state" and "drones" in e:
            air = [(n, d["pos"]) for n, d in e["drones"].items() if d["pos"][2] > 1.0 and n in role]
            outs = [p for n, p in air if role[n] == "outer"]
            lines = [p for n, p in air if role[n] == "line"]
            for p in outs:
                for q in lines:
                    close = min(close, math.dist(p, q))
    waits = []
    for m, r in reports.items():
        lat = images.get(r["key"])
        if lat is None:
            waits.append(t_end - r["t_detect"])
        elif lat > DEADLINE_S:
            waits.append(lat)
    return waits, rv, close


def main():
    cells = defaultdict(lambda: defaultdict(list))
    per_seed = defaultdict(dict)
    labels = []
    for arg in sys.argv[1:]:
        label, rest = arg.split("=", 1)
        recs, root = rest.split("@")
        labels.append(label)
        for f in sorted(Path(recs).glob("*.json")):
            r = json.loads(f.read_text())
            if "metrics" not in r:
                print("NO METRICS", f)
                continue
            m = r["metrics"]
            rd = Path(root) / r["run_dir"]
            waits, rv, close = flight(rd, 2400.0) if (rd / "events.jsonl").exists() else ([], None, None)
            k = (label, r["R_COMM"], r["profile"])
            c = cells[k]
            c["found"].append(m["sites_found"]); c["in10"].append(m["in_deadline"]); c["conn"].append(m["connectivity"])
            c["late"].append(len(waits)); c["waits"].extend(waits); c["rv"].append(rv); c["close"].append(close)
            c["minsep"].append(m.get("min_sep_m"))
            c["hard"].append(sum((m.get(x) or 0) for x in ("collisions", "separation_violations", "geofence_exits",
                                                          "out_of_charge", "sortie_overtime")))
            per_seed[(r["R_COMM"], r["profile"], r["seed"])][label] = (m["sites_found"], m["in_deadline"])
    print("| plan | R_COMM | profile | flights | sites found | inside 10 s | route to the mast | late reports | median late wait (s) | rendezvous / flight | closest outer-line pair (m, 1 s) | closest pair (m) | hard-constraint events |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for k in sorted(cells, key=lambda k: (k[1], k[2], labels.index(k[0]))):
        c = cells[k]
        n = len(c["found"])
        w = c["waits"]
        cl = [x for x in c["close"] if x is not None]
        rvs = [x for x in c["rv"] if x is not None]
        print(f"| {k[0]} | {k[1]:g} | {k[2]} | {n} | {st.mean(c['found']):.2f} | {st.mean(c['in10']):.2f} | "
              f"{st.mean(c['conn']):.3f} | {st.mean(c['late']):.2f} | {st.median(w) if w else float('nan'):.0f} | "
              f"{(st.mean(rvs) if rvs else float('nan')):.1f} | {min(cl) if cl else float('nan'):.1f} | "
              f"{min(x for x in c['minsep'] if x is not None):.2f} | {sum(c['hard'])} |")
    for lab in labels[1:]:
        diffs = defaultdict(list)
        for (rc, prof, seed), d in per_seed.items():
            if labels[0] in d and lab in d:
                diffs[(rc, prof)].append((d[lab][0] - d[labels[0]][0], d[lab][1] - d[labels[0]][1]))
        for k in sorted(diffs):
            v = diffs[k]
            print(f"paired {lab} - {labels[0]} R_COMM {k[0]:g} {k[1]}: n {len(v)}, sites {st.mean(x[0] for x in v):+.2f} "
                  f"(worse on {sum(1 for x in v if x[0] < 0)}), inside 10 s {st.mean(x[1] for x in v):+.2f} "
                  f"(worse on {sum(1 for x in v if x[1] < 0)})")


main()
