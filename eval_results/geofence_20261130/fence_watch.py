"""Twin only. Run a twin harness (fly15.py / fly_twin_combo.py) unchanged, and judge every pose of every drone against
the organisers' geofence with `tools/uavsim_fence_check.py`'s own shape (not the autonomy's `geofence.py`).

    python fence_watch.py <code root> <out.json> <harness.py> [harness args...]

With $B15_CACHE set, the final batch's design cache is used as fly15.py uses it. <code root> is the tree the harness flies (its `cdawn` is imported first, so the patch reaches the harness's
Simulation). Every twin step, each vehicle that is alive or falling is checked (on its pad too). Writes <out.json>."""
import atexit, json, os, runpy, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1] / "tools"
root, out, harness, rest = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), sys.argv[3], sys.argv[4:]
sys.path.insert(0, str(root))
sys.path.insert(0, str(TOOLS))
import uavsim_fence_check as F  # noqa: E402
from cdawn.twin import sim as tsim  # noqa: E402

if os.environ.get("B15_CACHE"):      # the final batch's design cache (fly15.py's patch, same key): a flight is the same
    import functools, hashlib, pickle
    from cdawn.autonomy import formation as fm
    CACHE = Path(os.environ["B15_CACHE"])
    SRC = hashlib.sha1(b"".join(p.read_bytes().replace(bytes([13, 10]), bytes([10])) for p in
                                (Path(fm.__file__), Path(fm.__file__).with_name("pivot.py")) if p.exists())).hexdigest()

    def disk(fn, key_of):
        name, pending = fn.__name__, [None]

        @functools.lru_cache(maxsize=512)
        def mem(key):
            f = CACHE / (hashlib.sha1(f"{SRC}|{name}|{key}".encode()).hexdigest() + ".pkl")
            if f.exists():
                return pickle.loads(f.read_bytes())
            v = fn(*pending[0])
            tmp = f.with_suffix(f".{os.getpid()}.tmp"); tmp.write_bytes(pickle.dumps(v)); os.replace(tmp, f)
            return v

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

state = {"tally": None, "dt": None, "n": 0}
orig_step = tsim.Simulation.step


def step(self):
    if state["tally"] is None:
        sc, m = self.sc, self.manifest
        pads = [(v.spawn_enu[0], v.spawn_enu[1]) for v in m.vehicles]
        boxes = F.shape(m.extent_enu, pads, sc.num("world.gcs.pads.spacing_m"),
                        float(sc.opt("world.gcs.pads.apron_margin_m", 3.0)))   # 3.0: site.py, for trees without the key
        state["tally"], state["dt"], state["sim"] = F.Tally(boxes), self.dt, self
    orig_step(self)
    for n, v in self.vehicles.items():
        state["tally"].add(self.t, n, float(v.pos[0]), float(v.pos[1]), float(v.pos[2]))
    state["n"] += 1


tsim.Simulation.step = step


@atexit.register
def write():
    if state["tally"] is not None:
        res = state["tally"].summary(state["dt"])
        res["steps"] = state["n"]
        sim = state.get("sim")
        res["min_sep_m"] = getattr(sim, "min_sep", None)
        res["min_sep_pair"] = getattr(sim, "min_sep_pair", None)
        out.write_text(json.dumps(res, indent=1), encoding="utf-8")


sys.argv = [harness] + rest
runpy.run_path(harness, run_name="__main__")
