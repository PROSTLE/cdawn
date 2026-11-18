"""Reviewer's trace of B10's S5 worst sample (drone 9, mission time 520.8 s): each drone's distance from its scheduled
point, the distance between neighbours and their scheduled points, and the safety-layer records, mission 505-560 s.

    python s5_trace.py <archive> <events.jsonl.gz> <manifest.json> <params.yaml> <conveyor_check.json>

Uses the project's schedule (`flown_schedule`, as `tools/uavsim_split_check.py`) and the judges' pose log.
"""
import gzip, json, math, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from uavsim_bag_check import find_bag, read_poses  # noqa: E402
from uavsim_conveyor_check import flown_schedule  # noqa: E402
from cdawn.autonomy import conveyor as cv  # noqa: E402
from cdawn.config import LiveParams, load_manifest_file, load_params, load_scenario  # noqa: E402

arc, evp, manp, parp, cjp = sys.argv[1:6]
sc = load_scenario("uavsim_forest_500").with_overrides({"policy": {"mode": "conveyor"}})
man = load_manifest_file(manp)
live = LiveParams.from_eval(load_params(parp), sc.num("comms.r_comm_ceiling_m"))
cj = json.loads(Path(cjp).read_text())
t_start, off = cj["t_start"], cj["clock"]["pose_minus_runner_s"]
ev = [json.loads(x) for x in gzip.decompress(Path(evp).read_bytes()).decode().splitlines() if x.strip()]
s, how = flown_schedule(sc, man, live, next(e for e in ev if e.get("ev") == "conveyor_schedule"))
pads = {v.name: tuple(v.spawn_enu[:3]) for v in man.vehicles}
entries = {}
for e in ev:
    if e.get("ev") == "conveyor_entry":
        entries.setdefault(e["drone"], []).append((e["t"] + off, e["entry"]))
with tempfile.TemporaryDirectory() as tmp:
    samples = read_poses(find_bag(Path(arc), Path(tmp)))
D = [f"ardupilot_iris_gimbal_{i}" for i in (8, 9, 10, 16)]


def sched(n, tp):
    en = [x for x in entries.get(n, []) if x[0] <= tp + 1e-6]
    if not en:
        return None, None
    sp = s.where(tp - off, en[-1][1], pads[n][:2])
    return sp, (sp.pos[0], sp.pos[1], pads[n][2] + sp.pos[2])


print("schedule rebuilt with", how, "; t_start", t_start, "; pose - runner", off)
print("mission_t | per drone: phase q err_m | d(9,10) sched(9,10) | d(8,9) sched(8,9)")
for tp, P in samples:
    m = tp - off - t_start
    if not (505 <= m <= 560) or round(m * 10) % 5:
        continue
    row, pos, sp_ = [f"{m:7.1f}"], {}, {}
    for n in D:
        if n not in P:
            continue
        sp, xyz = sched(n, tp)
        if sp is None:
            continue
        pos[n], sp_[n] = P[n], xyz
        q = f"{sp.q:5.2f}" if sp.phase == cv.STATION else "  -  "
        row.append(f"{n[-2:].strip('_')}:{cv.PHASE_NAME[sp.phase][:5]} {q} {math.dist(P[n], xyz):5.2f}")
    for a, b in ((D[1], D[2]), (D[0], D[1])):
        if a in pos and b in pos:
            row.append(f"| {math.dist(pos[a], pos[b]):6.2f} {math.dist(sp_[a], sp_[b]):6.2f}")
    print("  ".join(row))
print("\nsafety-layer records, mission 505-560 s (runner t - t_start):")
me = next(e for e in ev if e.get("ev") == "mission_end")
for r in me["safety_intervention_list"]:
    if 505 <= r["t"] - t_start <= 560:
        print(f"  {r['t'] - t_start:7.2f} {r['drone']} cpa {r['min_cpa_m']} dv {r['dv']} {r['tag']}")
