"""ablate.py <repo> <sched.pkl> <end_margin_s|-> <extra_buffers|-> <plan_blocks|->: offline.py with B15-5/7/8 settings changed."""
import runpy, sys
repo, pkl, em, xb, pb = sys.argv[1:6]
sys.path.insert(0, repo)
from cdawn.autonomy import residual as rs
if xb != "-": rs.EXCURSION_EXTRA_BUFFERS = float(xb)
if pb != "-": rs.PLAN_BLOCKS = int(pb)
if em != "-":
    f = rs.Planner.from_scenario.__func__
    def fs(cls, sc, _f=f):
        p = _f(cls, sc); p.end_margin_s = float(em); return p
    rs.Planner.from_scenario = classmethod(fs)
print("ABLATE end_margin", em, "extra_buffers", xb, "plan_blocks", pb, flush=True)
sys.argv = ["offline.py", repo, pkl]
from pathlib import Path
runpy.run_path(str(Path(__file__).resolve().parents[1].parent / "b15_20261125" / "offline.py"), run_name="__main__")
