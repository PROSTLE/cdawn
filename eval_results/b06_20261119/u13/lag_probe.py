"""B06 step 2: lag from the runner writing a `state` record to the console delivering it, on one machine's clock.
Connects to the console's WebSocket for --seconds, notes when each new mission time arrives, and joins it with the
console's lag log (`$CDAWN_LAG_LOG`: `prev_poll`, the last read before the record was in the file, so
recv - prev_poll bounds the lag from above).

    python eval_results/b06_20261119/u13/lag_probe.py --url ws://127.0.0.1:8767/ws --lag runs/b06_u13/lag.jsonl --seconds 60
"""
import argparse
import asyncio
import json
import statistics
import time

import websockets

ap = argparse.ArgumentParser()
ap.add_argument("--url", required=True)
ap.add_argument("--lag", required=True)
ap.add_argument("--seconds", type=float, default=60.0)
a = ap.parse_args()


async def collect():
    got = {}
    async with websockets.connect(a.url, max_size=None) as ws:
        t_end = time.time() + a.seconds
        while time.time() < t_end:
            m = json.loads(await asyncio.wait_for(ws.recv(), timeout=10))
            if m.get("type") == "state" and m["t"] not in got:
                got[m["t"]] = (time.time(), len(m["drones"]), sum(1 for d in m["drones"] if d.get("phase") == "AIR"))
    return got


got = asyncio.run(collect())
rows = {}                                      # the runner sometimes logs two states at one time: keep both
for ln in open(a.lag, encoding="utf-8"):
    r = json.loads(ln)
    rows.setdefault(round(r["t"], 2), []).append(r)
lags, n_air = [], []
for t, (recv, nd, na) in got.items():
    rs = rows.get(round(t, 2)) or []
    if rs:
        lags.append(recv - min(r["prev_poll"] for r in rs))   # not in the file at prev_poll: an upper bound
        n_air.append((na, [r["airborne"] for r in rs]))
lags.sort()
print(f"states received: {len(got)}, joined with the console's read log: {len(lags)}")
if lags:
    print(f"runner write -> delivered to this client, upper bound (s): median {statistics.median(lags):.3f}, "
          f"p95 {lags[int(0.95 * (len(lags) - 1))]:.3f}, max {lags[-1]:.3f}")
    print(f"airborne drones shown = airborne in the log for every joined record: {all(x in y for x, y in n_air)}")
