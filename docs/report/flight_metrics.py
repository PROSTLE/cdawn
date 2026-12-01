"""One row per `uavsim` flight on the 1 km forest, every metric recomputed from that flight's own logs.

    python3 docs/report/flight_metrics.py            (from the repository root; about 20 min the first time)

Reads the runner's events, the organisers' run archive (10 Hz pose log) and, after the flight and on the judge's side
only, the archive's ground_truth.json (when and where each site appeared). The mission and network metrics are computed
by the same `cdawn.eval.metrics.LiveMetrics` as every twin number. Writes docs/report/tables/flights.json and, for the
flights drawn in the report, docs/report/tables/series_<id>.json (coverage, links, closest pair over time).
A flight listed here whose folder does not exist yet is skipped; run again when it lands.
"""
from __future__ import annotations

import gzip, itertools, json, math, sys, tarfile, tempfile
from pathlib import Path

import numpy as np
import yaml

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from cdawn.eval.metrics import LiveMetrics  # noqa: E402
from uavsim_bag_check import AIRBORNE_M, find_bag, read_poses  # noqa: E402

RUNS, EV, OUT = ROOT.parent / "uavsim_runs", ROOT / "eval_results", ROOT / "docs/report/tables"
SCN = yaml.safe_load((ROOT / "scenarios/forest_1km.yaml").read_text())
BOXES = ((-500, 500, -500, 500), (-600, -500, -500, 500), (-630, -600, -21, 21))
# Nadir camera at the 20 m search height (scenarios/forest_1km.yaml: 640 x 480, hfov 2.0 rad): full image footprint.
ACROSS = 2 * 20.0 * math.tan(SCN["sensors"]["rgb"]["hfov_rad"] / 2)
ALONG = ACROSS * SCN["sensors"]["rgb"]["height_px"] / SCN["sensors"]["rgb"]["width_px"]
CELL = 10.0

#  id     code       events                                      archive                            R_COMM R_SAFE  series
F = [
 ("A",    "5439ba7", "uavsim_b14_20261124/flight_a",             "cdawn_20261124T095451Z",           50, 20, 0),
 ("B",    "5439ba7", "uavsim_b14_20261124/flight_b",             "hackatoons_20261124T201303Z",     100, 20, 0),
 ("B2",   "518649d", "uavsim_b14_20261124/flight_b2",            "hackatoons_20261125T121738Z",     100, 20, 0),
 ("P1",   "c120f9e", "uavsim_panel_1km_20261126/flight1",        "panel1_hackatoons_20261125T235011Z", 50, 20, 0),
 ("P2",   "c120f9e", "uavsim_panel_1km_20261126/flight2",        "panel2_hackatoons_20261126T100626Z", 50, 20, 0),
 ("Q2",   "352382e", "uavsim_q_1km_20261127/q2",                 "hackatoons_20261127T022804Z",      50, 20, 0),
 ("Q1",   "d7b3d0d", "uavsim_q_1km_20261127/q1",                 "hackatoons_20261127T164335Z",      50, 20, 0),
 ("M1",   "477d5e4", "uavsim_q_1km_20261127/m1",                 "hackatoons_20261128T025936Z",      50, 20, 0),
 ("Q4",   "1547526", None,                                       "hackatoons_20261128T172832Z",     100, 15, 0),
 ("Q5",   "1547526", RUNS / "q5_20261129T040949Z",               "hackatoons_20261129T040949Z",      50, 20, 0),
 ("Q3",   "81beeb5", RUNS / "q3_20261129T160219Z",               "hackatoons_20261129T160219Z",     100, 20, 0),
 ("Q7",   "81beeb5", RUNS / "q7_20261130T005636Z",               "hackatoons_20261130T005636Z",      50, 20, 0),
 ("q3f",  "91f002d", "uavsim_q3f_20261201",                      "hackatoons_20261130T130654Z",     100, 20, 1),
 ("b100", "35b0e74", "uavsim_b100_20261201",                     "hackatoons_20261130T230150Z",     100, 20, 1),
 ("q3e",  "35b0e74", "uavsim_q3e_partial_20261201",              "hackatoons_20261201T074351Z",     100, 20, 1),
 # the hand-in flight code 28a8ae8 (add the two archives when they land)
 ("b100h", "28a8ae8", "uavsim_b100_28a8ae8_20261202",            "AUTO",                            100, 20, 1),
 ("q3h",  "28a8ae8", "uavsim_q3h_20261202",                      "AUTO",                            100, 20, 1),
]


