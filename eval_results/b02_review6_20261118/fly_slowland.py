"""B02 sixth review, for the seventh session's F8 gate: fly fly_review.py with every landing slowed in the twin's
physics only, by REVIEW_LAND_EXTRA_S more seconds of position hold over the pad at the hand-off height
(`vehicle.landing.centre_s`); the schedule still plans `apron.landing_budget_s`. Same arguments as fly.py."""
import os, runpy, sys
from pathlib import Path
WT = Path(os.environ["WT"]).resolve()
sys.path.insert(0, str(WT))
from cdawn.twin import sim as S  # noqa: E402
X = float(os.environ.get("REVIEW_LAND_EXTRA_S", "0"))
_h = S.Simulation._handoff
def _handoff(self, v, sp, tau):
    lp = self.landing_handoff
    if lp is None or X <= 0:
        return _h(self, v, sp, tau)
    self.landing_handoff = {**lp, "centre_s": lp["centre_s"] + X}
    try:
        return _h(self, v, sp, tau)
    finally:
        self.landing_handoff = lp
S.Simulation._handoff = _handoff
sys.argv[0] = str(Path(__file__).resolve().parent / "fly_review.py")
runpy.run_path(sys.argv[0], run_name="__main__")
