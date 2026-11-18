"""B04 S7: the safety layer's conflict trigger replayed on B10's uavsim pose log (19 drones, R_COMM 50, seed 1).

    python eval_results/b04_worker3_20261119/s7_replay.py <archive.tar.gz> <events.jsonl.gz> <manifest.json> \
        <params.yaml> <conveyor_check.json>

(1) Tracking on the clock schedule, measured: each airborne drone's offset e from its scheduled point and the offset's
rate de/dt (pose rate minus scheduled rate, both by central differences over 0.2 s), per phase.
(2) Every ordered pair of airborne drones within R_COMM, every 0.25 s: does the trigger fire?
    today  : `_conv_traffic` (07 D119) drops the pair when both are within buffer/4 of their points, otherwise
             `SafetyLayer._conflict`: the neighbour straight on from its measured velocity, the drone straight on from
             its command (feed-forward + CONV_GAIN x offset, dead-time lead 0.675 s, capped at v_max), inside sep now
             or at the closest point within the horizon;
    sched  : a pair both within the buffer of their points is predicted along the schedule, each point plus its offset
             plus the offset's rate (measured velocity minus scheduled) for at most 1 / CONV_GAIN (the tracking loop's
             time constant), as agent `_conv_traffic` (2) since 07 D150; a drone further off,
             or a pair with one off, keeps today's check.
The flight was flown with today's rule, so poses after an intervention carry its effect: this is a replay of the
trigger, not of the flight. Counts are trigger ticks at 4 Hz (the runner logged at about 4 Hz).
"""
import gzip, json, math, sys, tempfile
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path.cwd()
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

R_SAFE, R_COMM = live.r_safe_m, live.r_comm_m
BUF = sc.num("policy.separation_buffer_m")
SEP, H = R_SAFE + BUF, sc.num("policy.cpa_horizon_s")
TOL = BUF / 4.0
K = 0.8                                     # agent.CONV_GAIN
DT = 0.25
LEAD = 0.675                               # vehicle.vary response_delay_s [0.55, 0.80], middle (uavsim airframes)
VMAX = sc.num("vehicle.v_max_mps")
print(f"schedule rebuilt with {how}; R_SAFE {R_SAFE} R_COMM {R_COMM} sep {SEP} horizon {H} tol {TOL} loose {BUF}")


def sched(n, tp):
    en = [x for x in entries.get(n, []) if x[0] <= tp + 1e-6]
    if not en:
        return None
    e = en[-1][1]
    pad = pads[n]
    sp = s.where(tp - off, e, pad[:2])
    if sp.phase == cv.PAD:
        return None
    return e, sp, np.array([sp.pos[0], sp.pos[1], pad[2] + sp.pos[2]])


def S(n, e, tm):                            # scheduled point at runner time tm
    sp = s.where(tm, e, pads[n][:2])
    return np.array([sp.pos[0], sp.pos[1], pads[n][2] + sp.pos[2]])


T = np.array([tp for tp, _ in samples])
idx = {}
step = int(round(DT / np.median(np.diff(T))))
grid = range(2, len(samples) - 2, max(step, 1))