def events_of(folder) -> list[dict] | None:
    if folder is None:
        return None
    d = folder if isinstance(folder, Path) else EV / folder
    for name, op in (("events.jsonl.gz", gzip.open), ("events.jsonl", open)):
        if (d / name).exists():
            with op(d / name, "rt") as f:
                return [json.loads(l) for l in f if l.strip()]
    return None


def archive_of(folder, name) -> Path | None:
    if name != "AUTO":
        return RUNS / f"{name}.tar.gz"
    d = EV / folder
    tag = d / "archive.txt"                       # one line: hackatoons_<UTC>.tar.gz
    return RUNS / tag.read_text().strip() if tag.exists() else None


def inside(x, y):
    return any(a <= x <= b and c <= y <= d for a, b, c, d in BOXES)


def mission_rows(evs, rois):
    s = SCN["scoring"] if "scoring" in SCN else next(v["scoring"] for v in SCN.values() if isinstance(v, dict) and "scoring" in v)
    m = LiveMetrics(s, SCN["sites"]["types"], SCN["comms"]["report_deadline_s"])
    for i, r in enumerate(rois):
        m.judge({"ev": "site_layout", "index": i, "marker_id": r["marker"]["aruco_id"], "type": r["type"],
                 "xy": r["marker"]["enu"][:2]})
        m.judge({"ev": "site_spawned", "index": i, "t": r["appear_s"]})
    gcs_has_end = any(e.get("ev") == "conveyor_schedule" and e.get("line_end_s") for e in evs)
    for e in evs:
        if e.get("ev") == "conveyor_schedule" and gcs_has_end and not e.get("line_end_s"):
            continue        # the runner's own copy carries no line end; recovery is judged up to the line's end (07 D269)
        m.event(e)
    out = m.summary()
    net = next((e["network"] for e in evs if e.get("ev") == "mission_end" and e.get("network")), None)
    if net:
        out["network"] = net
        out["pdr_all"] = sum(v["delivered"] for v in net.values()) / sum(v["originated"] for v in net.values())
    hits = {x["marker_id"]: x for x in m.match() if x.get("match") is not None}
    out["hits"] = {k: {"t_detect": v["t_detect"], "spawn_t": v["spawn_t"], "img_latency_s": v["img_latency_s"]} for k, v in hits.items()}
    return out


