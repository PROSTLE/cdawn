"""B13's fly.py, unchanged, with the analyser's design kept on disk between flights (the same line is designed every
flight of one R_COMM and fleet: 3-18 min wall on this laptop). Same arguments as fly.py. The cache is keyed by the
analyser's source and inputs, so a flight is the same with or without it. Cache folder: $B15_CACHE or <repo>/runs/design_cache."""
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
sys.argv = [str(Path(__file__).resolve().parents[1].parent / "b15_20261125" / "dump_sched.py")] + sys.argv[2:]
import os as _os; _os.chdir(REPO)
runpy.run_path(str(Path(sys.argv[0]).resolve()) if Path(sys.argv[0]).exists() else sys.argv[0], run_name="__main__")
