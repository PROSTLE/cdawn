"""B05 review of 08 I35: the GCS's view at 330.8 s of the blackout set's flight `blk_late` seed 1 at R_COMM 100 (vary),
0.8 s after the bit-error rate of 1 ends: drones heard, drones steady, and uav_9 (taken for lost; its last telemetry
before its launch on entry 10). On I35 merged with 07 D195 a spare was ordered over entry 10 at that moment.
    python eval_results/i35_20261121/b05_merge/steady_at_330.py <code root>"""
import sys
sys.path.insert(0, sys.argv[1])
from cdawn.eval import batch
TR = [{"t": 200.0, "cmd": "set_param", "name": "ber", "value": 1.0}, {"t": 330.0, "cmd": "set_param", "name": "ber", "value": 0.0}]
job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": "blk_late", "schedule": TR, "fleet": 19, "params": {"R_COMM": 100.0},
       "overrides": {"policy": {"mode": "conveyor"}}, "log_dir": None, "use_tuned": False, "vary": True}
sim = batch.make_sim(job); sch = sorted(batch.vary_schedule(TR, 1), key=lambda s: s["t"]); k = 0; g = sim.gcs
while sim.t < 331.0:
    while k < len(sch) and sim.t >= sch[k]["t"]:
        batch._apply(sim, sch[k]); k += 1
    sim.step()
    if abs(sim.t - 330.8) < 0.05:
        s = g.turns.s; view = g.turns.view(s); t = sim.t
        heard = {f.sysid for f in g.fleet.values() if f.tel is not None and t - f.t_tel <= g.hb_timeout}
        steady = {f.sysid for f in g.fleet.values() if f.sysid in heard and t - g._heard_from.get(f.name, t) >= g.bridge_wait}
        f9 = next(f for f in g.fleet.values() if f.name == "uav_9")
        print("t", round(t,1), "heard", len(heard), "steady", len(steady), sorted(steady))
        print("uav_9 lost", f9.lost, "t_tel", round(f9.t_tel,1), "entry", f9.tel.get("conv_entry"), "q", s.slot_q(t, 10), "owner(11)", view.owner(11), "fleet", len(g.fleet))
