"""B02 fifth session, take-off item (B08 review F1/F5, 07 D106): fly the B08 case in the twin and
measure every take-off as the B08 review measured `uavsim` (`tools/uavsim_line_check.py`): the speed
5 m before the waiting point, how far past it the drone went towards the gate before its entry, and
the closest airborne pair (3D, every tick) with where it was.

    python eval_results/b02_worker5_20261117/takeoff_twin.py --tag before [--fleet 8 --rcomm 100
           --tmax-min 10 --duration 1100]

Writes takeoff_<tag>_fleet<F>_r<R>_tmax<T>.json beside this file. Truth positions are read from the
twin after each tick (an analysis, not the autonomy).
"""
import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from cdawn.autonomy import conveyor as cv  # noqa: E402
from cdawn.eval import batch  # noqa: E402

REACHED_M, SPEED_AT_M = 3.0, 5.0          # as tools/uavsim_line_check.py

ap = argparse.ArgumentParser()
ap.add_argument("--tag", required=True)
ap.add_argument("--fleet", type=int, default=8)
ap.add_argument("--rcomm", type=float, default=100.0)
ap.add_argument("--tmax-min", type=float, default=10.0)
ap.add_argument("--duration", type=float, default=1100.0)
ap.add_argument("--profile", default="baseline")
ap.add_argument("--twin-arm-s", type=float, default=None,
                help="the twin's arm-to-air time only (the schedule keeps the scenario's): a slower autopilot")
a = ap.parse_args()
job = {"scenario": "uavsim_forest_500", "seed": 1, "profile": a.profile, "schedule": [], "fleet": a.fleet,
       "params": {"R_COMM": a.rcomm, "T_MAX_BATTERY": a.tmax_min},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": a.duration}},
       "log_dir": False, "use_tuned": False}
sim = batch.make_sim(job)
if a.twin_arm_s is not None:
    sim.takeoff_handoff = {**sim.takeoff_handoff, "arm_to_air_s": a.twin_arm_s}
s = sim.conveyor
W, G = s.tm.entry_xy, s.ch.gate_xy
dW = math.dist(W, G)
ux, uy = (G[0] - W[0]) / dW, (G[1] - W[1]) / dW
ag = sim.agents
tracks = {n: [] for n in sim.vehicles}
entries = {n: [] for n in sim.vehicles}
closest = (math.inf, None)
while sim.t < sim.duration - 1e-9:
    sim.step()
    t = sim.t
    air = []
    for n, v in sim.vehicles.items():
        e = ag[n].conv_entry
        if not entries[n] or entries[n][-1][1] != e:
            if e is not None and ag[n].state == "TAKEOFF":
                entries[n].append((t, e))
        tracks[n].append((t, tuple(v.pos), tuple(v.vel), ag[n].state))
        if v.alive and not v.on_ground:
            air.append((n, v.pos))
    for i in range(len(air)):
        for j in range(i + 1, len(air)):
            d = math.dist(air[i][1], air[j][1])
            if d < closest[0]:
                ni, nj = air[i][0], air[j][0]
                closest = (d, {"t": round(t, 2), "pair": [ni, nj], "states": [ag[ni].state, ag[nj].state],
                               "z": [round(air[i][1][2], 1), round(air[j][1][2], 1)],
                               "d_waiting_point": [round(math.dist(air[i][1][:2], W), 1),
                                                   round(math.dist(air[j][1][:2], W), 1)]})
tos = []
for n, ens in entries.items():
    pad = sim.vehicles[n].pad
    for t_launch, e in ens:
        enter_t = s.clock.step_time(e) + s.tm.climb_s + s.tm.slide_s
        seg = [x for x in tracks[n] if t_launch <= x[0] <= enter_t]
        v5, reached, best_al, best_d, t_air = None, False, 0.0, 0.0, None
        for t, p, vel, st in seg:
            if t_air is None and p[2] - pad[2] > 0.2:
                t_air = t
            d = math.dist(p[:2], W)
            if v5 is None and d <= SPEED_AT_M:
                v5 = math.hypot(vel[0], vel[1])
            if d <= REACHED_M:
                reached = True
            if reached:
                al = (p[0] - W[0]) * ux + (p[1] - W[1]) * uy
                best_al = max(best_al, al)
                if al > 0:
                    best_d = max(best_d, d)
        t_w = next((t for t, p, _v, _s in seg if math.dist(p[:2], W) <= REACHED_M), None)
        tos.append({"drone": n, "entry": e, "launch_t": round(t_launch, 2),
                    "pad_to_waiting_point_m": round(math.dist(pad[:2], W), 1),
                    "speed_5m_before_mps": None if v5 is None else round(v5, 2), "reached": reached,
                    "at_waiting_point_vs_step_s": None if t_w is None else round(t_w - s.clock.step_time(e), 2),
                    "past_towards_line_m": round(best_al, 2), "past_distance_m": round(best_d, 2)})
tos.sort(key=lambda x: x["launch_t"])
m = batch.from_logs(sim.rec.events, sim.rec.judge, sim.sc.section("scoring"), list(sim.sc.get("sites.types")),
                    sim.sc.num("comms.report_deadline_s"))
res = {"tag": a.tag, "twin_arm_to_air_s": (sim.takeoff_handoff or {}).get("arm_to_air_s"), "fleet": a.fleet, "r_comm": a.rcomm, "t_max_min": a.tmax_min, "duration_s": a.duration,
       "profile": a.profile, "n_slots": s.ch.n_slots, "period_s": round(s.ch.period_s, 2),
       "takeoff_s": round(s.tm.takeoff_s, 2), "fill_period_s": round(s.tm.fill_period_s, 2),
       "waiting_point_to_gate_m": round(dW, 2),
       "closest_pair_m": round(closest[0], 2), "closest_where": closest[1],
       "worst_past_distance_m": max((x["past_distance_m"] for x in tos), default=None),
       "worst_speed_5m_mps": max((x["speed_5m_before_mps"] or 0 for x in tos), default=None),
       **{k: m.get(k) for k in ("connectivity", "sites_found", "separation_violations", "collisions",
                                "geofence_exits", "out_of_charge", "longest_sortie_s", "sortie_overtime")},
       "takeoffs": tos}
out = Path(__file__).resolve().parent / f"takeoff_{a.tag}_fleet{a.fleet}_r{a.rcomm:g}_tmax{a.tmax_min:g}.json"
out.write_text(json.dumps(res, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in res.items() if k != "takeoffs"}, indent=1))
for x in tos:
    print(x)