def poses_rows(samples, r_safe, series, t0):
    names = sorted({n for _, p in samples for n in p})
    z0 = {n: min(p[n][2] for _, p in samples if n in p) for n in names}
    best, bins, viol, out = (math.inf, None, None, None), {}, 0, set()
    gx = np.arange(-500 + CELL / 2, 500, CELL)
    X, Y = np.meshgrid(gx, gx)
    cov = np.zeros_like(X, bool)
    first = np.full(X.shape, np.nan)
    curve, prev = [], {}
    air_start, sortie = {}, 0.0
    for k, (ts, p) in enumerate(samples):
        up = [n for n in p if p[n][2] > z0[n] + AIRBORNE_M]
        if len(up) > 1:
            P = np.array([p[n] for n in up])
            D = np.sqrt(((P[:, None] - P[None]) ** 2).sum(-1)); np.fill_diagonal(D, np.inf)
            i, j = np.unravel_index(D.argmin(), D.shape); d = float(D[i, j])
            viol += d < r_safe
            b = int((ts - t0) // 15); bins[b] = min(bins.get(b, math.inf), d)
            if d < best[0]:
                best = (d, ts - t0, up[i], up[j])
        for n in names:
            if n in up:
                air_start.setdefault(n, ts)
                sortie = max(sortie, ts - air_start[n])
                if not inside(p[n][0], p[n][1]):
                    out.add(n)
            else:
                air_start.pop(n, None)
        if series and k % 10 == 0:                                        # 1 Hz is enough at <= 10 m/s
            for n in up:
                x, y, z = p[n]
                if not 15.0 <= z <= 25.0 or n not in prev:
                    prev[n] = (x, y); continue
                dx, dy = x - prev[n][0], y - prev[n][1]; prev[n] = (x, y)
                c = math.hypot(dx, dy); h = ACROSS / 2
                if c < 0.3:                                               # hovering: heading unknown, use the short side
                    hit = (X - x) ** 2 + (Y - y) ** 2 <= (ALONG / 2) ** 2
                else:
                    u, v = dx / c, dy / c
                    a = (X - x) * u + (Y - y) * v; w = -(X - x) * v + (Y - y) * u
                    hit = (np.abs(a) <= ALONG / 2) & (np.abs(w) <= h)
                new = hit & ~cov
                first[new] = ts - t0; cov |= hit
            if k % 100 == 0:
                curve.append((round(ts - t0, 1), float(cov.mean())))
    row = {"min_sep_m": round(best[0], 2), "min_sep_t": best[1], "min_sep_pair": best[2:], "pose_samples_below_r_safe": viol,
           "longest_sortie_s": round(sortie, 1), "drones_outside_fence": len(out)}
    ser = {"sep": sorted((b * 15 + 7.5, round(d, 2)) for b, d in bins.items()), "coverage": curve,
           "first": [[None if math.isnan(v) else round(float(v)) for v in r] for r in first]} if series else None
    return row, ser


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / "flights.json"
    res = json.loads(f.read_text()) if f.exists() else {}
    for fid, code, folder, name, rc, rs, series in F:
        arch = archive_of(folder, name)
        if arch is None or not arch.exists() or (fid in res and len(sys.argv) < 2) or (len(sys.argv) > 1 and fid not in sys.argv[1:]):
            continue
        evs = events_of(folder)
        with tempfile.TemporaryDirectory() as tmp:
            bag = find_bag(arch, Path(tmp))
            rois = json.loads(next(Path(tmp).rglob("ground_truth.json")).read_text())["rois"]
            samples = read_poses(bag)
        t0 = next((e["t_start"] for e in evs or [] if e.get("ev") == "conveyor_schedule" and "t_start" in e), samples[0][0])
        row = {"id": fid, "code": code, "R_COMM": rc, "R_SAFE": rs, "archive": arch.name, "t0": t0}
        if evs:
            row["mission_min"] = round((max(e["t"] for e in evs if e.get("ev") == "topology") - t0) / 60, 1)
            row["mission"] = mission_rows(evs, rois)
            row["disturbance"] = [e for e in evs if e.get("ev") in ("disturbance", "gcs_resumed", "drone_lost_detected", "bridge_ordered",
                                   "bridge_launch", "turn_handover", "emergency_dispatch", "sweep_turn")]
        pr, ser = poses_rows(samples, rs, series, t0)
        row["pose"] = pr
        row["rois"] = [{"id": r["marker"]["aruco_id"], "type": r["type"], "xy": r["marker"]["enu"][:2], "appear_s": r["appear_s"]} for r in rois]
        res[fid] = row
        if series:
            topo = [(round(e["t"] - t0, 1), len(e["airborne"]), len(set(e["airborne"]) & set(e["connected"])), e.get("queued") or 0)
                    for e in evs if e.get("ev") == "topology"]
            names = sorted({n for _, p in samples for n in p})
            z0 = {n: min(p[n][2] for _, p in samples if n in p) for n in names}
            ser["tracks"] = {n.rsplit("_", 1)[1]: [[round(p[n][0], 1), round(p[n][1], 1), round(p[n][2], 1), round(ts - t0)] if p[n][2] > z0[n] + AIRBORNE_M else None
                             for ts, p in samples[::20] if n in p] for n in names}
            ser["topology"] = topo
            (OUT / f"series_{fid}.json").write_text(json.dumps(ser))
        f.write_text(json.dumps(res, indent=1, default=str) + "\n")
        m = row.get("mission", {})
        print(fid, code, pr, {k: m.get(k) for k in ("sites_found", "in_deadline", "connectivity", "conveyor_recovery_s", "spawn_to_detect_mean_s")}, flush=True)


if __name__ == "__main__":
    main()
