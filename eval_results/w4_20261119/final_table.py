"""B04 step 7: the final batch summarised per profile and R_COMM over its seeds, with the brief's asserted gate.

    python eval_results/w4_20261119/final_table.py <dir of fly_gate.py json files>

Asserted per flight: 0 collisions, separation violations, fence exits, flat batteries and non-tolerated overtime sorties,
and the metric's `all_home` (every drone not lost to an injection on its pad); the late drops (drop_rot900, drop_rot1200)
are held to step 4's gate instead (0 separation violations, no flat battery or overtime, none since 07 D142). At
R_COMM 100, `baseline` and `ber_1e-4`: connectivity >= 0.90 and reports inside 10 s >= 9 of 10, every seed.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
DROPS = ("drop_rot900", "drop_rot1200")
g = defaultdict(list)
for f in sorted(Path(sys.argv[1]).glob("*.json")):
    r = json.loads(f.read_text())
    g[(r["profile"], r["r_comm"])].append(r)
fails = []
print("| profile | R_COMM | seeds | hard (coll / sep / fence / flat / overtime) | closest pair m | connectivity % | "
      "inside 10 s | finds | all home | D121 recovery s | loss alarms | emergency response s (02) |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for (p, rc), rs in sorted(g.items()):
    m = [r["metrics"] for r in rs]
    hard = [sum(int(x.get(k) or 0) for x in m) for k in HARD]
    conn = [x.get("connectivity") or 0.0 for x in m]
    ind = [x.get("in_deadline") or 0 for x in m]
    spawned = [x.get("sites_spawned") or 0 for x in m]
    home = [x.get("all_home") for x in m]
    rec = []
    for x in m:
        for l in x.get("conveyor_losses") or []:
            rec.append("never" if l.get("never") else ("after end" if l.get("after_line_end") else f"{l['recovery_s']:.0f}"))
    nev = sum(1 for v in rec if v == "never")
    num = sorted(float(v) for v in rec if v not in ("never", "after end"))
    rec_s = "–" if not rec else (f"{num[0]:.0f}-{num[-1]:.0f} in {len(num)}, " if num else "") + f"never {nev} of {len(rec)}"
    em = [x.get("emergency_response_s") for x in m if x.get("emergencies")]
    alarms = [r.get("drone_lost_alarms") for r in rs]
    print(f"| `{p}` | {rc:g} | {len(rs)} | {' / '.join(map(str, hard))} | {min(x.get('min_sep_m') or 99 for x in m):.2f} | "
          f"{100 * min(conn):.1f}-{100 * max(conn):.1f} | {min(ind)}-{max(ind)} of {max(spawned)} | "
          f"{min(x.get('sites_found') or 0 for x in m)}-{max(x.get('sites_found') or 0 for x in m)} | "
          f"{sum(1 for h in home if h)} of {len(home)} | {rec_s} | {min(alarms)}-{max(alarms)} | "
          f"{'–' if not em else ', '.join(str(e) for e in em)} |")
    for r, x in zip(rs, m):
        tag = f"{p} r{rc:g} s{r['seed']}"
        if p in DROPS:
            if x.get("separation_violations") or x.get("out_of_charge") or x.get("sortie_overtime") or x.get("collisions"):
                fails.append(f"{tag}: late-drop gate")
        else:
            if any(x.get(k) for k in HARD):
                fails.append(f"{tag}: hard-constraint event {[x.get(k) for k in HARD]}")
            if x.get("all_home") is False:
                fails.append(f"{tag}: not every drone home")
        if rc == 100 and p in ("baseline", "ber_1e-4"):
            if (x.get("connectivity") or 0) < 0.90 or (x.get("in_deadline") or 0) < 9:
                fails.append(f"{tag}: connectivity {x.get('connectivity')} inside 10 s {x.get('in_deadline')}")
n = sum(len(v) for v in g.values())
print(f"\n{n} flights. Gate: " + ("PASS" if not fails else "FAIL") + "".join(f"\n- {f}" for f in fails))
