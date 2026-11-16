"""Check a uavsim run archive's pose log on any machine: no ROS 2, no organiser code.

    python tools/uavsim_bag_check.py <run folder or .tar.gz> [--r-safe 20] [--t-max-s 1200] [--json out.json]

The organisers judge from the pose bag (`/uavsim/poses`, tf2_msgs/TFMessage at 10 Hz of simulation
time, S11). Their `uavsim review` needs ROS 2; this reads the same SQLite bag and decodes the CDR
bytes itself, so a session on the development Mac can re-check an archive made on the simulator
machine. It applies the judges' definitions (S47, `uavsim/uavsim/review.py`): a vehicle is airborne
when more than AIRBORNE_M above its own lowest logged point; separation is the 3D distance between
airborne vehicles at each sample.

Prints, per vehicle: airborne seconds, first and last airborne time, peak height, final position and
distance from its first logged position (its pad). Prints the closest airborne pair. Exit code 1 if
`--r-safe` or `--t-max-s` is given and broken. Read it only after a run has ended (S17).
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


def analyse(samples) -> dict:
    names = sorted({n for _, p in samples for n in p})
    z_min = {n: min(p[n][2] for _, p in samples if n in p) for n in names}
    first_pos = {n: next(p[n] for _, p in samples if n in p) for n in names}
    air = dict.fromkeys(names, 0.0)
    first, last, peak = {}, {}, dict.fromkeys(names, 0.0)
    closest = {"d_m": math.inf}
    prev_t = None
    for t, poses in samples:
        up = [n for n in poses if poses[n][2] > z_min[n] + AIRBORNE_M]
        for n in up:
            if prev_t is not None:
                air[n] += t - prev_t
            first.setdefault(n, t)
            last[n] = t
            peak[n] = max(peak[n], poses[n][2] - z_min[n])
        for a, b in itertools.combinations(up, 2):
            d = math.dist(poses[a], poses[b])
            if d < closest["d_m"]:
                closest = {"d_m": d, "a": a, "b": b, "t_s": t, "a_xyz": poses[a], "b_xyz": poses[b]}
        prev_t = t
    end = samples[-1][1]
    vehicles = {n: {"airborne_s": round(air[n], 1), "first_airborne_s": first.get(n), "last_airborne_s": last.get(n),
                    "peak_height_m": round(peak[n], 1),
                    "final_xyz": [round(c, 2) for c in end[n]] if n in end else None,
                    "final_offset_from_start_m": round(math.dist(end[n][:2], first_pos[n][:2]), 2) if n in end else None,
                    "still_airborne_at_end": n in end and end[n][2] > z_min[n] + AIRBORNE_M}
                for n in names}
    return {"samples": len(samples), "t_start_s": samples[0][0], "t_end_s": samples[-1][0],
            "vehicles": vehicles, "closest_airborne_pair": closest if math.isfinite(closest["d_m"]) else None}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run", type=Path, help="run folder or .tar.gz archive")
    ap.add_argument("--r-safe", type=float, help="fail if the closest airborne pair is nearer than this (m)")
    ap.add_argument("--t-max-s", type=float, help="fail if any vehicle is airborne longer than this (s)")
    ap.add_argument("--json", type=Path, help="also write the result here")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        res = analyse(read_poses(find_bag(a.run, Path(tmp))))
    print(f"{res['samples']} samples, simulation time {res['t_start_s']:.1f} to {res['t_end_s']:.1f} s")
    for n, v in res["vehicles"].items():
        print(f"  {n}: airborne {v['airborne_s']} s ({v['first_airborne_s']} to {v['last_airborne_s']}), "
              f"peak {v['peak_height_m']} m, ends {v['final_offset_from_start_m']} m from its start"
              f"{' STILL AIRBORNE' if v['still_airborne_at_end'] else ''}")
    c = res["closest_airborne_pair"]
    if c:
        print(f"  closest airborne pair: {c['d_m']:.2f} m ({c['a']} / {c['b']}, t = {c['t_s']:.1f} s)")
    bad = []
    if a.r_safe is not None and c and c["d_m"] < a.r_safe:
        bad.append(f"separation {c['d_m']:.2f} m < R_SAFE {a.r_safe}")
    if a.t_max_s is not None:
        bad += [f"{n} airborne {v['airborne_s']} s > {a.t_max_s}" for n, v in res["vehicles"].items()
                if v["airborne_s"] > a.t_max_s]
    for b in bad:
        print("  FAIL:", b)
    if a.json:
        a.json.write_text(json.dumps(res, indent=1))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
