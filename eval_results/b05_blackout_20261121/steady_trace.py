"""B05 review of 07 D195: the GCS's view at 272.8 s and 274.6 s of the targeted set's flight `blk_trace` seed 2 at
`R_COMM` 50 (fleet 20, the seed varying the flight): the four owners of the missed entries 8-11, when the GCS first
heard each again (`_heard_from`), what each reports missed, and `bridge_wait_s`. On the branch's code the owners of
entries 9 and 10 were steady at 274.55 / 274.59 s and the owner of entry 11 only at 275.06 s, so at 274.8 s entries 10
and 9 were ordered with 11 not yet counted; no route was then found for 11 and both sat cut off beyond it.

    python eval_results/b05_blackout_20261121/steady_trace.py <code root>
"""
import sys, math
sys.path.insert(0, sys.argv[1])
from cdawn.eval import batch
sys.path.insert(0, sys.argv[1] + "/eval_results/b05_blackout_20261121")
TR = [{"t": 86.2, "cmd": "set_param", "name": "ber", "value": 1.0e-5},{"t": 127.6, "cmd": "set_param", "name": "ber", "value": 1.0},
      {"t": 256.6, "cmd": "set_param", "name": "ber", "value": 1.0e-2},{"t": 298.8, "cmd": "set_param", "name": "ber", "value": 0.0}]
job = {"scenario": "uavsim_forest_500", "seed": 2, "profile": "blk_trace", "schedule": TR, "fleet": 20, "params": {"R_COMM": 50.0},
       "overrides": {"policy": {"mode": "conveyor"}}, "log_dir": None, "use_tuned": False, "vary": True}
sim = batch.make_sim(job)
sch = sorted(batch.vary_schedule(TR, 2), key=lambda s: s["t"]); k = 0
g = sim.gcs
while sim.t < 275.2:
    while k < len(sch) and sim.t >= sch[k]["t"]:
        batch._apply(sim, sch[k]); k += 1
    sim.step()
    if 266 <= sim.t <= 275.2 and abs(sim.t*5 - round(sim.t*5)) < 1e-6 and round(sim.t,1) % 2 == 0.8 % 2:
        pass
    if abs(sim.t - 274.6) < 0.05 or abs(sim.t - 272.8) < 0.05:
        s = g.turns.s; view = g.turns.view(s)
        for f in g.fleet.values():
            if f.name in ("uav_7","uav_8","uav_9","uav_10"):
                tel = f.tel or {}
                print(round(sim.t,1), f.name, f.sysid, "lost", f.lost, "t_tel", round(f.t_tel,1), "heard_from", g._heard_from.get(f.name), "miss", tel.get("conv_missed"), "tag", tel.get("conv_tag") == s.tag, "own11", view.owner(11), "q11", s.slot_q(sim.t, 11), "state", tel.get("state"))
        print("bridge_wait", g.bridge_wait, "tried", {e: round(v,1) for e, v in g._bridge_tried.items() if e < 14})
