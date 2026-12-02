"""Record console takes for the demo video (docs/DEMO_VIDEO.md; display only, nothing here changes a flight).

One take = one `tools/replay_uavsim.py` replay of a finished `uavsim` flight from `--from` at `--speed`, shown in the
console and captured from Chromium (new headless mode, GPU WebGL) at 1920x1080 with the DevTools screencast (JPEG frames with timestamps).
The replay runs on a pseudo-terminal, so this script presses its Enter exactly when the capture starts: frame time 0 is
the replay's first played record. A `twin` take records the twin console (`python -m cdawn.server`) instead.

    python tools/record_demo.py shots.json --only 6a_map      # takes are listed in a JSON file, see `Take`

Each take in the JSON list: {"name", "from", "speed", "seconds", "layout", "actions": [[t, "cmd", arg], ...]}.
layout: "cinema" (the console's own Cinema view), "map" (Map, side panels hidden), "split" (the centre view only,
1152 px wide on the left, for a 60/40 split with a graph) or "full" (the whole console). Commands: view (3d|map),
cam (overview|top|orbit|auto), follow (drone number), shot (chase|lead|orbit|top|flyby), cinema (on|off), zoom (factor),
key (a key), click (CSS selector), drag ([range selector, from, to] as fractions), type ([selector, text]),
move (selector), js (code), wait (seconds, setup only), pause / play (the replay's Enter).
Frames go to <out>/<name>/NNNNN.jpg with index.json (time of each frame in seconds from the start of play).
Needs `pip install playwright` (its Chromium) in the Python that runs this; the replay and the console run in the
project's virtualenv (`--venv-python`).
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import pty
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W, H, SPLIT_W = 1920, 1080, 1152

# Recording-only layout: hides controls a viewer should not read as part of the picture; the console's code is unchanged.
CSS = {
    "common": """
      .viewbar, .toast, .scenestat, #banner-x { display: none !important; }
      body.cinema .lower3 { top: calc(9% + 18px); bottom: auto; }
      * { cursor: none !important; }
      .rec-cursor { position: fixed; z-index: 99999; width: 22px; height: 22px; margin: -11px 0 0 -11px; border-radius: 50%;
        border: 2px solid #fff; background: rgba(57,135,229,.45); box-shadow: 0 0 0 1px rgba(0,0,0,.5); pointer-events: none;
        transition: transform .12s; }
      .rec-cursor.down { transform: scale(.7); background: rgba(57,135,229,.85); }
    """,
    "map": """
      body .col-left, body .col-right, body .scorecard, body .lights, body .viewmode { display: none !important; }
      body .shell { grid-template-columns: minmax(0, 1fr) !important; padding: 0 !important; }
      body .viewport { border: 0 !important; border-radius: 0 !important; }
    """,
    "cinema": "",
    "full": "",
}
CSS["split"] = (
    "body .col-left, body .col-right, body .scorecard, body .lights, body .viewmode, body .phases { display: none !important; }\n"
    f"body .shell {{ grid-template-columns: {SPLIT_W}px !important; padding: 0 !important; }}\n"
    f"body .topbar {{ width: {SPLIT_W}px !important; }}\n"
    "body .viewport { border: 0 !important; border-radius: 0 !important; }\n"
    "body.cinema .viewport::before, body.cinema .viewport::after { display: none !important; }\n"
    "body.cinema .lower3 { top: 18px; }\n"
)

CURSOR_JS = """
addEventListener('DOMContentLoaded', () => {
  const c = document.createElement('div'); c.className = 'rec-cursor'; c.style.display = 'none'; document.body.appendChild(c);
  addEventListener('mousemove', (e) => { c.style.display = ''; c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true);
  addEventListener('mousedown', () => c.classList.add('down'), true); addEventListener('mouseup', () => c.classList.remove('down'), true);
});
"""


class Replay:
    """`tools/replay_uavsim.py --console` on a pseudo-terminal: wait for its world, press Enter to play or pause."""

    def __init__(self, py: str, run: str, start: float, speed: float, port: int, panel: int, out: Path):
        self.master, slave = pty.openpty()
        cmd = [py, "tools/replay_uavsim.py", run, "--speed", str(speed), "--from", str(start), "--console",
               "--console-port", str(port), "--panel-port", str(panel), "--out", str(out)]
        self.proc = subprocess.Popen(cmd, cwd=ROOT, stdin=slave, stdout=slave, stderr=slave, start_new_session=True)
        os.close(slave)
        self.lines: list[str] = []
        self.ready = threading.Event()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        buf = b""
        while True:
            try:
                chunk = os.read(self.master, 4096)
            except OSError:
                return
            if not chunk:
                return
            buf += chunk
            while b"\n" in buf:
                ln, buf = buf.split(b"\n", 1)
                s = ln.decode("utf-8", "replace").rstrip("\r")
                self.lines.append(s)
                if "world ready" in s:
                    self.ready.set()

    def enter(self) -> None:
        os.write(self.master, b"\n")

    def stop(self) -> None:
        """SIGINT to the replay only (by PID); its own `finally` stops the console it started."""
        if self.proc.poll() is None:
            kids = subprocess.run(["pgrep", "-P", str(self.proc.pid)], capture_output=True, text=True).stdout.split()
            self.proc.send_signal(signal.SIGINT)
            try:
                self.proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self.proc.kill()
            for k in kids:                                     # the console child, if it outlived its parent
                try:
                    os.kill(int(k), signal.SIGTERM)
                except (ProcessLookupError, ValueError):
                    pass


async def act(page, cmd: str, arg, replay: Replay | None) -> None:
    if cmd == "view":
        await page.evaluate("(v) => document.querySelector(`#viewmode button[data-view=${v}]`).click()", arg)
    elif cmd == "cam":
        await page.evaluate("(m) => document.querySelector(`#cambar button[data-cam=${m}]`).click()", arg)
    elif cmd == "follow":
        await page.evaluate("""(n) => { const S = window.cdawn.S;
            const name = S.st.drones.map((d) => d.name).find((x) => new RegExp(`(^|_)${n}$`).test(x));
            S.sel = name; document.querySelector('#cambar button[data-cam=follow]').click(); }""", str(arg))
    elif cmd == "shot":
        await page.evaluate("(s) => { const d = window.cdawn.director; d.auto = false; d.setShot(s, {cut: true}); }", arg)
    elif cmd == "zoom":
        await page.evaluate("(z) => { window.cdawn.director.zoom = z; }", arg)
    elif cmd == "cinema":
        on = await page.evaluate("() => document.body.classList.contains('cinema')")
        if on != (arg == "on"):
            await page.keyboard.press("c")
    elif cmd == "key":
        await page.keyboard.press(arg)
    elif cmd == "click":
        box = await page.locator(arg).first.bounding_box()
        await page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=12)
        await asyncio.sleep(0.25)
        await page.mouse.down(); await asyncio.sleep(0.08); await page.mouse.up()
    elif cmd == "drag":                                        # [selector, fraction from, fraction to]: a range thumb
        sel, f0, f1 = arg
        box = await page.locator(sel).first.bounding_box()
        y = box["y"] + box["height"] / 2
        x0, x1 = box["x"] + 8 + (box["width"] - 16) * f0, box["x"] + 8 + (box["width"] - 16) * f1
        await page.mouse.move(x0, y, steps=12); await asyncio.sleep(0.2)
        await page.mouse.down(); await page.mouse.move(x1, y, steps=25); await asyncio.sleep(0.1); await page.mouse.up()
    elif cmd == "dragv":                                        # [range selector, target value or JS expression]
        sel, target = arg
        loc = page.locator(sel).first
        if isinstance(target, str):
            target = await page.evaluate(target)
        lo, hi, cur = await loc.evaluate("(e) => [Number(e.min), Number(e.max), Number(e.value)]")
        box = await loc.bounding_box()
        y = box["y"] + box["height"] / 2
        px = lambda v: box["x"] + 8 + (box["width"] - 16) * (v - lo) / (hi - lo)
        await page.mouse.move(px(cur), y, steps=14); await asyncio.sleep(0.25)
        await page.mouse.down(); await page.mouse.move(px(target), y, steps=30); await asyncio.sleep(0.15)
        await page.mouse.up()
        for _ in range(12):                                     # a step off: nudge with the arrow keys
            v = await loc.evaluate("(e) => Number(e.value)")
            if abs(v - target) < 1e-9:
                break
            await page.keyboard.press("ArrowRight" if v < target else "ArrowLeft")
            await asyncio.sleep(0.15)
    elif cmd == "type":                                         # [selector, text]: click a box, type, Enter
        sel, text = arg
        box = await page.locator(sel).first.bounding_box()
        await page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=12)
        await page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, click_count=3)
        await page.keyboard.type(text, delay=90); await page.keyboard.press("Enter")
    elif cmd == "move":
        box = await page.locator(arg).first.bounding_box()
        await page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=15)
    elif cmd == "js":
        await page.evaluate(arg)
    elif cmd == "wait":
        await asyncio.sleep(float(arg))
    elif cmd in ("pause", "play") and replay is not None:
        replay.enter()
    else:
        raise ValueError(f"unknown command {cmd}")


async def record(take: dict, a, pw) -> None:
    name, out = take["name"], Path(a.out) / take["name"]
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("*.jpg"):
        f.unlink()
    replay = None
    if take.get("twin"):
        url = take["url"]
    else:
        replay = Replay(a.venv_python, a.run, take["from"], take["speed"], a.port, a.panel, Path(a.out) / "_replay")
        url = f"http://127.0.0.1:{a.port}/"
    # Chrome's new headless mode: no window or browser chrome, exactly W x H, WebGL on the GPU (ANGLE Metal on a Mac)
    browser = await pw.chromium.launch(headless=True, channel="chromium",
                                       args=["--use-angle=metal", "--enable-gpu", "--ignore-gpu-blocklist", "--hide-scrollbars"])
    try:
        ctx = await browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
        await ctx.add_init_script("try { localStorage.setItem('cdawn.labelmode', 'compact'); } catch (e) {}")
        if take.get("cursor"):
            await ctx.add_init_script(CURSOR_JS)
        page = await ctx.new_page()
        if replay is not None:
            print(f"[{name}] waiting for the replay's world ...", flush=True)
            t_end = time.monotonic() + 600
            while not replay.ready.is_set():
                if replay.proc.poll() is not None or time.monotonic() > t_end:
                    sys.exit(f"replay failed:\n" + "\n".join(replay.lines[-30:]))
                await asyncio.sleep(0.5)
        await page.goto(url)
        await page.wait_for_function("() => window.cdawn && window.cdawn.S.init && window.cdawn.S.st && window.cdawn.S.st.drones", timeout=600_000)
        await page.add_style_tag(content=CSS["common"] + CSS.get(take.get("layout", "full"), ""))
        await asyncio.sleep(take.get("settle", 3.0))
        acts = sorted(take.get("actions", []), key=lambda x: x[0])
        for t, cmd, arg in [x for x in acts if x[0] < 0]:
            await act(page, cmd, arg, replay)
            await asyncio.sleep(0.4)
        await asyncio.sleep(take.get("presettle", 2.5))
        probe = await page.evaluate(take["probe"]) if take.get("probe") else None

        cdp = await ctx.new_cdp_session(page)
        frames: list[tuple[float, str]] = []

        def on_frame(p):
            ts = p["metadata"].get("timestamp") or time.time()
            fn = f"{len(frames):05d}.jpg"
            (out / fn).write_bytes(base64.b64decode(p["data"]))
            frames.append((ts, fn))
            asyncio.ensure_future(cdp.send("Page.screencastFrameAck", {"sessionId": p["sessionId"]}))

        cdp.on("Page.screencastFrame", on_frame)
        await cdp.send("Page.startScreencast", {"format": "jpeg", "quality": a.quality, "maxWidth": W, "maxHeight": H,
                                                "everyNthFrame": 1})
        await asyncio.sleep(0.6)
        t0 = time.time()
        if replay is not None and not take.get("no_play"):
            replay.enter()
        pending = [x for x in acts if x[0] >= 0]
        while time.time() - t0 < take["seconds"]:
            now = time.time() - t0
            while pending and pending[0][0] <= now:
                _, cmd, arg = pending.pop(0)
                asyncio.ensure_future(act(page, cmd, arg, replay))
            await asyncio.sleep(0.01)
        await cdp.send("Page.stopScreencast")
        await asyncio.sleep(0.3)
        idx = [{"t": round(ts - t0, 4), "file": fn} for ts, fn in frames]
        (out / "index.json").write_text(json.dumps({"take": take, "probe": probe, "frames": idx}, indent=0), encoding="utf-8")
        span = [f["t"] for f in idx if f["t"] >= 0]
        print(f"[{name}] {len(span)} frames over {take['seconds']} s ({len(span) / max(take['seconds'], 1e-9):.1f} fps)",
              flush=True)
        if replay is not None:
            (out / "replay_stdout.txt").write_text("\n".join(replay.lines), encoding="utf-8")
    finally:
        await browser.close()
        if replay is not None:
            replay.stop()


async def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("shots", type=Path, help="JSON list of takes")
    ap.add_argument("--only", nargs="*", help="take names to record (default all)")
    ap.add_argument("--run", default="eval_results/uavsim_q3h_20261202")
    ap.add_argument("--out", default=str(ROOT / "runs" / "demo_takes"))
    ap.add_argument("--port", type=int, default=8787, help="console port (never 8765: other sessions use it)")
    ap.add_argument("--panel", type=int, default=8797)
    ap.add_argument("--quality", type=int, default=92)
    ap.add_argument("--venv-python", default=str(ROOT / ".venv" / "bin" / "python"))
    a = ap.parse_args()
    takes = json.loads(a.shots.read_text())
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        for take in takes:
            if a.only and take["name"] not in a.only:
                continue
            await record(take, a, pw)


if __name__ == "__main__":
    asyncio.run(main())