err_by_phase, rate_by_phase = {}, {}
old_hits, new_hits = Counter(), Counter()
old_ticks, new_ticks = set(), set()
pairs_seen = 0
rows_old = []
for i in grid:
    tp, P = samples[i]
    m = tp - off - t_start
    tm = tp - off
    st = {}
    for n, p in P.items():
        r = sched(n, tp)
        if r is None or p[2] - pads[n][2] < 1.0:
            continue
        e, sp, x = r
        pa, pb = samples[i - 2][1].get(n), samples[i + 2][1].get(n)
        if pa is None or pb is None:
            continue
        dtp = samples[i + 2][0] - samples[i - 2][0]
        v = (np.array(pb) - np.array(pa)) / dtp
        sv = (S(n, e, tm + dtp / 2) - S(n, e, tm - dtp / 2)) / dtp
        off_ = np.array(p) - x
        st[n] = dict(e=e, sp=sp, x=x, p=np.array(p), v=v, sv=sv, off=off_)
        ph = cv.PHASE_NAME[sp.phase]
        err_by_phase.setdefault(ph, []).append(float(np.linalg.norm(off_)))
        rate_by_phase.setdefault(ph, []).append(float(np.linalg.norm(v - sv)))
    names = sorted(st)
    for a in names:
        A = st[a]
        # today's command (agent `_conveyor_step`): feed-forward from the schedule at t + lead, CONV_GAIN x the offset of
        # the predicted position from the point at t + lead, horizontal speed capped at v_max
        tgt, nxt = S(a, A["e"], tm + LEAD), S(a, A["e"], tm + LEAD + 0.5)
        vcmd = (nxt - tgt) / 0.5 + K * (tgt - (A["p"] + A["v"] * LEAD))
        hs = float(np.hypot(vcmd[0], vcmd[1]))
        if hs > VMAX:
            vcmd[:2] *= VMAX / hs
        for b in names:
            if a == b:
                continue
            B = st[b]
            r = B["p"] - A["p"]
            d = float(np.linalg.norm(r))
            if d > R_COMM:
                continue
            pairs_seen += 1
            ea, eb = float(np.linalg.norm(A["off"])), float(np.linalg.norm(B["off"]))
            # today
            if not (ea <= TOL and eb <= TOL):
                w = B["v"] - vcmd
                ww = float(w @ w)
                ts = 0.0 if ww < 1e-9 else min(max(-float(r @ w) / ww, 0.0), H)
                if d < SEP or float(np.linalg.norm(r + w * ts)) < SEP:
                    old_hits[(a, b)] += 1
                    old_ticks.add((round(m, 2), a))
                    rows_old.append((m, a, b, d, float(np.linalg.norm(A["x"] - B["x"])), ea, eb))
            # schedule-aware
            if ea <= TOL and eb <= TOL:
                continue
            if ea <= BUF and eb <= BUF:
                ra, rb = A["v"] - A["sv"], B["v"] - B["sv"]       # both from measured velocity (agent `_path_of`)
                hit = d < SEP
                for tau in np.arange(0.0, H + 1e-9, DT):
                    if hit:
                        break
                    c = min(tau, 1.0 / K)
                    pa_ = S(a, A["e"], tm + tau) + A["off"] + ra * c
                    pb_ = S(b, B["e"], tm + tau) + B["off"] + rb * c
                    hit = float(np.linalg.norm(pb_ - pa_)) < SEP
            else:
                w = B["v"] - vcmd
                ww = float(w @ w)
                ts = 0.0 if ww < 1e-9 else min(max(-float(r @ w) / ww, 0.0), H)
                hit = d < SEP or float(np.linalg.norm(r + w * ts)) < SEP
            if hit:
                new_hits[(a, b)] += 1
                new_ticks.add((round(m, 2), a))

print("\n(1) tracking on the schedule, uavsim, every airborne drone with a turn, 0.25 s grid")
print("phase    n      |e| median  p95   max    |de/dt| median  p95   max (m/s)")
for ph in sorted(err_by_phase):
    E, R = np.array(err_by_phase[ph]), np.array(rate_by_phase[ph])
    print(f"{ph:8s} {len(E):6d}  {np.median(E):6.2f} {np.percentile(E, 95):6.2f} {E.max():6.2f}"
          f"      {np.median(R):6.2f} {np.percentile(R, 95):6.2f} {R.max():6.2f}")
print(f"\n(2) trigger replay: {pairs_seen} ordered pair-ticks within R_COMM")
print(f"today : {sum(old_hits.values())} pair-ticks, {len(old_ticks)} drone-ticks with a trigger "
      f"(the flight logged 49 records, 40 acting)")
print(f"sched : {sum(new_hits.values())} pair-ticks, {len(new_ticks)} drone-ticks with a trigger")
short = lambda n: n.rsplit("_", 1)[1]
print("\ntoday's triggers by pair (drone <- neighbour): count")
for (a, b), c in sorted(old_hits.items(), key=lambda kv: -kv[1]):
    print(f"  {short(a):>2} <- {short(b):>2}: {c:3d}   sched: {new_hits.get((a, b), 0)}")
print("\nsched triggers by pair:")
for (a, b), c in sorted(new_hits.items(), key=lambda kv: -kv[1]):
    print(f"  {short(a):>2} <- {short(b):>2}: {c:3d}")
print("\ntoday's trigger ticks (mission t, drone, neighbour, distance, scheduled distance, |e| drone, |e| neighbour):")
for m, a, b, d, ds, ea, eb in rows_old:
    print(f"  {m:8.2f} {short(a):>2} <- {short(b):>2}  d {d:6.2f}  sched {ds:6.2f}  e {ea:5.2f} {eb:5.2f}")
