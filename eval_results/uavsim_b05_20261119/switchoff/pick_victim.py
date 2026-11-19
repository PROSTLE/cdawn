"""B05 step 2: choose the drone to switch off, before the flight, from the schedule alone (no flight data).
At each mission time T in 450-1050 s (step 10 s), list the drones on station in a link slot (formation.is_link at the
slot's sweep position), how long each stays on station from T, and how many slots lie outboard of it. Pick: the link
slot whose keeper stays on station longest past T (so the GCS's route, not its own schedule, lands it), with the most
slots outboard (the biggest hole), at the earliest T that gives it. Usage (repo root):
    python eval_results/uavsim_b05_20261119/switchoff/pick_victim.py <manifest.json> [r_comm r_safe t_max_s]"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from cdawn.autonomy import conveyor as cv, formation as fm
from cdawn.config import load_scenario, parse_manifest
man = parse_manifest(json.load(open(sys.argv[1])), sys.argv[1])
rc, rs, tm = (float(x) for x in (sys.argv[2:5] if len(sys.argv) > 4 else (50, 20, 1200)))
s = cv.schedule_from_scenario(load_scenario("uavsim_forest_500"), man, rc, rs, tm)
names = {v.sysid: v.name for v in man.vehicles}
pads = {v.sysid: tuple(v.spawn_enu[:2]) for v in man.vehicles}
print(f"fleet {len(man.vehicles)}, roster {len(s.roster.sysids)} (fleet_needed {s.ch.fleet_needed}), "
      f"{s.ch.n_slots} slots, split {s.ch.split}; spares {[names[x] for x in s.fleet_sysids if x not in s.roster.sysids]}")
best = None
for T in range(450, 1051, 10):
    rows = []
    for e in range(1, 80):
        sid = s.roster.owner(e)
        sp = s.where(T, e, pads[sid])
        if sp.phase != cv.STATION or sp.q is None:
            continue
        w = s.ch_w(T) if hasattr(s, "ch_w") else None
        x, y = sp.pos[0], sp.pos[1]
        link = fm.is_link(s.ch, y if s.ch.axis == 0 else x, sp.q)
        if not link:
            continue
        t_end = T
        while s.where(t_end, e, pads[sid]).phase == cv.STATION and t_end < T + 1500:
            t_end += 5
        rows.append((t_end - T, s.ch.n_slots - sp.q, e, names[sid], round(sp.q, 2)))
    for left, outboard, e, n, q in rows:
        key = (left >= 300, outboard, left)
        if best is None or key > best[0]:
            best = (key, T, n, e, q, left, outboard)
    if T in (450, 600, 700, 800, 900, 1050):
        print(f"T {T}: link keepers on station (stays s, slots outboard, entry, drone, q):", sorted(rows, reverse=True)[:4])
_, T, n, e, q, left, outboard = best
print(f"PICK: switch off {n} (entry {e}) at mission time {T} s: link slot q {q}, {outboard:g} slots outboard, "
      f"on station {left} s more by its schedule")
