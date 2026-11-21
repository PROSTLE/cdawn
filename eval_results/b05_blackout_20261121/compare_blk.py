"""Tables for B05's blackout set (`fly_blackout.py`): per tree, totals over the 20 flights, and per flight.
Counts from each flight's `events.jsonl`: turns missed (`conveyor_turn_missed`), missed entries refilled (an entry
missed and later in a `bridge_taken`, by its owner, a rejoin, or by a spare), rejoins taken; the time the airborne fleet
is fully connected again after the radio returns (first `topology` at or after the last `ber 0` with every airborne
drone connected, as `../blackout_20261121/replay.py`); metrics from the driver's json (cdawn.eval.metrics).

    python eval_results/b05_blackout_20261121/compare_blk.py before=<dir> after=<dir>
"""
import json
import sys
from pathlib import Path

HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")


def flight(d: Path) -> dict | None:
    js = list(d.glob("*.json"))
    runs = list((d / "logs").glob("*/events.jsonl"))
    if not js or not runs:
        return None
    res = json.loads(js[0].read_text())
    m = res.get("metrics", res)
    ev = [json.loads(x) for x in open(runs[0])]
    back = max((e["t"] for e in ev if e["ev"] == "disturbance" and "ber" in json.dumps(e)
                and float(e.get("value", e.get("params", {}).get("value", 1)) or 0) == 0.0), default=None)
    if back is None:
        back = max((e["t"] for e in ev if e["ev"] == "disturbance"), default=0.0)
    missed = {e["entry"] for e in ev if e["ev"] == "conveyor_turn_missed"}
    taken = [e for e in ev if e["ev"] == "bridge_taken"]
    refilled = missed & {e["entry"] for e in taken}
    whole = next((e["t"] for e in ev if e["ev"] == "topology" and e["t"] >= back and isinstance(e.get("airborne"), list)
                  and set(e["airborne"]) <= set(e.get("connected") or [])), None)
    return {"missed": len(missed), "refilled": len(refilled), "rejoins": sum(1 for e in taken if e.get("rejoin")),
            "bridges": len(taken), "back": back, "whole_after_s": None if whole is None else round(whole - back, 1),
            "sites": m.get("sites_found"), "in10": m.get("in_deadline"), "p95": m.get("detect_to_gcs_p95_s"),
            "conn": m.get("connectivity"), "outage": m.get("longest_outage_s"), "min_sep": m.get("min_sep_m"),
            "sortie": m.get("longest_sortie_s"), "hard": sum(int(m.get(k) or 0) for k in HARD)}


def main() -> None:
    trees = dict(a.split("=", 1) for a in sys.argv[1:])
    data = {}
    for name, root in trees.items():
        data[name] = {d.name: f for d in sorted(Path(root).iterdir()) if d.is_dir() and (f := flight(d))}
    keys = sorted(set().union(*[set(v) for v in data.values()]))
    print("| tree | flights | turns missed | missed entries refilled | rejoins taken | bridges taken | sites | reports in 10 s "
          "| p95 detect->GCS, mean s | connectivity, mean | longest outage, mean s | fully connected again after radio back, mean s (never) "
          "| hard-constraint events | closest pair m | longest sortie s |")
    print("|" + "---|" * 15)
    for name, fl in data.items():
        v = list(fl.values())
        n = len(v)
        mean = lambda k: sum(float(x[k] or 0) for x in v) / max(n, 1)   # noqa: E731
        wh = [x["whole_after_s"] for x in v if x["whole_after_s"] is not None]
        print(f"| {name} | {n} | {sum(x['missed'] for x in v)} | {sum(x['refilled'] for x in v)} | {sum(x['rejoins'] for x in v)} "
              f"| {sum(x['bridges'] for x in v)} | {sum(x['sites'] or 0 for x in v)} | {sum(x['in10'] or 0 for x in v)} "
              f"| {mean('p95'):.1f} | {mean('conn'):.4f} | {mean('outage'):.1f} "
              f"| {sum(wh) / max(len(wh), 1):.1f} ({n - len(wh)}) | {sum(x['hard'] for x in v)} "
              f"| {min(float(x['min_sep'] or 1e9) for x in v):.2f} | {max(float(x['sortie'] or 0) for x in v):.1f} |")
    print()
    print("| flight | " + " | ".join(f"{t}: missed/refilled/rejoins, in10, p95, conn, whole-after, hard, min sep" for t in data) + " |")
    print("|---|" + "---|" * len(data))
    for k in keys:
        cells = []
        for t in data:
            x = data[t].get(k)
            cells.append("—" if x is None else f"{x['missed']}/{x['refilled']}/{x['rejoins']}, {x['in10']}, {x['p95']}, "
                         f"{float(x['conn'] or 0):.3f}, {x['whole_after_s']}, {x['hard']}, {x['min_sep']}")
        print(f"| {k} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
