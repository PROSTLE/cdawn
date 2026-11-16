import sys, math, collections; sys.path.insert(0,'.')
import numpy as np
from cdawn.twin.sim import Simulation
from cdawn.autonomy import conveyor as cv
sim = Simulation("uavsim_forest_500", seed=1, fleet=18, log_dir=False, params_override={"R_COMM": 100.0},
                 overrides={"policy": {"mode": "conveyor"}}, use_tuned=False)
names={a.sysid:n for n,a in sim.agents.items()}
seen=0; c=collections.Counter(); ex={}
while sim.t < float(sys.argv[1]):
    sim.step()
    iv=sim.safety.interventions
    for r in iv[seen:]:
        n=names[r['sysid']]; a=sim.agents[n]; v=sim.vehicles[n]
        ph=cv.PHASE_NAME[sim.conveyor.where(r['t'], a.conv_entry, tuple(a.home[:2])).phase] if a.conv_entry else '?'
        o=min(((float(np.linalg.norm(u.pos-v.pos)), m) for m,u in sim.vehicles.items() if m!=n and not u.on_ground), default=(None,None))
        key=(ph, a.state, sim.agents[o[1]].state if o[1] else None)
        c[key]+=1
        if key not in ex: ex[key]=(r['t'], n, [round(x,1) for x in v.pos], o[1], round(o[0],1) if o[0] else None, r['min_cpa_m'], r['dv'])
    seen=len(iv)
for k,v in c.most_common(12): print(v, k, ex[k])
