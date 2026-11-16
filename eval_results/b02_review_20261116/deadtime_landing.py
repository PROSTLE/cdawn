"""Review check, not project code: does a command dead time of the size seen in W1.2 give the twin
the lone-landing time measured in W2.1 (57.2, 60.7 s; hover 1.55-1.60 m mean, 24-31 % within 1 m)?
Delays the setpoints the twin's integrator sees by N ticks; nothing in the repository is changed."""
import collections, json, statistics, sys
sys.path.insert(0, "tools")
import twin_calibration as cal
from cdawn.config import load_scenario
from cdawn.twin.sim import Simulation

N = {"ticks": 0}
orig = Simulation._integrate
def delayed(self, dt):
    q = self.__dict__.setdefault("_spq", collections.deque())
    cur = self.setpoints
    q.append(dict(cur))
    while len(q) > N["ticks"] + 1:
        q.popleft()
    self.setpoints = q[0]
    try:
        orig(self, dt)
    finally:
        self.setpoints = cur
Simulation._integrate = delayed

sc = load_scenario(cal.SCENARIO)
lb = cal.landing_block(sc, cal.landing_evidence())
hover = cal.hover_evidence()
print("measured hover:", {k: {a: round(b, 2) for a, b in v.items()} for k, v in hover.items()})
seeds = (1, 2, 3)
plants = {"adopted (tau 0.826, a 1.88)": {}, "delay fit (tau 0.065, a 2.25)": {"response_tau_s": 0.065, "a_max_mps2": 2.25}}
for pname, pv in plants.items():
    for ticks in (0, 2, 3, 4):
        N["ticks"] = ticks
        ov = {"vehicle": {"landing": lb, **pv}}
        today = [cal.twin_lone_landing(ov, s) for s in seeds]
        flown = [cal.twin_lone_landing_as_flown(s, ov) for s in seeds]
        r = today[0]
        print(f"{pname:30s} delay {ticks * 0.2:.1f} s | today's agent: {[round(x['landing_s'], 1) for x in today]} s, "
              f"hover mean {r.get('mean_m', float('nan')):.2f} m, within 1 m {r.get('within_1m', float('nan')):.2f}, "
              f"descent {r['descent_s']:.1f} s | W2.1 agent: {[round(x['landing_s'], 1) for x in flown]} s", flush=True)
