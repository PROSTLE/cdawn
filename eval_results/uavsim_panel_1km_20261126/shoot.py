"""Full-window screenshots of the console (1920x1080, no browser bars) from headless Chrome over the DevTools port.
    python shoot.py <out-prefix> [--wait 25] [--every 0] [--count 1] [--click-map] [--url http://localhost:8767/ (an ssh tunnel to the console)]
"""
import argparse, asyncio, base64, json, os, subprocess, tempfile, time, urllib.request

import websockets

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


async def cdp(ws, i, method, params=None):
    await ws.send(json.dumps({"id": i, "method": method, "params": params or {}}))
    while True:
        m = json.loads(await ws.recv())
        if m.get("id") == i:
            return m.get("result", {})


async def main(a):
    prof = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(__file__)))
    p = subprocess.Popen([CHROME, "--headless=new", f"--user-data-dir={prof}", "--remote-debugging-port=9333",
                          "--hide-scrollbars", "--window-size=1920,1080", "--use-angle=swiftshader",
                          "--enable-unsafe-swiftshader", "about:blank"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        tab = None
        for _ in range(150):
            try:
                tabs = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json"))
                tab = next(t for t in tabs if t["type"] == "page"); break
            except Exception:
                time.sleep(0.2)
        async with websockets.connect(tab["webSocketDebuggerUrl"], max_size=None) as ws:
            n = 1
            await cdp(ws, n, "Emulation.setDeviceMetricsOverride",
                      {"width": 1920, "height": 1080, "deviceScaleFactor": a.scale, "mobile": False}); n += 1
            await cdp(ws, n, "Page.navigate", {"url": a.url}); n += 1
            await asyncio.sleep(a.wait)
            if a.click_map:
                await cdp(ws, n, "Runtime.evaluate", {"expression":
                    "[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Map')?.click()"}); n += 1
                await asyncio.sleep(3)
            async def ev(expr):
                nonlocal n
                n += 1
                return ((await cdp(ws, n, "Runtime.evaluate", {"expression": expr, "returnByValue": True})).get("result") or {}).get("value")
            async def shot(tag):
                nonlocal n
                if not await ev("document.body.classList.contains('uavsim')"):   # never save a twin page by mistake
                    print(time.strftime('%H:%M:%SZ', time.gmtime()), "NOT the uavsim console: shot skipped", flush=True)
                    return
                n += 1
                r = await cdp(ws, n, "Page.captureScreenshot", {"format": "png"})
                clk = await ev("document.getElementById('clock').textContent")
                out = f"{a.prefix}_{tag}_{clk.replace(':', '').replace('+', '')}.png"
                open(out, "wb").write(base64.b64decode(r["data"]))
                print(time.strftime('%H:%M:%SZ', time.gmtime()), out, flush=True)
            async def view(name):
                await ev(f"[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='{name}')?.click()")
                await asyncio.sleep(3)
            def secs(c):
                try:
                    h = c.replace('T+', '').split(':'); return sum(int(x) * 60 ** i for i, x in enumerate(reversed(h)))
                except Exception:
                    return -1
            if a.log_cat:   # filter the panel log, e.g. to 'disturbance' so the switch-off entry is on screen
                await ev(f"document.querySelector('button[data-cat=\"{a.log_cat}\"]')?.click()")
                await asyncio.sleep(2)
            if a.at:
                for target in [float(x) for x in a.at.split(',')]:
                    while secs(await ev("document.getElementById('clock').textContent") or '') < target:
                        await asyncio.sleep(2)
                    await view('3D'); await shot('3d')
                    await view('Map'); await shot('map')
                    await view('3D')
                return
            for k in range(a.count):
                r = await cdp(ws, n, "Page.captureScreenshot", {"format": "png"}); n += 1
                t = await cdp(ws, n, "Runtime.evaluate", {"expression":
                    "document.querySelector('#clock, .clock, [id*=clock]')?.textContent || ''"}); n += 1
                out = f"{a.prefix}_{time.strftime('%H%M%S', time.gmtime())}Z.png"
                open(out, "wb").write(base64.b64decode(r["data"]))
                print(out, (t.get('result') or {}).get('value', ''), flush=True)
                if k + 1 < a.count:
                    await asyncio.sleep(a.every)
    finally:
        p.terminate()
        p.wait(timeout=20)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("prefix")
    ap.add_argument("--url", default="http://localhost:8767/")
    ap.add_argument("--wait", type=float, default=25)
    ap.add_argument("--every", type=float, default=0)
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--scale", type=float, default=1)
    ap.add_argument("--click-map", action="store_true")
    ap.add_argument("--log-cat", default="", help="click this panel log filter (data-cat) before shooting")
    ap.add_argument("--at", default="", help="mission seconds, comma-separated: 3D + Map shots at each")
    asyncio.run(main(ap.parse_args()))
