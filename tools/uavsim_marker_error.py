#!/usr/bin/env python3
"""After a run: how good were our marker decodes and position estimates? (docs/05 W1.4, docs/10 §8)

Reads the judges' `ground_truth.json` from the run archive, so run it **after `uavsim down`**
(S17), anywhere with Python 3 and numpy:

    python3 tools/uavsim_marker_error.py <run .tar.gz or log dir> <out dir of uavsim_marker_test.py>

Reports, against the true plate centres:
  - every decode: horizontal error of the estimate, overall and by phase (search / hover), and
    the mean error in the drone's own frame (forward, right), which exposes a sign or heading
    mistake in the camera geometry as a bias rather than noise;
  - every hover: the mean of the hover estimates and the first-sighting estimate;
  - wrong ids (decoded id with no such marker present at that time);
  - markers that were present while the drone searched: closest pass by our own track, and
    whether they were decoded (a first look at decode rate, W1.5).
Writes `marker_error.json` into the out dir.
"""
from __future__ import annotations

import argparse
import json
import math
import tarfile
from pathlib import Path

import numpy as np


def load_truth(log: Path) -> dict:
    if log.is_file():
        with tarfile.open(log) as tar:
            m = next(x for x in tar.getmembers() if x.name.endswith("/ground_truth.json"))
            return json.load(tar.extractfile(m))
    return json.loads((log / "ground_truth.json").read_text())


def stats(e: list[float]) -> dict:
    if not e:
        return {"n": 0}
    a = np.sort(np.asarray(e))
    return {"n": int(a.size), "mean": float(a.mean()), "median": float(np.median(a)),
            "p95": float(a[int(0.95 * (a.size - 1))]), "max": float(a[-1])}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("log")
    ap.add_argument("out")
    args = ap.parse_args()
    out = Path(args.out)

    truth = load_truth(Path(args.log))
    plates = {r["marker"]["aruco_id"]: {"xy": tuple(r["marker"]["enu"][:2]), "appear_s": r["appear_s"]}
              for r in truth["rois"]}
    dets = [json.loads(line) for line in (out / "detections.jsonl").open()]
    summ = json.loads((out / "summary.json").read_text())
    ticks = [json.loads(line) for line in (out / "link.jsonl").open()]
    ticks = [r for r in ticks if r.get("ev") == "tick" and r.get("phase") in ("search", "hover")]

    errs, by_phase, fwd, rgt, wrong = [], {"search": [], "hover": []}, [], [], []
    rows = []
    for d in dets:
        p = plates.get(d["id"])
        if p is None or d["t"] < p["appear_s"]:
            wrong.append(d)
            continue
        dx, dy = d["est"][0] - p["xy"][0], d["est"][1] - p["xy"][1]
        e = math.hypot(dx, dy)
        errs.append(e)
        by_phase.setdefault(d["phase"], []).append(e)
        c, s = math.cos(d["yaw"]), math.sin(d["yaw"])
        fwd.append(dx * c + dy * s)               # + means the estimate lies ahead of the truth
        rgt.append(dx * s - dy * c)               # + means it lies to the drone's right
        rows.append({"id": d["id"], "t": d["t"], "phase": d["phase"], "err_m": e, "agl_m": d["pos"][2],
                     "speed_mps": math.hypot(d["vel"][0], d["vel"][1]), "side_px": d["side_px"]})

    hovers = []
    for h in summ.get("hovers", []):
        p = plates.get(h["id"])
        rec = {"id": h["id"], "n": h["n"], "present": p is not None}
        if p:
            if h.get("mean_est"):
                rec["mean_err_m"] = math.hypot(h["mean_est"][0] - p["xy"][0], h["mean_est"][1] - p["xy"][1])
            rec["first_err_m"] = math.hypot(h["first_est"][0] - p["xy"][0], h["first_est"][1] - p["xy"][1])
            rec["seen_after_appear_s"] = h["t_seen"] - p["appear_s"]
        hovers.append(rec)

    decoded = {d["id"] for d in dets}
    passes = []
    if ticks:
        t0, t1 = ticks[0]["t"], ticks[-1]["t"]
        for mid, p in sorted(plates.items()):
            near = [math.hypot(r["pos"][0] - p["xy"][0], r["pos"][1] - p["xy"][1])
                    for r in ticks if r["t"] >= p["appear_s"]]
            if p["appear_s"] <= t1 and near:
                passes.append({"id": mid, "appear_s": p["appear_s"], "closest_pass_m": min(near),
                               "decoded": mid in decoded})
        passes_note = f"search window {t0:.0f}–{t1:.0f} s (sim)"
    else:
        passes_note = "no search ticks"

    res = {"decodes": stats(errs), "by_phase": {k: stats(v) for k, v in by_phase.items()},
           "bias_drone_frame_m": {"forward_mean": float(np.mean(fwd)) if fwd else None,
                                  "right_mean": float(np.mean(rgt)) if rgt else None},
           "wrong_ids": len(wrong), "hovers": hovers, "present_while_searching": passes,
           "passes_note": passes_note, "rows": rows}
    (out / "marker_error.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    show = {k: res[k] for k in ("decodes", "by_phase", "bias_drone_frame_m", "wrong_ids", "hovers",
                                "present_while_searching", "passes_note")}
    print(json.dumps(show, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
