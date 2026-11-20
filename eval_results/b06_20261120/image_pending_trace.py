"""Why the console's report card for marker 2 says "image pending" (the user's console run of 2026-11-20,
runs/uavsim_forest_500_s2011531018_20261120T232124): the same twin run re-flown from its seed with the panel's commands
at their logged times, tracing the report `uav_4:2:404.0` through the radio: chunks delivered, chunks still queued,
when the GCS's plans list marker 2 (the agent's acknowledgement) and when the agent re-sends.
    python eval_results/b06_20261120/image_pending_trace.py <the run's events.jsonl>"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from cdawn.server.app import console_run  # noqa: E402
from cdawn.twin.sim import Simulation  # noqa: E402

log = [json.loads(x) for x in Path(sys.argv[1]).read_text().splitlines()]
prov = log[0]
cmds = [(e["t"], e["name"], e["value"]) for e in log if e.get("ev") == "disturbance" and e.get("kind") == "param"]
run = console_run({"scenario": prov["scenario"], "seed": prov["seed"], "fleet": prov["fleet"], "params": {}})
s = Simulation(prov["scenario"], seed=run["seed"], fleet=run["fleet"], overrides=run["overrides"], log_dir=False)
KEY, DRONE = "uav_4:2:404.0", "uav_4"
got, sends = set(), []
orig_cb = s.net.delivered_cb


def cb(pkt, t_rx):
    if pkt.kind == "image" and (pkt.payload or {}).get("key") == KEY:
        got.add(pkt.payload["chunk"])
    return orig_cb(pkt, t_rx)


s.net.delivered_cb = cb
ag = s.agents[DRONE]
orig_send = ag._send_report
ag._send_report = lambda rep, t: (sends.append((round(t, 1), rep["key"])), orig_send(rep, t))[1]
out, last, acked_t, det = [], None, None, None
while s.t < 800.0:
    while cmds and abs(cmds[0][0] - s.t) < 1e-6:
        _, name, value = cmds.pop(0)
        s.set_param(name, value)
        out.append(f"{s.t:7.1f}  panel: {name} = {value}")
    s.step()
    if det is None and any(e.get("key") == KEY for e in s.rec.events if e.get("ev") == "detection"):
        det = s.t
        out.append(f"{s.t:7.1f}  detection {KEY} (the same key as the console run: reproduced)")
    queued = sum(1 for q in s.net.queues.values() for p in q if p.kind == "image" and (p.payload or {}).get("key") == KEY)
    unacked = any(u["key"] == KEY for u in ag.unacked)
    if acked_t is None and det is not None and not unacked:
        acked_t = s.t
        out.append(f"{s.t:7.1f}  {DRONE} drops it from its unacked list (2 in its known_ids: {2 in ag.known_ids})")
    row = (len(got), queued, unacked)
    if det is not None and row != last:
        out.append(f"{s.t:7.1f}  chunks delivered {len(got)} of 16, image chunks still queued {queued}, unacked {unacked}")
        last = row
if det is None:
    out.append("detection not reproduced: the trace does not apply")
out.append(f"re-sends of {KEY} by {DRONE}: {[t for t, k in sends if k == KEY]}")
out.append(f"image complete at the GCS for {KEY}: {len(got) == 16}")
print("\n".join(out))
