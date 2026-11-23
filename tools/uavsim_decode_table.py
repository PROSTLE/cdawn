#!/usr/bin/env python3
"""W1.5 table: decode rate on real frames by height and speed, against the twin's decode model.

    python3 tools/uavsim_decode_table.py <out dir of uavsim_decode_rate.py> [--archive <run .tar.gz>]

Per (height, speed):
  frames    frames in which the plate lay wholly inside the image (projected from our own estimate)
  rate      fraction of those frames in which the marker was decoded (per-frame probability)
  passes    passes flown; `seen` = passes with at least one decode (what a search needs)
  looks     median in-view frames per pass
  twin      the twin's per-frame decode probability at that height (`DecodeModel.p` of the plate's
            nadir size in pixels, fitted to the organisers' still-camera table S15)
With `--archive` (after `uavsim down`), the estimate used for the passes is checked against the
true plate position from the judges' `ground_truth.json`.
Writes `decode_table.json` and `decode_table.md` into the out dir.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import tarfile
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdawn.autonomy.sensing import SensorSuite  # noqa: E402
from cdawn.config import load_scenario  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--archive")
    ap.add_argument("--scenario", default="uavsim_forest_1000")
    args = ap.parse_args()
    out = Path(args.out)
    summ = json.loads((out / "summary.json").read_text())
    passes = [json.loads(x) for x in (out / "passes.jsonl").open()]
    frames = [json.loads(x) for x in (out / "frames.jsonl").open()]
    sc = load_scenario(args.scenario)
    suite = SensorSuite.from_scenario(sc, kinds={"camera.rgb"})
    plate = sc.num("sites.plate_size_m")

    by = defaultdict(lambda: {"frames": 0, "decoded": 0, "passes": 0, "seen": 0, "looks": []})
    for p in passes:
        k = (p.get("id", summ.get("marker_id")), p["h"], p["v"], p.get("off", 0.0))
        b = by[k]
        b["frames"] += p["in_view"]
        b["decoded"] += p["decoded"]
        b["passes"] += 1
        b["seen"] += 1 if p["decoded"] > 0 else 0
        b["looks"].append(p["in_view"])
    rows = []
    for (mid, h, v, off), b in sorted(by.items()):
        px = suite.rgb.object_px(plate, h)
        rows.append({"id": mid, "h": h, "v": v, "off": off, "frames": b["frames"], "decoded": b["decoded"],
                     "rate": round(b["decoded"] / b["frames"], 3) if b["frames"] else None,
                     "passes": b["passes"], "seen": b["seen"],
                     "looks_median": statistics.median(b["looks"]) if b["looks"] else None,
                     "plate_px": round(px, 1), "twin_p_frame": round(float(suite.decode.p(px)), 3)})
    speeds_meas = defaultdict(list)
    for f in frames:
        speeds_meas[(f.get("id", summ.get("marker_id")), f["h"], f["v"], f.get("off", 0.0))].append(f["speed"])
    for r in rows:
        s = speeds_meas.get((r["id"], r["h"], r["v"], r["off"]))
        r["speed_measured_median"] = round(statistics.median(s), 2) if s else None

    res = {"marker_id": summ.get("marker_id"), "estimate": summ.get("estimate"), "rows": rows,
           "twin_decode_fit": {"px50": suite.decode.px50, "slope": suite.decode.slope, "lapse": suite.decode.lapse}}
    if args.archive:
        with tarfile.open(args.archive) as tar:
            m = next(x for x in tar.getmembers() if x.name.endswith("/ground_truth.json"))
            truth = json.load(tar.extractfile(m))
        plates = {r["marker"]["aruco_id"]: r["marker"]["enu"][:2] for r in truth["rois"]}
        tx, ty = plates[summ.get("marker_id")]
        ex, ey = summ["estimate"]
        res["estimate_error_m"] = round(math.hypot(ex - tx, ey - ty), 3)
        res["estimate_errors_m"] = {m["id"]: round(math.dist(m["estimate"], plates[m["id"]]), 3)
                                    for m in summ.get("markers", []) if m.get("estimate")}
    (out / "decode_table.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    lines = ["| Marker | Height (m) | Speed (m/s), measured | Across-track offset (m) | Plate (px) | In-view frames | Decoded | Per-frame rate | Twin's per-frame p | Passes seen / flown | Looks per pass (median) |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['id']} | {r['h']:.0f} | {r['v']:.0f} ({r['speed_measured_median']}) | {r['off']:.0f} | {r['plate_px']} | {r['frames']} | "
                     f"{r['decoded']} | {r['rate']} | {r['twin_p_frame']} | {r['seen']} / {r['passes']} | {r['looks_median']} |")
    (out / "decode_table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(json.dumps({k: res.get(k) for k in ("marker_id", "estimate", "estimate_error_m", "estimate_errors_m",
                                              "twin_decode_fit")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
