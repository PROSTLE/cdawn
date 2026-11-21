"""07 D200, issue 3: where on the line the route to the mast is lost on the schedule alone (as schedule_route.py: every
drone on its setpoint, links within R_COMM). Per R_SAFE: drones on station without a route, by 100 s of mission time and
by (slot, drones on station). Twin code, not a flight.   python eval_results/rsafe_loose_20261122/gate_gap.py 22 24"""
import math, sys
from collections import defaultdict, Counter
sys.path.insert(0, '.')
from cdawn.autonomy import conveyor as cv, formation as fm
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world
sc=load_scenario("uavsim_forest_500"); ep=load_params(); w=build_world(sc,1)
man0=parse_manifest(make_manifest(sc,w,len(w.pads)),"x"); ant=sc.num("comms.gcs_antenna_m"); rc=50.0
for rs in [float(x) for x in sys.argv[1:]]:
    ch0=fm.design(fm.inputs_from_scenario(sc,man0,rc,rs,ep.t_max_battery_s))
    man=parse_manifest(make_manifest(sc,w,min(ch0.fleet_needed+1,len(w.pads))),"x")
    s=cv.schedule_from_scenario(sc,man,rc,rs,ep.t_max_battery_s)
    ch=s.ch
    print(f"R_SAFE {rs}: n_slots {ch.n_slots} n_link {ch.n_link} n_search {ch.n_search} split {ch.split} period {ch.period_s:.1f} line_end {s.line_end_s if hasattr(s,'line_end_s') else '?'} last landing {s.last_landing_s():.0f}")
    mast=(*s.inp.gcs_xy,ant); end=s.last_landing_s()
    ents=[]; j=1
    while s.clock.step_time(j)<end:
        if s.launches_on(j): ents.append((j,s.pads[s.roster.owner(j)]))
        j+=1
    tb=Counter(); sl=Counter(); full_t=None
    t=0.0
    while t<=end:
        pts=[]
        for e,pad in ents:
            sp=s.where(t,e,pad)
            if sp.phase!=cv.PAD and sp.pos[2]>1.0: pts.append((sp.pos,sp.phase,e))
        reach={i for i,(p,_,_) in enumerate(pts) if math.dist(p,mast)<=rc}
        fr=list(reach)
        while fr:
            i=fr.pop()
            for k,(q,_,_) in enumerate(pts):
                if k not in reach and math.dist(pts[i][0],q)<=rc: reach.add(k); fr.append(k)
        nst=sum(1 for p,ph,e in pts if ph==cv.STATION)
        for i,(p,ph,e) in enumerate(pts):
            if ph==cv.STATION and i not in reach:
                tb[int(t//100)*100]+=1
                q=s.slot_q(t,e); sl[(round(q) if q else None, nst)]+=1
        t+=1.0
    print(" off-station by 100 s bin:", sorted(tb.items()))
    print(" off-station by (slot, n on station):", sorted(sl.items(), key=lambda x:-x[1])[:12])
