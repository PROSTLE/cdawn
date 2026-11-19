"""B05 step 2: metrics.py's 07 D121 recovery on a uavsim runner log, fed as B06's console feeds it (uavsim_source._take:
mission time = runner time - the runner's conveyor_schedule t_start).   python recovery.py <events.jsonl>"""
import json, sys
from cdawn.config import load_scenario
from cdawn.eval.metrics import LiveMetrics
ev = [json.loads(l) for l in open(sys.argv[1])]
t0 = next(e["t_start"] for e in ev if e.get("ev") == "conveyor_schedule" and "t_start" in e)
sc = None; m = None
for e in ev:
    if e.get("ev") == "provenance":
        sc = load_scenario(e["scenario"])
        m = LiveMetrics(sc.section("scoring"), list(sc.get("sites.types")), sc.num("comms.report_deadline_s"))
        continue
    if m is not None and e.get("ev") != "drone_ready":
        m.event({**e, "t": e["t"] - t0} if "t" in e else e)
s = m.summary()
print("conveyor_losses", json.dumps(m.conveyor_losses())[:600])
for k, v in s.items():
    if any(w in k for w in ("recover", "loss", "fail", "connect", "inside", "found")):
        print(k, json.dumps(v)[:400])
