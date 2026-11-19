"""B06 step 2, twin gate in a browser: B05's fake fleet (the real runner and inject.py on fake ArduCopters,
tests/test_uavsim_conveyor_hook.py) flown live, slowed to about real time so the console tails a log that grows.

    python eval_results/b06_20261119/u13/fake_live.py --out runs/b06_u13 --port 8790 [--rtf 1.0]
"""
import argparse
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root))
from cdawn.backends.uavsim.inject import Injector  # noqa: E402
from tests.test_uavsim_conveyor_hook import _runner  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--port", type=int, required=True)
ap.add_argument("--rtf", type=float, default=1.0, help="simulation s per wall s")
ap.add_argument("--duration", type=float, default=1200.0)
a = ap.parse_args()
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
(out / "params.yaml").write_text("R_SAFE: 20\nR_COMM: 100\nT_MAX_BATTERY: 10\n", encoding="utf-8")
r, m, _ = _runner(str(out / "params.yaml"), out)
r.connect()
r.injector = Injector(r, [], t0=r.t_start)
port = r.injector.serve(a.port)
r.rec.event({"t": r.t, "ev": "panel_listening", "port": port})
print(f"fake runner: log {out / 'run' / 'events.jsonl'}, panel 127.0.0.1:{port}", flush=True)
w0, s0 = time.monotonic(), r.t
try:
    while r.t < r.t_start + a.duration:
        r.step()
        lag = (r.t - s0) / a.rtf - (time.monotonic() - w0)
        if lag > 0:
            time.sleep(lag)
finally:
    r.injector.close()
    r.finish("duration")
