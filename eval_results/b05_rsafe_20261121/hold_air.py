"""Diagnostic (B05, R_SAFE live rise): rsafe_rise.py with the shared airspace's separation (`Airspace.sep`, used by the
safety layer's deconfliction) held at its value before the rise (R_SAFE 20 + buffer 5), while the twin's check, the
GCS's schedule and the agents' params see the new R_SAFE. Usage as rsafe_rise.py."""
import runpy, sys
sys.path.insert(0, sys.argv[1])
from cdawn.twin import sim as S  # noqa: E402
_init = S.Simulation.__init__
def init(self, *a, **k):
    _init(self, *a, **k)
    base = type(self.air)
    v0 = self.air.sep
    held = type("HeldAirspace", (base,), {"sep": property(lambda s: v0, lambda s, v: None)})
    self.air.__dict__.pop("sep", None)
    self.air.__class__ = held
S.Simulation.__init__ = init
sys.argv = ["rsafe_rise.py"] + sys.argv[1:]
runpy.run_path("eval_results/b05_rsafe_20261121/rsafe_rise.py", run_name="__main__")
