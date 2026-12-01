"""Replay a finished `uavsim` flight in the console, faster than it flew (demo video; display only).

The console's `uavsim` mode tails a runner's live `events.jsonl` from its first line (`cdawn/server/uavsim_source.py`).
This tool writes a finished flight's log back out line by line, paced by each record's simulation time `t` divided by
`--speed`, into a fresh folder, and answers on a panel port so the console picks `uavsim` mode. Every position on
screen is one the `uavsim` flight logged; nothing is simulated or changed. Panel commands are refused (HTTP 409): the
flight already happened. Press Enter in this terminal to pause or resume.

    python tools/replay_uavsim.py eval_results/uavsim_q_1km_20261127/q1 --speed 30 --console
    python tools/replay_uavsim.py <run folder or events.jsonl[.gz]> --speed 20 --from 850   # jump to mission 850 s

`--console` also starts the console (`python -m cdawn.server`) on `--console-port` with the two variables it needs;
without it the tool prints the command. Output goes under `runs/replay/` (gitignored).
"""

from __future__ import annotations

import argparse
import gzip
import http.server
import json
import os
import select
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def find_log(src: Path) -> Path:
    if src.is_file():
        return src
    for name in ("events.jsonl", "events.jsonl.gz"):
        if (src / name).exists():
            return src / name
    sys.exit(f"no events.jsonl or events.jsonl.gz in {src}")


def read_lines(log: Path) -> list[str]:
    opener = gzip.open if log.suffix == ".gz" else open
    with opener(log, "rt", encoding="utf-8") as f:
        return [ln.rstrip("\n") for ln in f if ln.strip()]


def mission_zero(recs: list[dict]) -> float | None:
    """Mission time 0 by the console's own rule (`UavsimController._take`): the runner's `t_start` in its
    `conveyor_schedule` record, else the last `drone_ready`."""
    t0 = None
    for e in recs:
        if e.get("ev") == "drone_ready" and e.get("t") is not None:
            t0 = max(t0 or e["t"], e["t"])
        elif e.get("ev") == "conveyor_schedule" and "t_start" in e:
            t0 = float(e["t_start"])
    return t0


def wait_for_world(port: int, limit_s: float = 1800.0) -> bool:
    """Block until the console sends its `init` (the 3D world). In `uavsim` mode the console builds that world from a
    twin `Simulation` of the run's scenario when the first page connects (`UavsimController._ensure_static`; seconds
    since 07 D269); a replay paced before it is ready plays to an empty screen."""
    from websockets.sync.client import connect
    t_end = time.monotonic() + limit_s
    while time.monotonic() < t_end:
        try:
            with connect(f"ws://127.0.0.1:{port}/ws", max_size=None, open_timeout=5) as w:
                while time.monotonic() < t_end:
                    msg = w.recv(timeout=t_end - time.monotonic())
                    if isinstance(msg, str) and '"type": "init"' in msg[:200]:
                        return True
        except Exception:                                   # console still starting, or the wait timed out
            time.sleep(2.0)
    return False


