"""B14-3 diagnosis: for every site found in a twin flight, who detected it first-reported, where, and why the report was
late. Standard library only (no project code); reads the raw events.jsonl / judge.jsonl. Twin only.

    python3 diagnose.py <records dir> [<root holding runs/> ...] [--glob PATTERN] [--rows]

For each record: the first GCS report per marker_id (as recompute10.py and metrics.py), its detection (the report's
key), the detecting drone's role at that time (line: last `conveyor_entry`; outer search: last `excursion_launch`;
none known: `?`), whether the detecting drone was in the GCS's `connected` set (topology event at that second), the
first second after detection when it was, and the report's image latency. Late reports (> 10 s) are classed:

  outer_no_route : an outer-search drone with no route to the GCS at detection
  line_no_route  : a line drone with no route to the GCS at detection
  routed_slow    : a route at detection, image still late (queue, bit errors)
  other          : anything else

Also prints, for every outer-search detection that was late, the piece's planned report time (`excursion_ordered`
"report.t") and how long after the detection the drone first had a route.
"""
import json, math, sys, statistics
from collections import defaultdict, Counter
from pathlib import Path

DEADLINE_S, MATCH_M = 10.0, 15.0


def flight(run_dir: Path):
    sites = {}
    for line in open(run_dir / "judge.jsonl"):
        e = json.loads(line)
        if e["ev"] == "site_spawned":
            sites[e["marker_id"]] = e
        elif e["ev"] == "site_layout":
            sites.setdefault(e["marker_id"], e)
    role = defaultdict(list)          # drone -> [(t, role, ident)]
    conn = {}                         # int second -> set of connected drones
    dets, reports, images, orders = {}, {}, {}, defaultdict(list)
    lost = set()
    for line in open(run_dir / "events.jsonl"):
        e = json.loads(line)
        ev = e.get("ev")
        if ev == "topology":
            conn[int(round(e["t"]))] = set(e["connected"])
        elif ev == "conveyor_entry":
            role[e["drone"]].append((e["t"], "line", e["entry"]))
        elif ev == "excursion_launch":
            role[e["drone"]].append((e["t"], "outer", e["part"]))
        elif ev == "excursion_ordered":
            orders[(e["drone"], e["part"])].append(e)
        elif ev == "detection":
            dets[e["key"]] = e
        elif ev == "gcs_report":
            m = e.get("marker_id")
            if m in sites and m not in reports and math.dist(sites[m]["xy"], e["xy"]) <= MATCH_M:
                reports[m] = e
        elif ev == "gcs_image_complete":
            images.setdefault(e["key"], e["latency_s"])
        elif ev == "switched_off":
            lost.add(e.get("drone"))
    rows = []
    for m, r in sorted(reports.items()):
        d = dets.get(r["key"], {})
        drone, td = r["drone"], r["t_detect"]
        rl = [x for x in role[drone] if x[0] <= td + 1e-6]
        kind, ident = (rl[-1][1], rl[-1][2]) if rl else ("?", None)
        sec = int(math.floor(td))
        c0 = drone in conn.get(sec, set()) or drone in conn.get(sec + 1, set())
        first = next((s for s in range(sec, sec + 3000) if drone in conn.get(s, set())), None)
        lat = images.get(r["key"])
        late = lat is None or lat > DEADLINE_S
        if not late:
            why = "inside"
        elif not c0 and kind == "outer":
            why = "outer_no_route"
        elif not c0 and kind == "line":
            why = "line_no_route"
        elif c0:
            why = "routed_slow"
        else:
            why = "other"
        plan_t = None
        if kind == "outer":
            o = orders.get((drone, ident))
            if o:
                plan_t = o[-1].get("report", {}).get("t")
        s = sites[m]
        rows.append(dict(marker=m, drone=drone, kind=kind, ident=ident, t_detect=td, appear=s.get("appear_s"),
                         xy=d.get("xy", r["xy"]), r_gcs=None, lat=lat, why=why, first_route=first,
                         wait=None if first is None else first - td, plan_report_t=plan_t))
    n_sites = len(sites)
    return rows, n_sites


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    pat = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--glob=")), "*.json")
    show_rows = "--rows" in sys.argv
    recs, roots = Path(args[0]), [Path(a) for a in args[1:]] or [Path(".")]
    cells = defaultdict(lambda: Counter())
    waits = defaultdict(list)
    lat_outer = defaultdict(list)
    seen = defaultdict(int)
    for f in sorted(recs.glob(pat)):
        r = json.loads(f.read_text())
        if "metrics" not in r:
            continue
        rd = next((root / r["run_dir"] for root in roots if (root / r["run_dir"] / "events.jsonl").exists()), None)
        if rd is None:
            print("no raw logs for", f.name)
            continue
        rows, n = flight(rd)
        cell = (r["R_COMM"], r["profile"])
        seen[cell] += 1
        for x in rows:
            cells[cell][x["why"]] += 1
            cells[cell]["found_" + x["kind"]] += 1
            cells[cell]["found"] += 1
            if x["why"] != "inside":
                if x["wait"] is not None:
                    waits[(cell, x["why"])].append(x["wait"])
                if x["kind"] == "outer":
                    lat_outer[cell].append(x["lat"] if x["lat"] is not None else float("nan"))
            if show_rows:
                print(f"  {f.stem:28s} m{x['marker']} {x['drone']:7s} {x['kind']:5s} {str(x['ident']):6s} "
                      f"det {x['t_detect']:7.1f} appear {x['appear']} xy ({x['xy'][0]:7.1f},{x['xy'][1]:7.1f}) "
                      f"lat {x['lat'] if x['lat'] is None else round(x['lat'], 1)} {x['why']:15s} "
                      f"route after {x['wait']} plan_report {x['plan_report_t']}")
    print("\nper cell, sums over flights (twin):")
    for cell in sorted(cells):
        c, k = cells[cell], seen[cell]
        print(f"R_COMM {cell[0]:g} {cell[1]:8s} flights {k}: found {c['found']} ({c['found']/k:.2f}/flight; line "
              f"{c['found_line']}, outer {c['found_outer']}, ? {c['found_?']}); inside {c['inside']} "
              f"({c['inside']/k:.2f}); late: outer_no_route {c['outer_no_route']}, line_no_route {c['line_no_route']}, "
              f"routed_slow {c['routed_slow']}, other {c['other']}")
        for why in ("outer_no_route", "line_no_route", "routed_slow"):
            w = waits.get((cell, why))
            if w:
                print(f"    {why}: wait for a route median {statistics.median(w):.0f} s, min {min(w):.0f}, max {max(w):.0f}")


main()
