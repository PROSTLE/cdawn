"""Why does a forest_1km run find few sites? Per-site truth against what was overflown, detected and delivered.

    python tools/diagnose_finds.py <seed> ['{"policy": {"sector_lanes": 3}}']

Judge-side tool (it reads the twin's truth); never imported by the autonomy.
"""
import collections
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdawn.twin.sim import Simulation  # noqa: E402
seed = int(sys.argv[1])
overrides = json.loads(sys.argv[2]) if len(sys.argv) > 2 else None      # optional scenario overrides (JSON)
sim = Simulation("forest_1km", seed=seed, log_dir=False, overrides=overrides)
visits = collections.defaultdict(list)          # site index -> [(t, drone, agl, horiz dist)]
while sim.t < sim.duration - 1e-9:
    sim.step()
    if int(round(sim.t / sim.dt)) % 5 == 0:
        for s in sim.active_sites():
            for n, v in sim.vehicles.items():
                if v.alive and not v.on_ground:
                    d = math.hypot(v.pos[0] - s.x, v.pos[1] - s.y)
                    if d < 30:
                        visits[s.index].append((round(sim.t), n, round(float(v.pos[2] - sim.world.ground_z(v.pos[0], v.pos[1]))), round(d)))
sim.finish()
ev = collections.Counter(e.get("ev") for e in sim.rec.events)
print("events", {k: ev[k] for k in ("detection", "gcs_report", "gcs_image_complete", "confirm_end", "role_change", "drone_lost_detected")})
print("GCS list", len(sim.gcs.found), "(includes unconfirmed and false reports); candidates open", len(sim.gcs.candidates))
matched = sum(1 for s in sim.world.sites if any(math.dist(f["xy"], (s.x, s.y)) < sim.sc.num("scoring.match_radius_m") for f in sim.gcs.found))
print("sites matched by a GCS report", matched, "of", len(sim.world.sites), "; overflown within 30 m", sum(1 for s in sim.world.sites if visits.get(s.index)))
air = [v.airborne_s for v in sim.vehicles.values()]
print("airborne_s per drone", [round(a) for a in air], "dist_m", [round(v.dist_m) for v in sim.vehicles.values()])
cov = sim.gcs.belief.lam
print("belief total", round(float(cov.sum()), 2), "canopy known", round(sim.gcs.canopy.known_fraction(), 3))
for s in sim.world.sites:
    vs = visits.get(s.index, [])
    agls = sorted({a for _, _, a, _ in vs})
    print(f"site {s.index} {s.type:11s} at ({s.x:6.0f},{s.y:6.0f}) appear {s.appear_s:6.0f} under={s.under_canopy} tau={s.vertical_transmittance:.2f} "
          f"passes<30m: {len(vs):4d} first t={vs[0][0] if vs else None} agl range={agls[:1]}..{agls[-1:]}")
for e in sim.rec.events:
    if e.get("ev") in ("detection", "confirm_end", "gcs_report"):
        print({k: e[k] for k in e if k in ("t", "ev", "drone", "marker_id", "type_class", "xy", "outcome", "latency_s")})
