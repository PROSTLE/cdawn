"""B04 S5: the scheduled path's speed, acceleration and turn rate, against what the airframe can do, on the schedule
B10's uavsim flight flew (rebuilt as `eval_results/b10_review_20261119/s5_trace.py` does), and the drones' measured
motion from the judges' pose log.

    python eval_results/b04_worker3_20261119/s5_accel.py <archive> <events.jsonl.gz> <manifest.json> <params.yaml> \
        <conveyor_check.json>

(1) Every station entry of the flight, sampled at 0.05 s: the largest horizontal acceleration of its scheduled point,
    where on the line it falls (slot q, sweep position) and the speed and turn rate there; the scenario's per-axis limit
    `vehicle.a_max_mps2` (the planner's and the twin's).
(2) Drones 9 and 10 on the slide from slot 7 to 8 (mission 512-532 s): scheduled speed, acceleration, turn rate; the
    measured speed and acceleration (poses, central differences over 0.2 s / 0.4 s) and the offset.
"""
import gzip, json, math, sys, tempfile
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
AMAX = sc.num("vehicle.a_max_mps2")
VMAX = sc.num("vehicle.v_max_mps")
ch = s.ch
print(f"schedule rebuilt with {how}; a_max {AMAX} m/s^2 per axis ({AMAX * math.sqrt(2):.2f} on a diagonal), "
      f"v_max {VMAX}; sweep {ch.sweep_mps:.2f} m/s, {ch.n_slots} slots, period {ch.period_s:.1f} s, split {ch.split}")
DT = 0.05


def track(e, pad, t0, t1):
    T = np.arange(t0, t1, DT)
    P = np.array([s.where(t, e, pad).pos for t in T])
    Q = [s.where(t, e, pad) for t in T]
    V = np.gradient(P, DT, axis=0)
    A = np.gradient(V, DT, axis=0)
    hd = np.unwrap(np.arctan2(V[:, 1], V[:, 0]))
    W = np.gradient(hd, DT)
    return T, P, V, A, W, Q


entries = {}
for e in ev:
    if e.get("ev") == "conveyor_entry":
        entries.setdefault(e["drone"], []).append((e["t"], e["entry"]))
print("\n(1) largest scheduled horizontal acceleration per station entry (mission t = runner t - t_start)")
print("drone entry  |a|max  ax,ay max  at mission t  q     w (sweep)  speed  turn rate deg/s  over a_max")
worst = []
for n, lst in sorted(entries.items(), key=lambda kv: int(kv[0].rsplit("_", 1)[1])):
    pad = pads[n][:2]
    for (te, e) in lst:
        t_on = s.enter_start(e) + s.tm.enter_s
        t_off = s.clock.step_time(s.exit_step(e))
        if t_off <= t_on:
            continue
        T, P, V, A, W, Q = track(e, pad, t_on + 0.5, t_off - 0.5)
        ah = np.hypot(A[:, 0], A[:, 1])
        k = int(np.argmax(ah))
        q = Q[k]
        w = s.w_at(T[k])
        over = bool(max(abs(A[k, 0]), abs(A[k, 1])) > AMAX + 1e-6)
        worst.append((ah[k], n, e))
        print(f"{n.rsplit('_', 1)[1]:>5} {e:5d}  {ah[k]:5.2f}  {abs(A[k, 0]):4.2f},{abs(A[k, 1]):4.2f}  {T[k] - t_start:9.1f}"
              f"  {q.q:5.2f}  {w:7.1f}  {np.hypot(V[k, 0], V[k, 1]):5.2f}  {math.degrees(W[k]):7.1f}  {over}")
worst.sort(reverse=True)
print(f"\nlargest over the flight: {worst[0][0]:.2f} m/s^2 ({worst[0][1]}, entry {worst[0][2]}); "
      f"entries over a_max on an axis: see the last column")

with tempfile.TemporaryDirectory() as tmp:
    samples = read_poses(find_bag(Path(arc), Path(tmp)))
TP = np.array([tp for tp, _ in samples])
print("\n(2) drones 9 and 10, slide from slot 7 to 8 (mission 512-532 s)")
print("mission  drone  q     sched speed  |a| sched  turn deg/s | flown speed  |a| flown  offset m")
for name, e in (("ardupilot_iris_gimbal_9", 10), ("ardupilot_iris_gimbal_10", 11)):
    pad = pads[name][:2]
    T, P, V, A, W, Q = track(e, pad, t_start + 512, t_start + 532)
    for i in range(0, len(T), 10):
        tm = T[i]
        j = int(np.argmin(abs(TP - (tm + off))))
        if j < 4 or j > len(samples) - 5:
            continue
        p = np.array(samples[j][1][name])
        v1 = (np.array(samples[j + 2][1][name]) - np.array(samples[j - 2][1][name])) / (TP[j + 2] - TP[j - 2])
        va = (np.array(samples[j][1][name]) - np.array(samples[j - 4][1][name])) / (TP[j] - TP[j - 4])
        vb = (np.array(samples[j + 4][1][name]) - np.array(samples[j][1][name])) / (TP[j + 4] - TP[j])
        af = (vb - va) / ((TP[j + 4] - TP[j - 4]) / 2)
        xs = np.array([P[i][0], P[i][1], pads[name][2] + P[i][2]])
        print(f"{tm - t_start:7.1f}  {name.rsplit('_', 1)[1]:>5}  {Q[i].q:4.2f}  {np.hypot(*V[i, :2]):10.2f}"
              f"  {np.hypot(*A[i, :2]):8.2f}  {math.degrees(W[i]):9.1f} | {np.hypot(*v1[:2]):10.2f}"
              f"  {np.hypot(*af[:2]):8.2f}  {np.linalg.norm(p - xs):7.2f}")
