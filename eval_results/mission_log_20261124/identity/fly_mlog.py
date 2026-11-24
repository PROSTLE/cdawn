"""Run the km1000 fly.py with the twin's mission log switched on (07 D229 identity check). argv as fly.py's."""
import runpy, sys
from pathlib import Path
repo = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(repo))
import cdawn.twin.sim as S
orig = S.Simulation.__init__
def init(self, *a, **k):
    k["mission_log"] = True
    orig(self, *a, **k)
S.Simulation.__init__ = init
sys.argv = [str(repo / "eval_results/km1000_20261123/fly.py")] + sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
