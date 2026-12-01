import functools, hashlib, os, pickle, runpy, sys
from pathlib import Path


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
