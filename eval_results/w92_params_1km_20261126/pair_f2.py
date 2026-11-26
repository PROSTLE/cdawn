"""W9.2 F2 fix (07 D238), twin: is a flight on the fix event-identical to the same flight on its base? Each argument is a
`fly_w92.py` record (`records_f2/*.json`); its `run_dir` is read relative to the repository root given with `--root`
(one per record, in order). The two logs are hashed as `pair_f1.py` does: `events.jsonl` without its first line (the
provenance line: commit, wall clock) and `judge.jsonl` whole. Prints both hashes, the verdict and, if they differ, the
first differing event. Usage:
    python pair_f2.py --root <fix repo> <fix record> --root <base repo> <base record>"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--root", action="append", required=True)
ap.add_argument("records", nargs=2)
a = ap.parse_intermixed_args()
assert len(a.root) == 2, "one --root per record"

out = []
for root, rec_path in zip(a.root, a.records):
    rec = json.loads(Path(rec_path).read_text())
    run = Path(root) / rec["run_dir"]
    ev = (run / "events.jsonl").read_text().splitlines(keepends=True)
    jd = (run / "judge.jsonl").read_text().splitlines(keepends=True)
    prov = json.loads(ev[0])
    assert prov["ev"] == "provenance"
    h = hashlib.sha256("".join(ev[1:]).encode() + b"|" + "".join(jd).encode()).hexdigest()[:12]
    out.append({"record": rec_path, "commit": prov.get("code_version"), "events": len(ev) - 1, "judge": len(jd),
                "hash": h, "lines": ev[1:]})
for o in out:
    print(f"{o['record']}: commit {o['commit']}, {o['events']} events + {o['judge']} judge lines, hash {o['hash']}")
if out[0]["hash"] == out[1]["hash"]:
    print("event-identical: yes")
else:
    print("event-identical: no")
    for i, (p, q) in enumerate(zip(out[0]["lines"], out[1]["lines"])):
        if p != q:
            print(f"first difference at events line {i + 2}:\n  {p.strip()[:200]}\n  {q.strip()[:200]}")
            break
