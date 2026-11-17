"""B08 watchdog: from the runner event log (our telemetry, 1 Hz), the closest airborne pair and the longest sortie so far."""
import glob, json, math, sys
R_SAFE, T_MAX = 20.0, 600.0
runs = [d for d in sorted(glob.glob("/workspace/test/cdawn_runs/b08_conveyor8_*")) if not d.endswith(("_schedule", ".txt"))]
f = runs[-1] + "/events.jsonl"
AIR = ("TAKEOFF_CMD", "AIR", "CENTRE", "LAND_CMD")
best = (math.inf, None, None); tko = {}; longest = (0.0, None); t_last = None; t0 = None; ends = 0; arms = 0
for line in open(f):
    try: e = json.loads(line)
    except Exception: continue
    ev = e.get("ev")
    if ev == "conveyor_schedule": t0 = e["t_start"]
    elif ev == "pilot_takeoff": tko[e["drone"]] = e["t"]
    elif ev == "pilot_arming": arms += 1
    elif ev == "sortie_end":
        ends += 1; tko.pop(e["drone"], None)
        if e["duration_s"] > longest[0]: longest = (e["duration_s"], e["drone"])
    elif ev == "state" and "drones" in e:
        t_last = e["t"]
        a = [(n, d["pos"]) for n, d in e["drones"].items() if d["phase"] in AIR and d["pos"]]
        for i in range(len(a)):
            for j in range(i + 1, len(a)):
                r = math.dist(a[i][1], a[j][1])
                if r < best[0]: best = (r, e["t"], (a[i][0][-1], a[j][0][-1]))
open_s = max([(t_last - t, n) for n, t in tko.items()], default=(0.0, None)) if t_last else (0.0, None)
mt = None if (t_last is None or t0 is None) else round(t_last - t0, 1)
print(json.dumps({"run": runs[-1].split("/")[-1], "mission_t": mt, "launches": arms, "landings": ends,
                  "closest_m": round(best[0], 2), "closest_at_mt": None if best[1] is None or t0 is None else round(best[1] - t0, 1),
                  "pair": best[2], "longest_closed_s": longest, "longest_open_s": (round(open_s[0], 1), open_s[1])}))
breach = best[0] < R_SAFE or longest[0] > T_MAX or open_s[0] > T_MAX
sys.exit(3 if breach else 0)