class Refuse(http.server.BaseHTTPRequestHandler):
    def do_POST(self):                                      # noqa: N802 (http.server's name)
        body = json.dumps({"queued": False, "error": "replay: this flight already happened"}).encode()
        self.send_response(409)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_GET = do_POST

    def log_message(self, *a):
        pass


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run", type=Path, help="a uavsim run folder (with events.jsonl or .gz) or the log file itself")
    ap.add_argument("--speed", type=float, default=30.0, help="simulation seconds per wall second (default 30)")
    ap.add_argument("--from", dest="start", type=float, default=0.0,
                    help="mission time (s) to start playing from; everything before it is written at once")
    ap.add_argument("--out", type=Path, help="replay folder (default runs/replay/<run name>)")
    ap.add_argument("--panel-port", type=int, default=8791, help="port the console checks for a runner (default 8791)")
    ap.add_argument("--console", action="store_true", help="also start the console")
    ap.add_argument("--console-port", type=int, default=8781, help="console port with --console (default 8781)")
    a = ap.parse_args()

    log = find_log(a.run)
    lines = read_lines(log)
    recs = [json.loads(ln) for ln in lines]
    t0 = mission_zero(recs)
    times = [e["t"] for e in recs if isinstance(e.get("t"), (int, float))]
    if not times:
        sys.exit(f"{log}: no record has a simulation time `t`")
    t_play = (t0 if t0 is not None else times[0]) + a.start if a.start else times[0]

    name = a.run.name if a.run.is_dir() else a.run.parent.name
    out = a.out or ROOT / "runs" / "replay" / name
    out.mkdir(parents=True, exist_ok=True)
    (out / "replay.json").write_text(json.dumps({"speed": a.speed, "source": str(a.run)}), encoding="utf-8")  # the badge
    dst = out / "events.jsonl"
    dst.write_text("", encoding="utf-8")
    src_dir = log.parent
    if (src_dir / "mission_log").is_dir() and not (out / "mission_log").exists():
        shutil.copytree(src_dir / "mission_log", out / "mission_log")     # the panel's mission-log download

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", a.panel_port), Refuse)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    env = {"CDAWN_UAVSIM_RUN": str(out), "CDAWN_UAVSIM_PANEL": str(a.panel_port)}
    console = None
    if a.console:
        console = subprocess.Popen([sys.executable, "-m", "cdawn.server"], cwd=ROOT,
                                   env={**os.environ, **env, "CDAWN_PORT": str(a.console_port)})
        print(f"console starting on http://127.0.0.1:{a.console_port}")
    else:
        print("start the console with:\n  " + " ".join(f"{k}={v}" for k, v in env.items()) + " python -m cdawn.server")
    span = (times[-1] - t_play) / a.speed
    print(f"replaying {log} ({len(lines)} records, sim {times[0]:.1f}-{times[-1]:.1f} s, mission 0 at "
          f"{t0 if t0 is not None else float('nan'):.1f} s) from sim {t_play:.1f} s at x{a.speed:g}: "
          f"about {span / 60:.1f} wall min. Enter pauses / resumes, Ctrl-C stops.", flush=True)

    interactive = sys.stdin.isatty()
    paused, t_last = False, None
    pre = [i for i, e in enumerate(recs) if not (isinstance(e.get("t"), (int, float)) and e["t"] > t_play)]
    n_pre = pre[-1] + 1 if pre else 0                        # the log is in time order: everything up to t_play
    try:
        with open(dst, "a", encoding="utf-8") as f:
            f.write("".join(ln + "\n" for ln in lines[:n_pre]))
            f.flush()
            if console is not None:
                print("waiting for the console to build the 3D world ...", flush=True)
                if not wait_for_world(a.console_port):
                    sys.exit("the console never sent its world; see its output above")
                print(f"world ready: open or reload http://127.0.0.1:{a.console_port}", flush=True)
            if interactive:
                input("press Enter to start playing (start your screen recording first) ")
            else:
                time.sleep(3.0)
            wall0, sim0 = time.monotonic(), t_play
            for ln, e in zip(lines[n_pre:], recs[n_pre:]):
                t = e.get("t")
                if isinstance(t, (int, float)) and t > t_play:
                    t_last = max(t_last or t, t)
                    while True:
                        if interactive and select.select([sys.stdin], [], [], 0)[0]:
                            sys.stdin.readline()
                            paused = not paused
                            print("paused" if paused else "playing", flush=True)
                            if not paused:
                                wall0, sim0 = time.monotonic(), t_last
                        if paused:
                            time.sleep(0.05)
                            continue
                        wait = (t_last - sim0) / a.speed - (time.monotonic() - wall0)
                        if wait <= 0:
                            break
                        time.sleep(min(wait, 0.05))
                f.write(ln + "\n")
                f.flush()
        print("replay done: the console keeps the last frame; Ctrl-C to stop", flush=True)
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        srv.shutdown()
        if console is not None:
            console.terminate()


if __name__ == "__main__":
    main()
