"""Check a uavsim run archive's pose log on any machine: no ROS 2, no organiser code.

    python tools/uavsim_bag_check.py <run folder or .tar.gz> [--r-safe 20] [--t-max-s 1200] [--json out.json]
           [--r-comm 100 --gcs X Y Z] [--layers 20,45] [--top 5]

The organisers judge from the pose bag (`/uavsim/poses`, tf2_msgs/TFMessage at 10 Hz of simulation
time, S11). Their `uavsim review` needs ROS 2; this reads the same SQLite bag and decodes the CDR
bytes itself, so a session on the development Mac can re-check an archive made on the simulator
machine. It applies the judges' definitions (S47, `uavsim/uavsim/review.py`): a vehicle is airborne
when more than AIRBORNE_M above its own lowest logged point; separation is the 3D distance between
airborne vehicles at each sample.

Prints, per vehicle: airborne seconds, number of sorties and the longest (one continuous airborne
stretch), first and last airborne time, peak height, final position and distance from its first
logged position (its pad). Prints the closest airborne pair. Exit code 1 if `--r-safe` or
`--t-max-s` is given and broken; `--t-max-s` is judged per sortie, as `T_MAX_BATTERY` is (until
2026-11-17 it was judged on a vehicle's total airborne time, which fails any drone flying twice). Read it only after a run has ended (S17).

Brief B08 additions, all from poses alone:
- `--r-comm R --gcs X Y Z`: the share of airborne vehicle-time with a route to the mast at (X, Y, Z)
  over links no longer than R between any vehicles (airborne or on their pads, as our `Network`
  relays) and the mast (the twin's `connectivity`: route-seconds / airborne-seconds);
- `--layers 20,45`: the height above its own pad of each airborne vehicle holding height (climb rate
  under HOLD_VZ_MPS) within half the layer gap of each layer: median, 5 % and 95 %, min and max;
- `--top N`: the N closest encounters, one per pair and pass (the closest sample of each run of
  samples below `--r-safe` + 15 m, or the pair's closest if none).
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sqlite3
import struct
import sys
import tarfile
import tempfile
from pathlib import Path

AIRBORNE_M = 1.0          # S47: review.py AIRBORNE_M
HOLD_VZ_MPS = 0.5         # B08 layer spread: a sample counts as holding height below this climb rate (analysis only)
POSE_TOPIC = "/uavsim/poses"
CDR_HEADER = 4            # encapsulation header; alignment is counted from the byte after it


def parse_tf_message(buf: bytes) -> dict[str, tuple[float, float, float]]:
    """{child_frame_id: (x, y, z)} from one little-endian CDR tf2_msgs/TFMessage."""
    o = CDR_HEADER

    def align(n: int) -> None:
        nonlocal o
        o += (-(o - CDR_HEADER)) % n

    def u32() -> int:
        nonlocal o
        align(4)
        v = struct.unpack_from("<I", buf, o)[0]
        o += 4
        return v

    def string() -> str:
        nonlocal o
        n = u32()
        v = buf[o:o + n - 1].decode()
        o += n
        return v

    def f64() -> float:
        nonlocal o
        align(8)
        v = struct.unpack_from("<d", buf, o)[0]
        o += 8
        return v

    out = {}
    for _ in range(u32()):
        u32(), u32(), string()                 # header: stamp sec, nanosec, frame_id
        child = string()
        xyz = (f64(), f64(), f64())
        f64(), f64(), f64(), f64()             # rotation quaternion
        out[child] = xyz
    return out


def read_poses(db: Path) -> list[tuple[float, dict[str, tuple[float, float, float]]]]:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    ids = [i for i, name in con.execute("select id, name from topics") if name == POSE_TOPIC]
    if not ids:
        raise SystemExit(f"{db}: no {POSE_TOPIC} topic")
    rows = con.execute("select timestamp, data from messages where topic_id = ? order by timestamp", (ids[0],))
    return [(ts / 1e9, parse_tf_message(data)) for ts, data in rows]


def find_bag(src: Path, tmp: Path) -> Path:
    if src.is_file():
        with tarfile.open(src) as tar:
            tar.extractall(tmp, filter="data")
        src = tmp
    hits = sorted(src.rglob("*.db3"))
    if not hits:
        raise SystemExit(f"{src}: no .db3 pose bag found")
    return hits[0]


def _route_share(samples, z_min, r_comm: float, gcs) -> dict:
    """Airborne vehicle-seconds with a route to the mast over links <= r_comm, / airborne seconds."""
    air = con = 0.0
    prev_t = None
    for t, poses in samples:
        if prev_t is None:
            prev_t = t
            continue
        dt = t - prev_t
        prev_t = t
        up = [n for n in poses if poses[n][2] > z_min[n] + AIRBORNE_M]
        if not up:
            continue
        reach, frontier = set(), [None]                   # None = the mast
        while frontier:
            a = frontier.pop()
            pa = gcs if a is None else poses[a]
            for b in poses:
                if b not in reach and math.dist(pa, poses[b]) <= r_comm:
                    reach.add(b)
                    frontier.append(b)
        air += dt * len(up)
        con += dt * sum(1 for n in up if n in reach)
    return {"r_comm_m": r_comm, "gcs_xyz": list(gcs), "airborne_s": round(air, 1), "route_s": round(con, 1),
            "share": round(con / air, 4) if air > 0 else None}


def _layers(samples, z_min, layers: list[float]) -> dict:
    out = {}
    gaps = [b - a for a, b in zip(layers, layers[1:])] or [layers[0]]
    half = min(gaps) / 2.0
    level = []                                         # (vehicle, height) while holding height: |dz/dt| < HOLD_VZ
    for (t0, p0), (t1, p1) in zip(samples, samples[1:]):
        for n in p1:
            if n in p0 and t1 > t0 and abs(p1[n][2] - p0[n][2]) / (t1 - t0) < HOLD_VZ_MPS:
                level.append(p1[n][2] - z_min[n])
    for L in layers:
        hs = sorted(h for h in level if h > AIRBORNE_M and abs(h - L) <= half)
        if hs:
            q = lambda f: round(hs[min(len(hs) - 1, int(f * (len(hs) - 1)))], 2)
            out[f"{L:g}"] = {"samples": len(hs), "median_m": q(0.5), "p5_m": q(0.05), "p95_m": q(0.95),
                             "min_m": round(hs[0], 2), "max_m": round(hs[-1], 2), "band_m": half}
    return out


def _encounters(samples, z_min, near_m: float, top: int) -> list[dict]:
    """Closest sample of each pass of a pair nearer than near_m (and each pair's closest overall)."""
    runs: dict[tuple, dict] = {}
    done: list[dict] = []
    overall: dict[tuple, dict] = {}
    for t, poses in samples:
        up = sorted(n for n in poses if poses[n][2] > z_min[n] + AIRBORNE_M)
        seen = set()
        for a, b in itertools.combinations(up, 2):
            d = math.dist(poses[a], poses[b])
            k = (a, b)
            rec = {"d_m": round(d, 2), "a": a, "b": b, "t_s": t, "a_xyz": [round(c, 2) for c in poses[a]],
                   "b_xyz": [round(c, 2) for c in poses[b]]}
            if k not in overall or d < overall[k]["d_m"]:
                overall[k] = rec
            if d < near_m:
                seen.add(k)
                if k not in runs or d < runs[k]["d_m"]:
                    runs[k] = rec
        for k in [k for k in runs if k not in seen]:
            done.append(runs.pop(k))
    done += list(runs.values())
    pairs_seen = {(e["a"], e["b"]) for e in done}
    done += [v for k, v in overall.items() if k not in pairs_seen]
    return sorted(done, key=lambda e: e["d_m"])[:top]


def analyse(samples, *, r_comm=None, gcs=None, layers=None, near_m=None, top=0) -> dict:
    names = sorted({n for _, p in samples for n in p})
    z_min = {n: min(p[n][2] for _, p in samples if n in p) for n in names}
    first_pos = {n: next(p[n] for _, p in samples if n in p) for n in names}
    air = dict.fromkeys(names, 0.0)
    sortie = dict.fromkeys(names, 0.0)                    # current continuous airborne stretch
    longest = dict.fromkeys(names, 0.0)                   # longest continuous stretch (one sortie)
    n_sorties = dict.fromkeys(names, 0)
    was_up: set = set()
    first, last, peak = {}, {}, dict.fromkeys(names, 0.0)
    closest = {"d_m": math.inf}
    prev_t = None
    for t, poses in samples:
        up = [n for n in poses if poses[n][2] > z_min[n] + AIRBORNE_M]
        for n in names:
            if n not in up:
                sortie[n] = 0.0
        for n in up:
            if n not in was_up:
                n_sorties[n] += 1
                sortie[n] = 0.0
            if prev_t is not None:
                air[n] += t - prev_t
                if n in was_up:
                    sortie[n] += t - prev_t
                    longest[n] = max(longest[n], sortie[n])
            first.setdefault(n, t)
            last[n] = t
            peak[n] = max(peak[n], poses[n][2] - z_min[n])
        for a, b in itertools.combinations(up, 2):
            d = math.dist(poses[a], poses[b])
            if d < closest["d_m"]:
                closest = {"d_m": d, "a": a, "b": b, "t_s": t, "a_xyz": poses[a], "b_xyz": poses[b]}
        prev_t = t
        was_up = set(up)
    end = samples[-1][1]
    vehicles = {n: {"airborne_s": round(air[n], 1), "sorties": n_sorties[n], "longest_sortie_s": round(longest[n], 1),
                    "first_airborne_s": first.get(n), "last_airborne_s": last.get(n),
                    "peak_height_m": round(peak[n], 1),
                    "final_xyz": [round(c, 2) for c in end[n]] if n in end else None,
                    "final_offset_from_start_m": round(math.dist(end[n][:2], first_pos[n][:2]), 2) if n in end else None,
                    "still_airborne_at_end": n in end and end[n][2] > z_min[n] + AIRBORNE_M}
                for n in names}
    res = {"samples": len(samples), "t_start_s": samples[0][0], "t_end_s": samples[-1][0],
           "vehicles": vehicles, "closest_airborne_pair": closest if math.isfinite(closest["d_m"]) else None}
    if r_comm is not None and gcs is not None:
        res["route_to_mast"] = _route_share(samples, z_min, r_comm, gcs)
    if layers:
        res["layers"] = _layers(samples, z_min, layers)
    if top:
        res["encounters"] = _encounters(samples, z_min, near_m or 35.0, top)
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run", type=Path, help="run folder or .tar.gz archive")
    ap.add_argument("--r-safe", type=float, help="fail if the closest airborne pair is nearer than this (m)")
    ap.add_argument("--t-max-s", type=float,
                    help="fail if any sortie (one continuous airborne stretch) is longer than this (s)")
    ap.add_argument("--json", type=Path, help="also write the result here")
    ap.add_argument("--r-comm", type=float, help="radio range for the route-to-mast share (m); needs --gcs")
    ap.add_argument("--gcs", type=float, nargs=3, metavar=("X", "Y", "Z"), help="mast antenna position, ENU m")
    ap.add_argument("--layers", help="comma-separated layer heights above the pad (m), e.g. 20,45")
    ap.add_argument("--top", type=int, default=0, help="list the N closest encounters")
    a = ap.parse_args()
    if (a.r_comm is None) != (a.gcs is None):
        ap.error("--r-comm and --gcs go together")
    layers = [float(x) for x in a.layers.split(",")] if a.layers else None
    with tempfile.TemporaryDirectory() as tmp:
        res = analyse(read_poses(find_bag(a.run, Path(tmp))), r_comm=a.r_comm, gcs=tuple(a.gcs) if a.gcs else None,
                      layers=layers, near_m=(a.r_safe or 20.0) + 15.0, top=a.top)
    print(f"{res['samples']} samples, simulation time {res['t_start_s']:.1f} to {res['t_end_s']:.1f} s")
    for n, v in res["vehicles"].items():
        print(f"  {n}: airborne {v['airborne_s']} s in {v['sorties']} sorties (longest {v['longest_sortie_s']} s; "
              f"{v['first_airborne_s']} to {v['last_airborne_s']}), "
              f"peak {v['peak_height_m']} m, ends {v['final_offset_from_start_m']} m from its start"
              f"{' STILL AIRBORNE' if v['still_airborne_at_end'] else ''}")
    c = res["closest_airborne_pair"]
    if c:
        print(f"  closest airborne pair: {c['d_m']:.2f} m ({c['a']} / {c['b']}, t = {c['t_s']:.1f} s)")
    if "route_to_mast" in res:
        r = res["route_to_mast"]
        print(f"  route to the mast at R_COMM {r['r_comm_m']:g} m: {r['route_s']} of {r['airborne_s']} airborne s"
              f" = {100.0 * (r['share'] or 0):.1f} %")
    for L, v in res.get("layers", {}).items():
        print(f"  layer {L} m: median {v['median_m']} m, 5-95 % {v['p5_m']}-{v['p95_m']} m, "
              f"min {v['min_m']} max {v['max_m']} ({v['samples']} samples within {v['band_m']:g} m)")
    for e in res.get("encounters", []):
        print(f"  encounter {e['d_m']:.2f} m {e['a']} / {e['b']} t = {e['t_s']:.1f} s at {e['a_xyz']} / {e['b_xyz']}")
    bad = []
    if a.r_safe is not None and c and c["d_m"] < a.r_safe:
        bad.append(f"separation {c['d_m']:.2f} m < R_SAFE {a.r_safe}")
    if a.t_max_s is not None:
        bad += [f"{n} sortie of {v['longest_sortie_s']} s > {a.t_max_s}" for n, v in res["vehicles"].items()
                if v["longest_sortie_s"] > a.t_max_s]
    for b in bad:
        print("  FAIL:", b)
    if a.json:
        a.json.write_text(json.dumps(res, indent=1))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
