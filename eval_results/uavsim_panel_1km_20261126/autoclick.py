"""Panel flight 2's Switch off, sent by script through our console (the first flight's 900 s click was missed: VPN down).

Connects to the console's websocket as the browser does, reads the same `state` messages the panel draws, and at the
first state with mission t >= T_CLICK where the target drone is airborne, ok, radio on and on station near the
expected slot, sends the message the panel's Switch off button sends: {"cmd": "fail_uav", "name": <drone>}.
It never reads the runner's log itself: only what the console shows the operator. Gives up (sends nothing) past T_GIVE_UP.

    python autoclick.py --url ws://127.0.0.1:8766/ws --name ardupilot_iris_gimbal_15 --t-click 900 --slot 6
"""
from __future__ import annotations

import argparse
import asyncio
import json
import time

import websockets


def log(msg: str) -> None:
    print(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}", flush=True)


def check(d: dict | None, slot: float, tol: float) -> str | None:
    """None when the drone may be switched off now, else why not."""
    if d is None:
        return "not in the console's drone list"
    s = d.get("slot") or {}
    why = []
    if d.get("phase") != "AIR":
        why.append(f"phase {d.get('phase')}")
    if d.get("status") != "ok":
        why.append(f"status {d.get('status')}")
    if d.get("radio") is False:
        why.append("radio off")
    if s.get("phase") != "station":
        why.append(f"slot phase {s.get('phase')}")
    elif s.get("slot") is None or abs(float(s["slot"]) - slot) > tol:
        why.append(f"slot {s.get('slot')} not within {tol} of {slot}")
    return "; ".join(why) or None


async def run(a) -> int:
    while True:                                   # the console may not be up yet
        try:
            sock = await websockets.connect(a.url, max_size=None, open_timeout=10)
            break
        except OSError as e:
            log(f"console not answering yet ({e}); retry in 5 s")
            await asyncio.sleep(5)
    log(f"connected to {a.url}")
    last_note = -1e9
    last_why = None
    async with sock:
        async for raw in sock:
            m = json.loads(raw)
            if m.get("type") == "waiting":
                if time.time() - last_note > 60:
                    log(f"console: {m.get('text')}")
                    last_note = time.time()
                continue
            if m.get("type") != "state":
                continue
            t = float(m.get("t") or 0.0)
            d = next((x for x in m.get("drones", []) if x.get("name") == a.name), None)
            if t > a.t_give_up:
                log(f"GAVE_UP at mission {t:.1f} s: {a.name} never passed the check after {a.t_click} s "
                    f"(last reason: {last_why}); nothing sent")
                return 2
            if t >= a.t_click:
                why = check(d, a.slot, a.tol)
                if why is None:
                    s = d.get("slot") or {}
                    log(f"FIRE at mission {t:.2f} s: {a.name} phase {d.get('phase')} state {d.get('state')} "
                        f"task {d.get('task')} slot {s.get('slot')} {s.get('slot_kind')} hops {d.get('hops')}")
                    if a.dry_run:
                        log("DRY RUN: nothing sent")
                        return 0
                    await sock.send(json.dumps({"cmd": "fail_uav", "name": a.name}))
                    t_sent = time.time()
                    async for raw2 in sock:       # the ack, then a few states to see the runner take it
                        m2 = json.loads(raw2)
                        if m2.get("type") == "ack":
                            log(f"ACK {json.dumps(m2)}")
                            if not m2.get("ok"):
                                return 3
                        if m2.get("type") == "state":
                            for e in m2.get("log", []):
                                txt = str(e.get("text", ""))
                                if a.name.split("_")[-1] in txt or "disturb" in str(e.get("cat", "")):
                                    log(f"console log t={e.get('t')}: {txt}")
                        if time.time() - t_sent > a.watch_s:
                            break
                    log("DONE")
                    return 0
                if why != last_why:
                    log(f"waiting at mission {t:.1f} s: {why}")
                    last_why = why
            elif time.time() - last_note > 600:
                s = (d or {}).get("slot") or {}
                log(f"mission {t:.1f} s; {a.name} phase {(d or {}).get('phase')} slot {s.get('slot')}")
                last_note = time.time()
    log("console closed the websocket")
    return 4


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="ws://127.0.0.1:8766/ws")
    p.add_argument("--name", default="ardupilot_iris_gimbal_15")
    p.add_argument("--t-click", type=float, default=900.0)
    p.add_argument("--t-give-up", type=float, default=1300.0)
    p.add_argument("--slot", type=float, default=6.0)
    p.add_argument("--tol", type=float, default=1.5)
    p.add_argument("--watch-s", type=float, default=120.0)
    p.add_argument("--dry-run", action="store_true", help="log what would be sent, send nothing")
    a = p.parse_args()
    log(f"autoclick {vars(a)}")
    raise SystemExit(asyncio.run(run(a)))


if __name__ == "__main__":
    main()
