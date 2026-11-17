"""Brief B02 fifth session, step 4 (a faster fill): the gate from the flights' raw logs, not from cdawn.eval.metrics.

For each run folder: when the chain is first whole (the first 1 s state row with `n_slots` drones WORKING and
alive, as the fourth review's `recompute.py` counts it), and appearance -> first detection per site (the judge
log's `site_spawned`, the event log's first `detection` of that marker); the mean over the sites that appear
after the chain is first whole (the gate: <= 80 s, 07 D100, D101) and over all sites (reported).

    python eval_results/b02_worker5_20261117/step4_gate.py <dir with *_s<seed>_r<rcomm>.json and logs/> [...]
"""
from __future__ import annotations

import gzip
import json
import re
import sys
from pathlib import Path


def rows(f: Path):
    op = gzip.open(f, "rt", encoding="utf-8") if f.suffix == ".gz" else open(f, encoding="utf-8")
    with op as fh:
        return [json.loads(line) for line in fh]


def one(run: Path, n_slots: int) -> dict:
    ev = rows(next(run.glob("events.jsonl*")))
    jd = rows(next(run.glob("judge.jsonl*")))
    whole = None
    for e in ev:
        if e.get("ev") == "state" and "drones" in e:
            k = sum(1 for v in e["drones"].values() if v["state"] == "WORKING" and v["status"] == "ok")
            if k >= n_slots:
                whole = e["t"]
                break
    spawn = {j["marker_id"]: j["t"] for j in jd if j["ev"] == "site_spawned"}
    first: dict = {}
    for e in ev:
        if e.get("ev") == "detection" and e.get("marker_id") in spawn:
            first.setdefault(e["marker_id"], e["t"])
    lat = {m: first[m] - spawn[m] for m in first}
    after = [lat[m] for m in lat if whole is not None and spawn[m] >= whole]
    return {"whole_s": whole, "sites": len(spawn), "found": len(lat),
            "mean_all_s": sum(lat.values()) / len(lat) if lat else None,
            "after_whole": len([m for m in spawn if whole is not None and spawn[m] >= whole]),
            "mean_after_s": sum(after) / len(after) if after else None,
            "max_after_s": max(after) if after else None,
            "per_site": {m: (round(spawn[m], 1), round(lat[m], 1) if m in lat else None) for m in sorted(spawn)}}


def main() -> int:
    print("| run | chain first whole (s) | sites | found | mean appearance → detection, all found (s) | "
          "sites after whole | mean after whole (s) | worst after whole (s) |")
    print("|---|---|---|---|---|---|---|---|")
    for d in map(Path, sys.argv[1:]):
        for js in sorted(d.glob("*_s*_r*.json")):
            r = json.loads(js.read_text(encoding="utf-8"))
            m = re.match(r"(.+)_s(\d+)_r(\d+)\.json", js.name)
            prof, seed, rc = m.group(1), m.group(2), m.group(3)
            runs = [p for p in (d / "logs").glob(f"*_{prof}_R_COMM{rc}_n*_s{seed}_*")]
            if not runs:
                continue
            o = one(sorted(runs)[-1], r["n_slots"])
            f = (lambda x: "–" if x is None else f"{x:.1f}")
            print(f"| `{prof}` `R_COMM` {rc} seed {seed} | {f(o['whole_s'])} | {o['sites']} | {o['found']} | "
                  f"{f(o['mean_all_s'])} | {o['after_whole']} | {f(o['mean_after_s'])} | {f(o['max_after_s'])} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
