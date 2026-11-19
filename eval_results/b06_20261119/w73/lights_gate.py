"""B06 step 4 (W7.3) gate, twin: the five compliance lights over one whole undisturbed console run (sampled every 30 s
of mission time, all must stay green), and at the end each number against `cdawn/eval/metrics.py` run on the same run's
logs: closest pair (`mission_end.min_sep_m`), separation violations, geofence exits, longest sortie, reports inside
the deadline. The red side is `tests/test_server_uavsim.py` (a log built to break each rule).

    python eval_results/b06_20261119/w73/lights_gate.py --out runs/b06_w73 --seed 3 [--rcomm 100]
"""
import argparse
import json
import sys
import threading
from pathlib import Path

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root))
from cdawn.eval.metrics import LiveMetrics  # noqa: E402
from cdawn.server import app as server  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--seed", type=int, default=3)
ap.add_argument("--rcomm", type=float, default=None)
a = ap.parse_args()

c = server.Controller.__new__(server.Controller)
c.lock = threading.RLock()
c.speed, c.paused, c.judge_view, c.sim, c.metrics = 4.0, True, False, None, None
c.log, c.seq, c._ei, c._ji, c.metric_cache, c.sitrep_cache, c.t_metrics = [], 0, 0, 0, {}, {}, -1e9
c.cfg = {"scenario": server.DEFAULT_SCENARIO, "seed": a.seed, "fleet": None,
         "params": {"R_COMM": a.rcomm} if a.rcomm else {}, "log_dir": a.out}
c.reset(c.cfg)
s = c.sim
samples, red = [], []
end = s.duration
every = int(round(30.0 / s.dt))
k = 0
while s.t < end:
    s.step()
    k += 1
    if s.conveyor is not None and s.conveyor.last_landing_s() is not None:
        end = max(s.duration, s.conveyor.last_landing_s() + 30.0)
    if k % every == 0:
        c._ingest()
        L = c.slow_payload()["compliance"]
        samples.append({"t": round(s.t, 1), "lights": {x["key"]: [x["ok"], x["value"]] for x in L}})
        red += [{"t": round(s.t, 1), **x} for x in L if x["ok"] is False]
c._ingest()
final = {x["key"]: x for x in c.slow_payload()["compliance"]}
flying_at_end = sum(1 for v in s.vehicles.values() if v.sortie_start is not None)
s.finish()
ev = [json.loads(x) for x in (s.run_dir / "events.jsonl").read_text().splitlines()]
jp = s.run_dir / "judge.jsonl"
jg = [json.loads(x) for x in jp.read_text().splitlines()] if jp.exists() else []
sc = s.sc
lm = LiveMetrics(sc.section("scoring"), list(sc.get("sites.types")), sc.num("comms.report_deadline_s"))
for r in jg:
    lm.judge(r)
for e in ev:
    lm.event(e)
m = lm.summary()
rows = [
    ("closest airborne pair (m)", round(final["sep"]["num"]["min_sep_m"], 2), lm.min_sep),
    ("separation violations", final["sep"]["num"]["events"], m["separation_violations"]),
    ("geofence exits", final["fence"]["num"]["exits"], m["geofence_exits"]),
    ("longest sortie (s)", round(final["sortie"]["num"]["longest_s"], 1), m["longest_sortie_s"]),
    ("reports with image inside the deadline", final["report"]["num"]["in_deadline"], m["in_deadline"]),
]
out = {"seed": a.seed, "fleet": len(s.vehicles), "r_comm": s.live.r_comm_m, "run_dir": Path(a.out).name,
       "samples": len(samples), "red_samples": red, "all_green": not red and all(x["ok"] is not False for x in final.values()),
       "drones_flying_at_end": flying_at_end,
       "final": {k: {"ok": v["ok"], "value": v["value"], "num": v["num"]} for k, v in final.items()},
       "vs_metrics_py": [{"what": w, "light": x, "metrics_py": y, "equal": x == y} for w, x, y in rows]}
Path(a.out, "lights_gate.json").write_text(json.dumps({**out, "timeline": samples}, indent=1))
print(json.dumps(out, indent=1))
