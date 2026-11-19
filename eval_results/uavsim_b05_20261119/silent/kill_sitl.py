"""B05 step 3 (W2.4): the evaluators' silent failure. Kills one drone's ArduPilot SITL process (`arducopter`) inside the
organisers' container at a chosen mission time, from outside our code: our runner is not told and must notice from
silence alone (07 D146). Nothing of the organisers' is edited; only the process of one of our own aircraft is stopped.

Runs inside the container beside the flight. Mission time is read from our runner's own log (`events.jsonl`: `t_start` from the
`conveyor_schedule` event, then the latest `t`; `--runner-clock` for frontier mode), so the kill lands at the same mission time as a panel command would.
The drone is matched by its sysid from the run's manifest (`--sysid N` on the `arducopter` command line) and checked
against the process's working directory (`.../<drone name>`). SIGKILL: the autopilot stops at once, as a crash would.
Every step is logged to --log as JSON lines (UTC, mission time, pid, the drone's last logged state).

    python3 kill_sitl.py --events-glob '/workspace/test/cdawn_runs/b05silent_flight_*/events.jsonl' \
        --manifest /tmp/uavsim/rescue/manifest.json --drone ardupilot_iris_gimbal_16 --mission-t 700 \
        --log /workspace/test/cdawn_runs/b05silent_kill.jsonl
"""
import argparse
import glob
import json
import os
import signal
import time
from datetime import datetime, timezone


def log(path, **kw):
    kw = {"utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"), **kw}
    with open(path, "a") as f:
        f.write(json.dumps(kw) + "\n")
    print(json.dumps(kw), flush=True)


def sysid_of(manifest, name):
    m = json.load(open(manifest))
    vs = m.get("vehicles") or m.get("uavs") or m.get("drones") or []
    for v in vs:
        if v.get("name") == name:
            return int(v.get("sysid") or v.get("mav_sysid") or v.get("system_id"))
    raise SystemExit(f"{name} not in {manifest}")


def sitl_pids(sysid, name):
    out = []
    for d in os.listdir("/proc"):
        if not d.isdigit():
            continue
        try:
            argv = open(f"/proc/{d}/cmdline", "rb").read().split(b"\0")
            argv = [a.decode(errors="replace") for a in argv if a]
            if not argv or not argv[0].endswith("arducopter"):
                continue
            if any(argv[i] == "--sysid" and argv[i + 1] == str(sysid) for i in range(len(argv) - 1)):
                cwd = os.readlink(f"/proc/{d}/cwd")
                out.append((int(d), cwd, " ".join(argv)[:200]))
        except (OSError, IndexError):
            continue
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--events-glob", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--drone", required=True)
    ap.add_argument("--mission-t", type=float, required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--runner-clock", action="store_true",
                    help="T is runner time, not mission time (frontier mode logs no t_start)")
    ap.add_argument("--require-airborne", action="store_true",
                    help="kill only while our runner's latest topology event lists the drone airborne")
    ap.add_argument("--airborne-wait-s", type=float, default=300.0)
    ap.add_argument("--give-up-s", type=float, default=50000.0, help="wall seconds to wait for the mission time")
    a = ap.parse_args()
    wall0 = time.time()
    path = None
    while path is None:
        hits = sorted(glob.glob(a.events_glob))
        if hits:
            path = hits[-1]
        elif time.time() - wall0 > a.give_up_s:
            log(a.log, ev="gave_up", why="no events file")
            return 1
        else:
            time.sleep(5)
    sysid = sysid_of(a.manifest, a.drone)
    log(a.log, ev="armed", events=path, drone=a.drone, sysid=sysid, mission_t=a.mission_t)
    t_start = 0.0 if a.runner_clock else None
    t_last = None
    last_state = None
    airborne = False
    with open(path) as f:
        buf = ""
        while True:
            chunk = f.read()
            if not chunk:
                if time.time() - wall0 > a.give_up_s:
                    log(a.log, ev="gave_up", why="mission time not reached", t_last=t_last, t_start=t_start)
                    return 1
                time.sleep(0.5)
                continue
            buf += chunk
            *lines, buf = buf.split("\n")
            for line in lines:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if t_start is None and e.get("t_start") is not None:
                    t_start = float(e["t_start"])
                if isinstance(e.get("t"), (int, float)):
                    t_last = float(e["t"])
                if e.get("ev") == "state" and a.drone in (e.get("drones") or {}):
                    last_state = {"t": e["t"], **e["drones"][a.drone]}
                if e.get("ev") == "topology":
                    airborne = a.drone in (e.get("airborne") or [])
                if e.get("ev") == "mission_end":
                    log(a.log, ev="gave_up", why="mission ended first", t_last=t_last)
                    return 1
            if t_start is not None and t_last is not None and t_last - t_start >= a.mission_t:
                if airborne or not a.require_airborne:
                    break
                if t_last - t_start >= a.mission_t + a.airborne_wait_s:
                    log(a.log, ev="gave_up", why="drone not airborne", t_last=t_last, last_state=last_state)
                    return 1
    pids = sitl_pids(sysid, a.drone)
    pids = [p for p in pids if p[1].rstrip("/").endswith(a.drone)] or pids
    if len(pids) != 1:
        log(a.log, ev="refused", why=f"expected one arducopter for sysid {sysid}, found {len(pids)}", pids=pids)
        return 1
    pid, cwd, cmd = pids[0]
    os.kill(pid, signal.SIGKILL)
    log(a.log, ev="killed", drone=a.drone, sysid=sysid, pid=pid, cwd=cwd, cmd=cmd,
        runner_t=t_last, mission_t=round(t_last - t_start, 3), airborne=airborne, last_state=last_state)
    time.sleep(2)
    alive = os.path.exists(f"/proc/{pid}")
    log(a.log, ev="check", pid_alive=alive, others=len(sitl_pids(sysid, a.drone)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
