"""07 D188 check: the user's sequence of 2026-11-20 on a running twin console. Launch at x40, pause at mission
time >= T (default 190 s), set T_MAX_BATTERY to 8 min and switch off one drone on its pad in the same paused second,
resume and fly on; prints the slow payload's loss record and `line_slots` (what the banner reads).
    python eval_results/b06_20261120/banner_drop_check.py <port> [T]"""
import asyncio
import json
import sys

import websockets


async def main(port: int, t_act: float) -> None:
    async with websockets.connect(f"ws://127.0.0.1:{port}/ws", max_size=None) as ws:
        last = {}

        async def pump(until):
            while True:
                m = json.loads(await ws.recv())
                last[m["type"]] = m
                if until(m):
                    return m
        await pump(lambda m: m["type"] == "init")
        await ws.send(json.dumps({"cmd": "resume"}))
        await ws.send(json.dumps({"cmd": "speed", "value": 40}))
        st = await pump(lambda m: m["type"] == "state" and m["t"] >= t_act)
        await ws.send(json.dumps({"cmd": "pause"}))
        pad = next(d["name"] for d in st["drones"] if d["state"] in ("PAD_READY", "CHARGING") and d["status"] == "ok")
        await ws.send(json.dumps({"cmd": "set_param", "name": "t_max_battery_min", "value": 8}))
        await ws.send(json.dumps({"cmd": "fail_uav", "name": pad}))
        await ws.send(json.dumps({"cmd": "resume"}))
        st = await pump(lambda m: m["type"] == "state" and m["t"] >= st["t"] + 30)
        sl = await pump(lambda m: m["type"] == "slow")
        await ws.send(json.dumps({"cmd": "pause"}))
        print(json.dumps({"acted_at": st["t"] - 30, "switched_off": pad, "losses": sl.get("losses"),
                          "line_slots": sl.get("line_slots")}, indent=1))


asyncio.run(main(int(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 else 190.0))
