"""B05, 07 D175: B04's twin gate on the bridge recall and the taken land-out spots, read from the flights' own logs.

    python eval_results/b05_recall_20261119/analyse_gate.py <after dir> [<before dir>]

Each dir holds `fly_gate.py`'s `<profile>_s<seed>_r<rcomm>.json` and its `logs/`. Per flight (the gate the user chose,
option A, 2026-11-19): 0 hard-constraint events (collisions, separation violations, fence exits, flat batteries,
non-tolerated overtime sorties); every drone not lost to an injection home, or on the ground within 1.0 m of the
open-ground spot its own route named (07 D142, `conveyor_land_out` -> `conveyor_landed_out`); and, from the logs:
- landed-out drones closer than R_SAFE to one another on the ground (the twin's separation check skips drones on the
  ground, so a drone landing on another is no event there; in uavsim it lands on top of it);
- a spare's `bridge_recalled` against the GCS's `bridge_recalled_gcs` for the same entry (dropped, clear, spot);
- sweep turns heard late (07 D164).
Tolerated overtime sorties (already past the new limit at a drop) are listed, not failed, as in B04's final batch."""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
R_SAFE = 20.0


def events(run_dir: Path):
    f = run_dir / "events.jsonl"
    return [json.loads(x) for x in f.read_text().splitlines() if x.strip()] if f.exists() else None


def flight(jf: Path) -> dict:
    r = json.loads(jf.read_text())
    m = r["metrics"]
    rd = Path(r["run_dir"])
    if not rd.is_absolute():
        rd = jf.parent.parent.parent / rd if not (jf.parent / rd).exists() else jf.parent / rd
    if not rd.exists():
        rd = jf.parent / "logs" / Path(r["run_dir"]).name
    ev = events(rd)
    out = {"tag": jf.stem, "profile": r["profile"], "r_comm": r["r_comm"], "seed": r["seed"],
           "hard": [int(m.get(k) or 0) for k in HARD], "tolerated": int(m.get("sortie_overtime_tolerated") or 0),
           "min_sep": m.get("min_sep_m"), "longest": m.get("longest_sortie_s"), "fails": []}
    if any(out["hard"]):
        out["fails"].append(f"hard-constraint events {out['hard']}")
    if ev is None:
        out["fails"].append(f"no events.jsonl in {rd}")
        return out
    home = next((e.get("home") for e in ev if e.get("ev") == "mission_end"), None) or {}
    spot = {e["drone"]: tuple(e["spot"]) for e in ev if e.get("ev") == "conveyor_land_out"}
    down = {e["drone"]: tuple(e["xy"]) for e in ev if e.get("ev") == "conveyor_landed_out"}
    out_ok, not_home = [], []
    for n, h in home.items():
        if h:
            continue
        if n in spot and n in down and math.dist(spot[n], down[n]) <= 1.0:
            out_ok.append(n)
        else:
            not_home.append(n)
    out["home"] = sum(1 for h in home.values() if h)
    out["landed_out"] = len(out_ok)
    if not_home:
        out["fails"].append(f"not home and not at its spot: {not_home}")
    xs = list(down.items())
    close = [(a, b, round(math.dist(p, q), 1)) for i, (a, p) in enumerate(xs) for b, q in xs[i + 1:]
             if math.dist(p, q) < R_SAFE]
    out["shared_spots"] = close
    if close:
        out["fails"].append(f"landed out within R_SAFE of each other: {close}")
    agent = {e["entry"]: e for e in ev if e.get("ev") == "bridge_recalled"}
    gcs = {e["entry"]: e for e in ev if e.get("ev") == "bridge_recalled_gcs"}
    out["recalls"] = [{"entry": k, "clear": a.get("clear"), "dropped": a.get("dropped"), "spot": a.get("spot"),
                       "gcs": None if k not in gcs else [gcs[k].get(x) for x in ("dropped", "clear", "spot")]}
                      for k, a in sorted(agent.items())]
    for k in set(agent) | set(gcs):
        a, g = agent.get(k), gcs.get(k)
        if a is None or g is None or any(a.get(x) != g.get(x) for x in ("dropped", "clear", "spot")):
            out["fails"].append(f"bridge {k}: spare and GCS disagree ({a}, {g})")
        if a is not None and a.get("clear") is False:
            out["fails"].append(f"bridge {k}: no clear landing found (clear False)")
    late = [e for e in ev if e.get("ev") == "conveyor_turn_heard" and (e.get("late_s") or 0) > 0]
    out["late_turns"] = len(late)
    if late:
        out["fails"].append(f"{len(late)} sweep turns heard late")
    return out


def table(d: Path) -> tuple[list[dict], list[str]]:
    rows = [flight(f) for f in sorted(d.glob("*.json"))]
    g = defaultdict(list)
    for r in rows:
        g[(r["profile"], r["r_comm"])].append(r)
    lines = ["| profile | R_COMM | flights | hard (coll / sep / fence / flat / overtime) | tolerated overtime | "
             "closest pair m | longest sortie s | home | at its D142 spot | landed out < R_SAFE apart | "
             "recalls (clear / open ground / dropped) | late turns | gate |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for (p, rc), rs in sorted(g.items()):
        hard = [sum(r["hard"][i] for r in rs) for i in range(len(HARD))]
        rec = [x for r in rs for x in r.get("recalls", [])]
        lines.append(
            f"| `{p}` | {rc:g} | {len(rs)} | {' / '.join(map(str, hard))} | {sum(r['tolerated'] for r in rs)} | "
            f"{min(r['min_sep'] or 99 for r in rs):.2f} | {max(r['longest'] or 0 for r in rs):.1f} | "
            f"{sum(r.get('home', 0) for r in rs)} | {sum(r.get('landed_out', 0) for r in rs)} | "
            f"{sum(len(r.get('shared_spots', [])) for r in rs)} | "
            f"{len(rec)} ({sum(1 for x in rec if x['clear'])} / {sum(1 for x in rec if x['spot'])} / "
            f"{sum(1 for x in rec if x['dropped'])}) | {sum(r.get('late_turns', 0) for r in rs)} | "
            f"{'PASS' if not any(r['fails'] for r in rs) else 'FAIL'} |")
    fails = [f"{r['tag']}: {f}" for r in rows for f in r["fails"]]
    lines.append(f"\n{len(rows)} flights. Gate: " + ("PASS" if not fails else "FAIL") + "".join(f"\n- {f}" for f in fails))
    return rows, lines


if __name__ == "__main__":
    for i, d in enumerate(sys.argv[1:3]):
        print(("## After" if i == 0 else "## Before") + f" ({d})\n")
        rows, lines = table(Path(d))
        print("\n".join(lines) + "\n")
        print("Per flight with a recall or a land-out:")
        for r in rows:
            if r.get("recalls") or r.get("landed_out"):
                print(f"- {r['tag']}: home {r.get('home')}, at spot {r.get('landed_out')}, recalls {r.get('recalls')}")
        print()
