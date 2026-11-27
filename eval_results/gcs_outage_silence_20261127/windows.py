"""07 D246, twin only: from a twin run's raw `events.jsonl`, (1) the route to the mast per window (airborne drone-seconds
with a route over airborne drone-seconds, from the `topology` samples: before 600 s, the outage 600-690 s, after it), and
(2) the outer-search orders (`excursion_ordered`) and the GCS's reports (`gcs_report`). Usage:
python windows.py <events.jsonl> [<events.jsonl> ...]"""
from __future__ import annotations

import json
import sys

T0, T1 = 600.0, 690.0


def main(path: str) -> None:
    ev = [json.loads(line) for line in open(path, encoding="utf-8")]
    topo = [e for e in ev if e.get("ev") == "topology"]
    acc: dict[str, list[float]] = {}
    for a, b in zip(topo, topo[1:]):
        dt = b["t"] - a["t"]
        w = "before 600 s" if a["t"] < T0 else ("600-690 s" if a["t"] < T1 else "after 690 s")
        c = acc.setdefault(w, [0.0, 0.0])
        air = set(a["airborne"])
        c[0] += dt * len(air)
        c[1] += dt * len(air & set(a["connected"]))
    print(path)
    for w, (air, conn) in acc.items():
        print(f"  route to the mast {w}: {conn / air:.4f} over {air:.0f} airborne drone-s")
    for e in ev:
        if e.get("ev") == "excursion_ordered" and e["t"] > 500.0:
            print(f"  {e['t']:8.1f} excursion_ordered {e['drone']} part {e['part']} t0 {e['t0']}")
    for e in ev:
        if e.get("ev") == "gcs_report":
            print(f"  {e['t']:8.1f} gcs_report marker {e['marker_id']} by {e['drone']}")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        main(p)
