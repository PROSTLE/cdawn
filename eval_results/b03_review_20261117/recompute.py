"""Reviewer's independent recompute for brief B03 (not the worker's table tools).

    python recompute.py scale <evidence dir> <archive>      # real-time factor, hold window, from clock rows + poses
    python recompute.py apron <evidence dir> <archive>      # landing and take-off times from the pose log alone
"""
import datetime as dt
import json
import math
import sys
import tarfile
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from uavsim_bag_check import find_bag, read_poses  # the pose parser only (written in review R01)


def load(archive):
    with tempfile.TemporaryDirectory() as tmp:
        samples = read_poses(find_bag(Path(archive), Path(tmp)))
        info = json.loads(next(Path(tmp).rglob("run_info.json")).read_text())
    return samples, info


def events(d):
    return [json.loads(l) for l in (Path(d) / "events.jsonl").open()]


def scale(d, archive):
    ev = events(d)
    hs = next(e for e in ev if e.get("ev") == "hold_start")["t"]
    he = next(e for e in ev if e.get("ev") == "hold_end")["t"]
    clock = [e for e in ev if e.get("ev") == "clock"]
    inside = [e for e in clock if hs <= e["t"] <= he]
    sim = inside[-1]["t"] - inside[0]["t"]
    wall = inside[-1]["wall"] - inside[0]["wall"]
    n = ev[0]["fleet"]
    samples, info = load(archive)
    names = sorted({k for _, p in samples for k in p})
    z0 = {k: min(p[k][2] for _, p in samples if k in p) for k in names}
    # poses: how many drones are airborne (judges' rule, > 1 m) at every sample of the hold window, and their height
    lo_air, hmin, hmax, move = n, math.inf, -math.inf, 0.0
    first = {}
    for t, p in samples:
        if hs + 0.5 <= t <= he - 0.5:
            up = [k for k in names if p[k][2] > z0[k] + 1.0]
            lo_air = min(lo_air, len(up))
            for k in names:
                h = p[k][2] - z0[k]
                hmin, hmax = min(hmin, h), max(hmax, h)
                first.setdefault(k, p[k])
                move = max(move, math.dist(p[k][:2], first[k][:2]))
    # whole run from the archive's own stamps (the organisers' record, independent of our tool)
    w = (dt.datetime.fromisoformat(info["ended_utc"].replace("Z", "+00:00"))
         - dt.datetime.fromisoformat(info["started_utc"].replace("Z", "+00:00"))).total_seconds()
    all_air = [e for e in clock if e["airborne"] == n]
    # every clock interval with all airborne, whether or not inside the hold window
    s2 = w2 = 0.0
    for a, b in zip(clock, clock[1:]):
        if a["airborne"] == n and b["airborne"] == n:
            s2 += b["t"] - a["t"]
            w2 += b["wall"] - a["wall"]
    print(f"fleet {n}: hold {hs:.2f}-{he:.2f}; clock rows inside {len(inside)}: sim {sim:.2f} s / wall {wall:.2f} s "
          f"= {sim / wall:.4f}; all-airborne intervals {s2:.0f} s -> {s2 / w2:.4f}; "
          f"poses in hold: fewest airborne {lo_air} of {n}, height {hmin:.2f}-{hmax:.2f} m, most horizontal drift {move:.2f} m; "
          f"archive: {info['poses']['duration_s']} sim s in {w:.0f} wall s between up and down = "
          f"{info['poses']['duration_s'] / w:.3f}; scenario fleet check {len(names)}")


def apron(d, archive, z_return=45.0):
    samples, _ = load(archive)
    names = sorted({k for _, p in samples for k in p})
    z0 = {k: min(p[k][2] for _, p in samples if k in p) for k in names}
    pad = {k: next(p[k] for _, p in samples if k in p) for k in names}
    rows = []
    for k in names:
        tr = [(t, math.dist(p[k][:2], pad[k][:2]), p[k][2] - z0[k]) for t, p in samples if k in p]
        # arrival: first sample on the return layer (within 1 m of it) and within 1 m of the pad centre, after flying out
        t_far = next(t for t, e, h in tr if e > 30.0)
        arr = next(t for t, e, h in tr if t > t_far and e <= 1.0 and abs(h - z_return) <= 1.0)
        # descent start: last sample at or above return layer - 0.5 m
        desc = max(t for t, e, h in tr if h >= z_return - 0.5)
        # touchdown: first sample after the descent within 0.05 m of the pad's resting height
        down = next(t for t, e, h in tr if t > desc and h <= 0.05)
        lift = next(t for t, e, h in tr if h > 0.05)
        wander = max(e for t, e, h in tr if desc <= t <= down)
        rows.append((k, lift, arr, desc, down, wander))
    out = []
    for k, lift, arr, desc, down, wander in rows:
        out.append(down - arr)
        print(f"  {k}: lift-off {lift:.1f}, over pad {arr:.1f}, descent starts {desc:.1f}, on the ground {down:.1f}: "
              f"arrival->ground {down - arr:.2f} s, wait {desc - arr:.2f} s, descent->ground {down - desc:.2f} s, "
              f"wander in descent {wander:.2f} m")
    # take-off interval: previous lift-off -> previous drone 25 m (3D) clear of the next drone's climb column (pad..20 m)
    order = sorted(rows, key=lambda r: r[1])
    for (a, la, *_), (b, lb, *_) in zip(order, order[1:]):
        for t, p in samples:
            if t < la or a not in p:
                continue
            q = p[a]
            z = min(max(q[2], pad[b][2]), z0[b] + 20.0)
            if q[2] - z0[a] >= 19.0 and math.dist(q, (pad[b][0], pad[b][1], z)) >= 25.0:
                print(f"  take-off {a} -> clear of {b}'s climb: {t - la:.2f} s after lift-off; next lift-off {lb - la:.2f} s later")
                break
    print(f"  arrival->ground min {min(out):.2f} max {max(out):.2f} (n={len(out)})")
    return out


if __name__ == "__main__":
    {"scale": scale, "apron": apron}[sys.argv[1]](sys.argv[2], sys.argv[3])
