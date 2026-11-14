"""Compare batch results (cdawn.eval.batch runs.jsonl) side by side, grouped by world, R_COMM and profile.

    python tools/compare_batches.py A=eval_results/<a>/runs.jsonl B=eval_results/<b>/runs.jsonl [...] [--by-world]

Every cell is computed from the run records; nothing is typed in. Seeds must match between batches for
a paired comparison; the tool prints the seed list of each group and flags groups whose seeds differ.
`--by-world` collapses profiles into one row per world and R_COMM (the 08 §1 status table).
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

SAFETY = ("separation_violations", "collisions", "out_of_charge", "geofence_exits")


def load(path: str) -> list[dict]:
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            m = r["metrics"]
            rows.append({"world": r["job"]["scenario"], "rcomm": (r["job"].get("params") or {}).get("R_COMM"),
                         "profile": r["profile"], "seed": r["job"]["seed"], **m})
    return rows


def group(rows: list[dict], by_world: bool) -> dict[tuple, list[dict]]:
    g = defaultdict(list)
    for r in rows:
        g[(r["world"], r["rcomm"], "all" if by_world else r["profile"])].append(r)
    return g


def cell(rs: list[dict]) -> dict:
    n = len(rs)
    mean = lambda k: sum(r[k] or 0 for r in rs) / n  # noqa: E731
    seps = [r["min_sep_m"] for r in rs if r.get("min_sep_m") is not None]
    return {"n": n, "found": f'{mean("sites_found"):.1f}/{mean("sites_spawned"):.1f}', "in10": f'{mean("in_deadline"):.1f}',
            "score": f'{mean("priority_score"):.3f}', "minsep": f"{min(seps):.1f}" if seps else "–",
            "bad": "/".join(str(sum(r[k] or 0 for r in rs)) for k in SAFETY),
            "runs_bad": sum(1 for r in rs if any(r[k] for k in SAFETY)), "seeds": sorted(r["seed"] for r in rs)}


def main(argv: list[str]) -> int:
    by_world = "--by-world" in argv
    batches = [(a.split("=", 1)[0], load(a.split("=", 1)[1])) for a in argv if "=" in a]
    grouped = [(name, group(rows, by_world)) for name, rows in batches]
    keys = sorted({k for _, g in grouped for k in g}, key=lambda k: (k[0], k[1] or 0, k[2]))
    print("Safety column = separation violations / collisions / out of charge / geofence exits (totals); "
          "min sep = worst run; found, in 10 s, score = mean per run.\n")
    head = "| World | R_COMM | Profile | " + " | ".join(
        f"{n}: N | {n}: found | {n}: in 10 s | {n}: score | {n}: min sep (m) | {n}: safety | {n}: runs with any"
        for n, _ in grouped) + " |"
    print(head)
    print("|" + "---|" * (3 + 7 * len(grouped)))
    for k in keys:
        cells, seeds = [], []
        for _, g in grouped:
            c = cell(g[k]) if k in g else None
            seeds.append(c["seeds"] if c else None)
            cells.append(" | ".join(str(c[x]) for x in ("n", "found", "in10", "score", "minsep", "bad", "runs_bad"))
                         if c else " | ".join("–" * 1 for _ in range(7)))
        flag = "" if len({json.dumps(s) for s in seeds if s is not None}) <= 1 else " ⚠ seeds differ"
        print(f"| {k[0]} | {k[1]} | {k[2]}{flag} | " + " | ".join(cells) + " |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
