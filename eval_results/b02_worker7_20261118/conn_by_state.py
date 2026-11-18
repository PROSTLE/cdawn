"""B02 seventh session, F6: where a run's airborne drone-seconds without a route to the mast go, from its events.jsonl
(topology rows, state transitions): per drone state, and after 400 s, the seconds in which every on-station drone
(WORKING) was cut at once (the gate hand-over) against those in which only part of the chain was.

    python eval_results/b02_worker7_20261118/conn_by_state.py <run folder> [...]
"""
import json
import sys
from collections import Counter

for d in sys.argv[1:]:
    st, out, tot = {}, Counter(), Counter()
    allcut = partial = 0
    with open(d + "/events.jsonl") as f:
        for line in f:
            if '"state"' not in line and '"topology"' not in line:
                continue
            e = json.loads(line)
            if e["ev"] == "state" and "to" in e:
                st[e["drone"]] = e["to"]
            elif e["ev"] == "topology":
                con = set(e["connected"])
                for x in e["airborne"]:
                    tot[st.get(x, "?")] += 1
                    out[st.get(x, "?")] += x not in con
                if e["t"] > 400:
                    w = [x for x in e["airborne"] if st.get(x) == "WORKING"]
                    dis = [x for x in w if x not in con]
                    allcut += bool(dis) and len(dis) == len(w)
                    partial += bool(dis) and len(dis) < len(w)
    air, con_s = sum(tot.values()), sum(tot.values()) - sum(out.values())
    print(f"{d.rstrip('/').split('/')[-1]}: connectivity {100 * con_s / air:.1f} %; whole chain cut {allcut} s, part of it {partial} s")
    for k in sorted(tot, key=lambda k: -out[k]):
        print(f"   {k:10s} without a route {out[k]:5d} of {tot[k]:6d} s ({100 * out[k] / tot[k]:.1f} %)")
