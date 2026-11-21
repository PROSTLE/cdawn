"""Diagnostic (B05, R_SAFE live rise): rsafe_rise.py with every agent's avoidance distance (`Agent.sep`, `air.sep`)
held at the value it had before the rise (R_SAFE 20 + buffer 5), while the twin, the GCS and the schedule see the new
R_SAFE. Usage as rsafe_rise.py."""
import runpy, sys
root = sys.argv[1]
sys.path.insert(0, root)
from cdawn.autonomy import agent as A  # noqa: E402
_orig = A.Agent.on_plan
def on_plan(self, plan, t):
    keep = (self.sep, self.air.sep)
    _orig(self, plan, t)
    self.sep, self.air.sep = keep
A.Agent.on_plan = on_plan
sys.argv = ["rsafe_rise.py"] + sys.argv[1:]
runpy.run_path(sys.argv[0] if False else "eval_results/b05_rsafe_20261121/rsafe_rise.py", run_name="__main__")
