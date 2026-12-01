"""Run h1km/fly15.py or h500/fly15.py with the organisers' mission log switched on (03 S71, 07 D241): the same flight,
with `Simulation(..., mission_log=True)` writing <run dir>/mission_log/ (logging only: no draw, packet or command
changes, sim.py's own comment). Twin only.
    python extra/fly_ml.py <h1km|h500>/fly15.py <repo> <mode> <R_COMM> <seed> <profile> <out dir> [overrides JSON]"""
import runpy, sys
from pathlib import Path

HARNESS = sys.argv[1]
REPO = Path(sys.argv[2]).resolve(); sys.path.insert(0, str(REPO))
import cdawn.eval.batch as b


def make_sim(job: dict):
    from cdawn.twin.sim import Simulation
    return Simulation(job["scenario"], seed=job["seed"], fleet=job.get("fleet"), log_dir=job.get("log_dir", False),
                      params_override=job.get("params") or None, overrides=job.get("overrides") or None,
                      use_tuned=job.get("use_tuned", True), run_tag=b.run_tag(job), vary=bool(job.get("vary")),
                      mission_log=True)


b.make_sim = make_sim
sys.argv = [HARNESS] + sys.argv[2:]
runpy.run_path(HARNESS, run_name="__main__")
