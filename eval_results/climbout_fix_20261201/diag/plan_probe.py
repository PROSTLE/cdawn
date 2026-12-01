"""Twin probe: fly the breaching flight to ~140 s and print uav_18's planned route against entry 7's schedule."""
import json, math, sys
from pathlib import Path
REPO = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(REPO))
import functools, hashlib, os, pickle, runpy, sys
from pathlib import Path

REPO = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(REPO))
from cdawn.autonomy import formation as fm

CACHE = Path(os.environ.get("B15_CACHE") or REPO / "runs" / "design_cache"); CACHE.mkdir(parents=True, exist_ok=True)
SOURCES = [p for p in (Path(fm.__file__), Path(fm.__file__).with_name("pivot.py")) if p.exists()]
SRC = hashlib.sha1(b"".join(p.read_bytes().replace(bytes([13, 10]), bytes([10])) for p in SOURCES)).hexdigest()


def disk(fn, key_of):
    name = fn.__name__
    @functools.lru_cache(maxsize=512)
    def mem(key):
        f = CACHE / (hashlib.sha1(f"{SRC}|{name}|{key}".encode()).hexdigest() + ".pkl")
        if f.exists():
            return pickle.loads(f.read_bytes())
        v = fn(*pending[0])
        tmp = f.with_suffix(f".{os.getpid()}.tmp"); tmp.write_bytes(pickle.dumps(v))
        try:
            os.replace(tmp, f)
        except OSError:          # another flight wrote it at the same moment (Windows)
            tmp.unlink(missing_ok=True)
        return v
    pending = [None]
    def call(*a):
        old, pending[0] = pending[0], a
        try:
            return mem(key_of(a))
        finally:
            pending[0] = old
    call.cache_clear = mem.cache_clear; call.cache_info = mem.cache_info
    return call


fm._design_memo = disk(fm._design_memo, lambda a: f"{a[0].__name__}|{a[1]}")
fm._step_timing_memo = disk(fm._step_timing_memo, lambda a: f"{a[0]}|{a[1]}")

RS = float(sys.argv[2]) if len(sys.argv) > 2 else 25
import yaml
from cdawn.config.loader import SCENARIOS_DIR
from cdawn.eval.batch import _apply, make_sim, vary_schedule
from cdawn.autonomy import residual as rs, bridge as br
got = []
orig = rs.plan
def plan(s, *a, **k):
    r = orig(s, *a, **k)
    if r is not None:
        got.append((s, r, a, k))
    return r
rs.plan = plan
profiles = yaml.safe_load((SCENARIOS_DIR / "eval_profiles.yaml").read_text())
job = {"scenario": "uavsim_forest_1000", "seed": 1, "profile": "baseline", "fleet": 24,
       "params": {"R_COMM": 100.0, "R_SAFE": RS}, "overrides": {"policy": {"mode": "conveyor"}},
       "log_dir": str(Path(sys.argv[3]) / "probe_log"), "vary": True, "schedule": profiles["baseline"]}
sim = make_sim(job)
sched = sorted(vary_schedule(job["schedule"], 1), key=lambda s: s["t"]); k = 0
T = float(sys.argv[4]) if len(sys.argv) > 4 else 140
ordered = None
while sim.t < T:
    while k < len(sched) and sim.t >= sched[k]["t"]:
        _apply(sim, sched[k]); k += 1
    sim.step()
for e in sim.rec.events:
    if e.get("ev") in ("excursion_ordered",):
        print(e)
s, r, a, kw = next(g for g in got if abs(g[1].t0 - 111.0) < 1e-6) if any(abs(g[1].t0 - 111.0) < 1e-6 for g in got) else got[0]
print("route t0", r.t0, "t_top", r.t_top, "pad", r.pad, "z", r.z, "zs", r.zs)
for lg in r.legs[:4]:
    print("leg", round(lg.t0, 2), round(lg.t1, 2), lg.a, lg.b)
print("min_sep", s.inp.min_sep_m, "handoff", s.inp.takeoff_handoff_m, "arm_to_air", s.inp.arm_to_air_s, "slack", r.slack_s)
for e in range(5, 10):
    print("entry", e, "takeoff_at", round(s.takeoff_at(e), 2), "launches", s.launches_on(e))
print("pads", {k2: v for k2, v in s.pads.items() if k2 in (6, 7, 18, 19)})
for t in [x * 0.5 for x in range(250, 290)]:
    print(t, [round(c, 2) for c in (r.pos(s, t) or ())], r.band(s, t))
