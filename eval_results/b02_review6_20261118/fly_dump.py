"""B02 sixth review: fly_review.py, and on finish dump the safety layer's acting interventions (time, drone, state,
dv, and the drone's nearest neighbour then) to $DUMP, to trace where an undisturbed flight's command changes come from."""
import json, os, runpy, sys
from pathlib import Path
WT = Path(os.environ["WT"]).resolve()
sys.path.insert(0, str(WT))
from cdawn.twin import sim as S  # noqa: E402
_fin = S.Simulation.finish
def finish(self):
    rows = [r for r in self.safety.interventions if max(abs(x) for x in r["dv"]) > 0.01]
    Path(os.environ["DUMP"]).write_text("\n".join(json.dumps(r, default=str) for r in rows))
    return _fin(self)
S.Simulation.finish = finish
sys.argv[0] = str(Path(__file__).resolve().parent / "fly_review.py")
runpy.run_path(sys.argv[0], run_name="__main__")
