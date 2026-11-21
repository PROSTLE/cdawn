"""Flight 1's twin case at each switch-off time, before (7cf05c6) and after (the fix): the bridge for entry 17, hard-constraint
counts, all home, connectivity, bridge_none counts, hand-overs and cut-off events. Reads twin_flight1[_fix]_t<T>.json and
their run logs.   python sweep_table.py <before dir> <after dir>"""
import json, sys
from collections import Counter
from pathlib import Path
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
B, A = Path(sys.argv[1]), Path(sys.argv[2])


def load(p):
    if not p.exists():
        return None
    j = json.loads(p.read_text())
    ev = [json.loads(x) for x in open(Path(j["run_dir"]) / "events.jsonl")]
    return j, ev


def row(t, which, r):
    if r is None:
        return f"| {t} | {which} | (missing) |"
    j, ev = r
    br = [b for b in j["bridges"] if b.get("entry") == 17]
    b = br[0] if br else None
    bs = "none" if b is None else f"{b['drone']}: ordered {b['t']}, launch {b['t0']}, relays {b['t_join']}-{b['t_leave']}, down {b['t_land']}"
    hard = sum(int(j.get(k) or 0) for k in HARD)
    bn = Counter(e.get("entry") for e in ev if e.get("ev") == "bridge_none")
    ho = [f"{e['step']}:{e['from']}>{e['to']}@{e['t']}" for e in ev if e.get("ev") == "turn_handover"]
    cut = sorted({e["drone"] for e in ev if e.get("ev") == "lost_cut_off"})
    return (f"| {t} | {which} | {bs} | {hard} | {j['all_home']} | {j['min_sep_m']} | {j['longest_sortie_s']} | "
            f"{j['connectivity']} | {j['sites_found']}, {j['in_deadline']} | {bn.get(17, 0)} | {', '.join(ho)} | {', '.join(cut)} |")


print("| switch-off (s) | code | bridge for entry 17 | hard-constraint events | all home | closest pair (m) | longest sortie (s) "
      "| connectivity | sites, inside 10 s | bridge_none entry 17 | turn hand-overs | cut off |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for t in (550, 600, 650, 700, 750, 800, 900):
    print(row(t, "7cf05c6", load(B / ("twin_flight1.json" if t == 700 else f"twin_flight1_t{t}.json"))))
    print(row(t, "fix", load(A / f"twin_flight1_fix_t{t}.json")))
