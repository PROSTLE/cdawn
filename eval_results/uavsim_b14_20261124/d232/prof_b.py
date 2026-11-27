"""Twin on flight B's layout (R_COMM 100, fleet 24): time every residual Planner._order call to mission T, profile the slowest."""
import cProfile, json, pstats, sys, time, io
from pathlib import Path
ROOT = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(ROOT))
T = float(sys.argv[2]); OUT = Path(sys.argv[3])
from cdawn.autonomy import residual as res
from cdawn.eval import batch
from cdawn.twin import sim as tsim
from cdawn.twin.world import Site
E = ROOT / "eval_results/uavsim_b14_20261124"
man = json.loads((E / "flight_b/b14b_20261124T201303Z_manifest.json").read_text())
sites = json.loads((E / "sites_1734979148.json").read_text())["sites"]
ob = tsim.build_world
def bw(sc, seed):
    w = ob(sc, seed)
    w.sites = [Site(index=s["index"], marker_id=s["marker_id"], type=s["type"], x=s["marker_enu"][0], y=s["marker_enu"][1],
                    z=w.ground_z(*s["marker_enu"]), appear_s=max(0.0, s["appear_s"] - 47.861) if s["appear_s"] else 0.0,
                    under_canopy=False, vertical_transmittance=1.0) for s in sites]
    return w
tsim.build_world = bw
calls = []
orig = res.Planner._order
prof = cProfile.Profile()
def timed(self, g, s, t, *a, **k):
    n0 = len(g.events)
    prof.enable(); w0 = time.perf_counter()
    try:
        return orig(self, g, s, t, *a, **k)
    finally:
        w = time.perf_counter() - w0; prof.disable()
        calls.append({"t": round(t, 1), "wall": round(w, 3),
                      "ev": [(e["ev"], e.get("part"), e.get("candidates")) for e in g.events[n0:]]})
res.Planner._order = timed
job = {"scenario": "uavsim_forest_1000", "seed": 1, "profile": "baseline", "schedule": [], "fleet": 24,
       "params": {"R_COMM": 100.0, "R_SAFE": 20.0, "T_MAX_BATTERY": 20.0},
       "overrides": {"policy": {"mode": "conveyor"}, "mission": {"duration_s": 2400.0}},
       "log_dir": str(OUT / "logs"), "use_tuned": False}
sim = batch.make_sim(job)
while sim.t < T:
    sim.step()
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "calls.json").write_text(json.dumps(calls))
s = io.StringIO(); pstats.Stats(prof, stream=s).sort_stats("cumulative").print_stats(30); (OUT / "prof.txt").write_text(s.getvalue())
print("calls", len(calls), "total wall", round(sum(c["wall"] for c in calls), 1))
for c in sorted(calls, key=lambda c: -c["wall"])[:12]: print(c)
