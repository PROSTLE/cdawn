"""Tables for brief B13 (twin only), from the records alone.

    python summarise.py <records dir> [--frontier <frontier runs.jsonl> <frontier logs dir> <fence box json record>]

Per (mode, R_COMM, profile): flights, sites found (mean, min-max), reports inside 10 s (mean), route to the mast
(connectivity, mean), closest pair (min), longest sortie (max), fence margin (min), hard-constraint events (sum of
collisions, separation violations, geofence exits, flat batteries, sorties over T_MAX), and drones not home. The frontier
batch (cdawn.eval.batch) has no fence margin in its records: it is read from the kept logs' 1 s `state` snapshots
(airborne = z above 1 m) against the twin's fence box taken from a conveyor record (same world, R_SAFE and fleet)."""
import json, statistics as st, sys
from collections import defaultdict
from pathlib import Path

rows = defaultdict(list)
for p in sorted(Path(sys.argv[1]).glob("*.json")):
    r = json.loads(p.read_text())
    if "metrics" not in r:
        print("NO METRICS:", p.name, r.get("error", "")[-300:]); continue
    tag = r.get("overrides_extra") or {}
    rows[(r["mode"], r["R_COMM"], r["profile"], r["fleet"])].append(r["metrics"] | {"fence": r["metrics"].get("fence_margin_m")})

if "--frontier" in sys.argv:
    i = sys.argv.index("--frontier")
    runs, logs, fence_rec = Path(sys.argv[i + 1]), Path(sys.argv[i + 2]), json.loads(Path(sys.argv[i + 3]).read_text())
    fx0, fx1, fy0, fy1 = fence_rec["fence_box"]
    for line in runs.read_text().splitlines():
        r = json.loads(line)
        m = r["metrics"]
        d = logs / Path(r["run_dir"]).name
        margin = None
        ev = d / "events.jsonl"
        if ev.exists():
            margin = min((min(q["pos"][0] - fx0, fx1 - q["pos"][0], q["pos"][1] - fy0, fy1 - q["pos"][1])
                          for line2 in ev.open() if line2.startswith('{"t"') and '"ev": "state", "drones"' in line2
                          for q in json.loads(line2)["drones"].values() if q["pos"][2] > 1.0), default=None)
        rows[("frontier", r["job"]["params"]["R_COMM"], r["profile"], r["job"]["fleet"])].append(
            m | {"fence": None if margin is None else round(margin, 2)})


def f(v, n=2):
    return "—" if v is None else f"{v:.{n}f}"


print("| mode | R_COMM | profile | fleet | flights | sites found mean (min–max) | inside 10 s mean | route to the mast mean |"
      " closest pair min (m) | longest sortie max (s) | fence margin min (m) | hard-constraint events | runs not all home |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for k in sorted(rows):
    ms = rows[k]
    found = [m["sites_found"] for m in ms]
    hard = sum((m.get("collisions") or 0) + (m.get("separation_violations") or 0) + (m.get("geofence_exits") or 0)
               + (m.get("out_of_charge") or 0) + (m.get("sortie_overtime") or 0) for m in ms)
    seps = [m["min_sep_m"] for m in ms if m.get("min_sep_m") is not None]
    fences = [m["fence"] for m in ms if m.get("fence") is not None]
    print(f"| {k[0]} | {k[1]:g} | {k[2]} | {k[3]} | {len(ms)} | {st.mean(found):.2f} ({min(found)}–{max(found)}) | "
          f"{st.mean(m['in_deadline'] for m in ms):.2f} | {st.mean(m['connectivity'] for m in ms):.3f} | "
          f"{f(min(seps) if seps else None)} | {f(max(m['longest_sortie_s'] for m in ms), 1)} | "
          f"{f(min(fences) if fences else None)} | {hard} | {sum(1 for m in ms if not m.get('all_home'))} |")
