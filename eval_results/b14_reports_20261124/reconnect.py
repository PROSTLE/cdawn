"""B14-3: after each injected loss, how long until every drone on the line has a route to the GCS again. Standard
library only; reads events.jsonl (`disturbance`, `conveyor_schedule`, per-second `state` snapshots). Twin only.

    python3 reconnect.py <records dir> [<root holding runs/> ...] [--glob=PATTERN]

On the line = state WORKING (a slot of the schedule) or BRIDGE (a spare over a hole or on a taken-over entry, B14-3).
Reconnected = the first second s >= the loss from which, for one step period (`conveyor_schedule.period_s`), every
drone on the line is `connected`. "never" if that does not happen before the last on-line second. 07 D121's recovery
(`conveyor_recovery_s`, metrics.py) asks instead that every slot is held by a WORKING drone, so a spare flying a
taken-over entry (state BRIDGE) does not count there.
"""
import json, sys, statistics
from collections import defaultdict
from pathlib import Path


def flight(E: Path):
    losses, period, rows = [], None, []
    for line in open(E):
        if '"ev": "disturbance"' in line:
            e = json.loads(line)
            if e.get("kind") == "uav_failure":
                losses.append(e["t"])
        elif '"ev": "conveyor_schedule"' in line and period is None:
            period = json.loads(line)["period_s"]
        elif '"ev": "state", "drones"' in line:
            e = json.loads(line)
            on = [d for d in e["drones"].values() if d.get("state") in ("WORKING", "BRIDGE")]
            rows.append((e["t"], bool(on) and all(d.get("connected") for d in on), bool(on)))
    out = []
    last_on = max((t for t, _, on in rows if on), default=0.0)
    for tf in losses:
        res = None
        run_start = None
        for t, ok, _on in rows:
            if t < tf:
                continue
            if ok:
                run_start = t if run_start is None else run_start
                if t - run_start >= period:
                    res = round(run_start - tf, 1)
                    break
            else:
                run_start = None
            if t > last_on:
                break
        out.append(res)
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    pat = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--glob=")), "*.json")
    recs, roots = Path(args[0]), [Path(a) for a in args[1:]] or [Path(".")]
    cells = defaultdict(list)
    for f in sorted(recs.glob(pat)):
        r = json.loads(f.read_text())
        if "metrics" not in r:
            continue
        E = next((root / r["run_dir"] / "events.jsonl" for root in roots
                  if (root / r["run_dir"] / "events.jsonl").exists()), None)
        if E is None:
            print("no raw logs for", f.name)
            continue
        res = flight(E)
        cells[(r["R_COMM"], r["profile"])].append((r["seed"], res, r["metrics"].get("conveyor_recovery_s")))
    print("| R_COMM | profile | losses | line reconnected (radio) | per seed: reconnect s / 07 D121 s |")
    print("|---|---|---|---|---|")
    for (rc, prof), rows in sorted(cells.items()):
        flat = [x for _, res, _ in rows for x in res]
        if not flat:
            continue
        vals = sorted(x for x in flat if x is not None)
        never = sum(1 for x in flat if x is None)
        s = f"{len(vals)} of {len(flat)}" + (f" ({vals[0]:.0f}–{vals[-1]:.0f} s, median {statistics.median(vals):.0f})"
                                             if vals else "") + (f", {never} never" if never else "")
        per = " ".join(f"s{sd} {'/'.join('never' if x is None else f'{x:.0f}' for x in res)} / "
                       f"{'/'.join('never' if y is None else f'{y:.0f}' for y in (d121 or []))}"
                       for sd, res, d121 in sorted(rows))
        print(f"| {rc:g} | {prof} | {len(flat)} | {s} | {per} |")


main()
