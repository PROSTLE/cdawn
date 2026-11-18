"""Brief B09 flight 3: airborne seconds with no route to the mast (radio graph of airborne drones, hops <= R_COMM,
from the judges' pose log), split by the drone's schedule phase. Run from a checkout of the commit flown (487ddea):

    python eval_results/uavsim_conveyor2_20261118/route_by_phase.py <archive> <events.jsonl.gz> <manifest> <params> \
        <conveyor_check.json> [--mast X Y Z]
"""
import argparse
import gzip
import json
import math
import sys
import tempfile
from collections import Counter, deque
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from uavsim_bag_check import AIRBORNE_M, find_bag, read_poses  # noqa: E402

from cdawn.autonomy import conveyor as cv  # noqa: E402
from cdawn.config import LiveParams, load_manifest_file, load_params, load_scenario  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("archive", type=Path)
ap.add_argument("events", type=Path)
ap.add_argument("manifest")
ap.add_argument("params")
ap.add_argument("conveyor_json", type=Path)
ap.add_argument("--mast", type=float, nargs=3, default=[-365.0, 0.0, 10.0])
a = ap.parse_args()

sc = load_scenario("uavsim_forest_500").with_overrides({"policy": {"mode": "conveyor"}})
man = load_manifest_file(a.manifest)
live = LiveParams.from_eval(load_params(a.params), sc.num("comms.r_comm_ceiling_m"))
R = live.r_comm_m
cj = json.loads(a.conveyor_json.read_text())
off, t_start = cj["clock"]["pose_minus_runner_s"], cj["t_start"]
s = cv.schedule_from_scenario(sc, man, live.r_comm_m, live.r_safe_m, live.t_max_battery_s).shifted(t_start)
pads = {v.name: tuple(v.spawn_enu[:3]) for v in man.vehicles}
ev = [json.loads(x) for x in gzip.decompress(a.events.read_bytes()).decode().splitlines() if x.strip()]
entries = {}
for e in ev:
    if e.get("ev") == "conveyor_entry":
        entries.setdefault(e["drone"], []).append((e["t"] + off, e["entry"]))

with tempfile.TemporaryDirectory() as tmp:
    samples = read_poses(find_bag(a.archive, Path(tmp)))
z_min = {}
for _, p in samples:
    for n, x in p.items():
        z_min[n] = min(z_min.get(n, math.inf), x[2])

air_s, cut_s, by_phase, by_drone_phase = 0.0, 0.0, Counter(), Counter()
last = -1.0
for t, p in samples:
    if t - last < 1.0:                                  # 1 Hz
        continue
    last = t
    air = {n: x for n, x in p.items() if n in pads and x[2] > z_min[n] + AIRBORNE_M}
    if not air:
        continue
    seen, dq = set(), deque([("mast", tuple(a.mast))])
    while dq:
        _, x = dq.popleft()
        for n, y in air.items():
            if n not in seen and math.dist(x, y) <= R:
                seen.add(n)
                dq.append((n, y))
    air_s += len(air)
    for n in air:
        if n in seen:
            continue
        cut_s += 1
        en = [e for tt, e in entries.get(n, []) if tt <= t + 1e-6]
        ph = cv.PHASE_NAME[s.where(t - off, en[-1], pads[n][:2]).phase] if en else "?"
        by_phase[ph] += 1
        by_drone_phase[(ph, int((t - off - t_start) // 300) * 300)] += 1
res = {"r_comm_m": R, "airborne_drone_s": air_s, "no_route_drone_s": cut_s,
       "route_share": round(1 - cut_s / air_s, 4) if air_s else None,
       "no_route_by_phase_s": dict(by_phase.most_common()),
       "no_route_by_phase_and_300s_window_s": {f"{k[0]} {k[1]}-{k[1] + 300}": v for k, v in sorted(by_drone_phase.items(), key=lambda kv: (kv[0][0], kv[0][1]))}}
print(json.dumps(res, indent=1))
