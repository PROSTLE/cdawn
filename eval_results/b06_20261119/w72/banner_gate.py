"""B06 step 3 (W7.2) gate, twin: switch a drone off from the console, read the banner's recovery figure as the console
sends it while the run goes on, and at the end compare it with `cdawn/eval/metrics.py` run afterwards on the same run's
`events.jsonl` (`from_logs`). Equal, not recomputed differently: the console sends `LiveMetrics.conveyor_losses()`.

    python eval_results/b06_20261119/w72/banner_gate.py --out runs/b06_w72 --seed 3 --t-off 700 [--slot-kind link]
"""
import argparse
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root))
from cdawn.eval.metrics import from_logs  # noqa: E402
from cdawn.server import app as server  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--seed", type=int, default=3)
ap.add_argument("--t-off", type=float, default=700.0, help="mission s at which the drone is switched off")
ap.add_argument("--slot-kind", choices=("link", "search"), default="link")
ap.add_argument("--rcomm", type=float, default=None)
a = ap.parse_args()

c = server.Controller.__new__(server.Controller)          # no background thread: this script steps the twin
import threading  # noqa: E402
c.lock = threading.RLock()
c.speed, c.paused, c.judge_view, c.sim, c.metrics = 4.0, True, False, None, None
c.log, c.seq, c._ei, c._ji, c.metric_cache, c.sitrep_cache, c.t_metrics = [], 0, 0, 0, {}, {}, -1e9
c.cfg = {"scenario": server.DEFAULT_SCENARIO, "seed": a.seed, "fleet": None,
         "params": {"R_COMM": a.rcomm} if a.rcomm else {}, "log_dir": a.out}
c.reset(c.cfg)
s = c.sim
while s.t < a.t_off:
    s.step()
victim = None
while victim is None:
    s.step()
    for n, v in s.vehicles.items():
        w = s._slot_of(n)
        if v.status == "ok" and w.get("phase") == "station" and w.get("slot_kind") == a.slot_kind:
            victim = n
            break
c._ingest()
res = c.command({"cmd": "fail_uav", "name": victim})
assert res.get("ok"), res
timeline = []
end = s.duration
while s.t < end:
    s.step()
    if s.conveyor is not None and s.conveyor.last_landing_s() is not None:   # fly until all are home, as the batches
        end = max(s.duration, s.conveyor.last_landing_s() + 30.0)
    if int(s.t / s.dt) % int(60.0 / s.dt) == 0:
        c._ingest()
        lo = c.slow_payload()["losses"]
        timeline.append({"t": round(s.t, 1), "banner": lo[0] if lo else None})
c._ingest()
live = c.slow_payload()["losses"]
s.finish()
ev = [json.loads(x) for x in (s.run_dir / "events.jsonl").read_text().splitlines()]
jg = [json.loads(x) for x in (s.run_dir / "judge.jsonl").read_text().splitlines()] if (s.run_dir / "judge.jsonl").exists() else []
sc = s.sc
post = from_logs(ev, jg, sc.section("scoring"), list(sc.get("sites.types")), sc.num("comms.report_deadline_s"))
out = {"seed": a.seed, "victim": victim, "t_off": a.t_off, "slot_kind": a.slot_kind, "fleet": len(s.vehicles),
       "r_comm": s.live.r_comm_m, "run_dir": str(Path(a.out).name), "banner_at_end": live,
       "metrics_py_conveyor_losses": post["conveyor_losses"], "equal": live == post["conveyor_losses"],
       "timeline": timeline}
print(json.dumps({k: v for k, v in out.items() if k != "timeline"}, indent=1))
Path(a.out, "banner_gate.json").write_text(json.dumps(out, indent=1))
