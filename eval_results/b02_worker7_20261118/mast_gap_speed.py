"""B02 seventh session, F6: the fifth session's `../b02_worker5_20261117/mast_gap.py --steps 22` (the chain's route to
the mast over 22 rotation steps at R_COMM 50, from the schedule alone) with the split chain's sweep speed forced to one
fraction of policy.search_speed_mps. Run from a tree with the split chain (07 D133).

    python eval_results/b02_worker7_20261118/mast_gap_speed.py 0.9
"""
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from cdawn.autonomy import formation as fm  # noqa: E402

fm.SPLIT_SWEEP_FRACTIONS = (float(sys.argv[1]),)
sys.argv = ["mast_gap.py", "--rcomm", "50", "--steps", "22", "--dt", "1.0"]
runpy.run_path(str(ROOT / "eval_results/b02_worker5_20261117/mast_gap.py"), run_name="__main__")
