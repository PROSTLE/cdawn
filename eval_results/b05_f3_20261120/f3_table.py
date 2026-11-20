"""B05 review F3's twin gate table: the 20 drop cases of `fly_f3.py` on the code before F3 and after, side by side.

Per case: sites found of spawned (every site appears after the drop), hard-constraint events (collisions, separation
below R_SAFE, geofence exits, flat batteries, sortie overtime past the tolerated case of 07 D50), the tolerated overtime,
and whether every drone ended home or on its own land-out spot (the `home` map of `mission_end`; a drone not home
must have a `conveyor_landed_out` whose `xy` is within 1 m of the `spot` of its last `conveyor_land_out`). Then the mean
sites found by drop time and R_COMM, before and after, and the distinct markers the GCS had a report of by the
scenario's mission duration (2400 s; the successor flies past it, so some finds come later).

    python eval_results/b05_f3_20261120/f3_table.py <before tree>/runs/f3 <after tree>/runs/f3 > f3_table.md
"""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")


def log_dir(case: Path, d: dict) -> Path:
    """The case's log folder: `run_dir` is relative to the tree the case ran in (…/runs/f3/logs/<name>)."""
    return case.parent / "logs" / Path(d["run_dir"]).name


def ends(ev_path: Path) -> tuple[int, int, list[str]]:
    """(drones home, drones landed out on their own spot, drones neither) from one events log."""
    spot, landed, home = {}, {}, None
    with open(ev_path) as f:
        for line in f:
            if '"conveyor_land' not in line and '"mission_end"' not in line:
                continue
            e = json.loads(line)
            if e["ev"] == "conveyor_land_out":
                spot[e["drone"]] = e["spot"]
            elif e["ev"] == "conveyor_landed_out":
                landed[e["drone"]] = e["xy"]
            elif e["ev"] == "mission_end":
                home = e.get("home") or {}
    n_home = n_out = 0
    bad = []
    for dr, h in sorted((home or {}).items()):
        if h:
            n_home += 1
        elif dr in landed and dr in spot and math.dist(landed[dr], spot[dr]) <= 1.0:
            n_out += 1
        else:
            bad.append(dr)
    return n_home, n_out, bad


def reported_by(ev_path: Path, t_end: float) -> int:
    """Distinct markers the GCS has a report of by mission time `t_end` (the scenario's mission duration)."""
    seen = set()
    with open(ev_path) as f:
        for line in f:
            if '"gcs_report"' in line:
                e = json.loads(line)
                if e["t"] <= t_end and e.get("marker_id") is not None:
                    seen.add(e["marker_id"])
    return len(seen)


def load(run: Path) -> dict:
    out = {}
    for p in sorted(run.glob("*.json")):
        d = json.loads(p.read_text())
        h, o, bad = ends(log_dir(p, d) / "events.jsonl")
        by_end = reported_by(log_dir(p, d) / "events.jsonl", d["mission_duration_s"])
        m = d["metrics"]
        out[p.stem] = {"drop": d["profile"].removeprefix("f3drop"), "r": int(d["r_comm"]), "seed": d["seed"],
                       "found": d["sites_found"], "spawned": d["sites_spawned"], "in_deadline": d["in_deadline"],
                       "hard": {k: d[k] for k in HARD if d.get(k)},
                       "tolerated": m.get("sortie_overtime_tolerated", 0), "home": h, "out": o, "bad": bad,
                       "fleet": d["fleet"], "last_down": d["last_down_s"], "by_end": by_end}
    return out


def main() -> int:
    before, after = load(Path(sys.argv[1])), load(Path(sys.argv[2]))
    print("| case | found before | found after | in deadline b / a | hard before | hard after | tolerated overtime b / a "
          "| home + own spot after (fleet) | last landing b / a s | reported by mission end b / a |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for k in sorted(set(before) | set(after), key=lambda s: (s.split("_")[0], int(s.split("_r")[1]), s)):
        b, a = before.get(k), after.get(k)
        f = lambda x, key: "—" if x is None else x[key]  # noqa: E731
        hb = "—" if b is None else (b["hard"] or 0)
        ha = "—" if a is None else (a["hard"] or 0)
        ends_a = "—" if a is None else f"{a['home']} + {a['out']} ({a['fleet']})" + (f" **not: {a['bad']}**" if a["bad"] else "")
        print(f"| {k} | {f(b, 'found')} | {f(a, 'found')} | {f(b, 'in_deadline')} / {f(a, 'in_deadline')} | {hb} | {ha} "
              f"| {f(b, 'tolerated')} / {f(a, 'tolerated')} | {ends_a} | {f(b, 'last_down')} / {f(a, 'last_down')} | {f(b, 'by_end')} / {f(a, 'by_end')} |")
    print()
    print("| drop s | R_COMM | n before / after | mean found before | mean found after | gain "
          "| mean reported by mission end before / after |")
    print("|---|---|---|---|---|---|---|")
    groups = defaultdict(lambda: ([], []))
    ends_by = defaultdict(lambda: ([], []))
    for i, run in enumerate((before, after)):
        for c in run.values():
            for g in ((c["drop"], c["r"]), ("all", "all")):
                groups[g][i].append(c["found"])
                ends_by[g][i].append(c["by_end"])
    mean = lambda xs: sum(xs) / len(xs) if xs else float("nan")  # noqa: E731
    for (dr, r), (b, a) in sorted(groups.items(), key=lambda kv: (kv[0][0] == "all", str(kv[0]))):
        print(f"| {dr} | {r} | {len(b)} / {len(a)} | {mean(b):.2f} | {mean(a):.2f} | {mean(a) - mean(b):+.2f} "
              f"| {mean(ends_by[(dr, r)][0]):.2f} / {mean(ends_by[(dr, r)][1]):.2f} |")
    for name, run in (("before", before), ("after", after)):
        hard = sum(1 for c in run.values() if c["hard"])
        bad = sum(1 for c in run.values() if c["bad"])
        print(f"\n{name}: {len(run)} cases, {hard} with a hard-constraint event, {bad} with a drone neither home nor on its spot")
    return 0


if __name__ == "__main__":
    sys.exit(main())
