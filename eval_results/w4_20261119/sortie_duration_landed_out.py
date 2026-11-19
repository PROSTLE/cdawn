"""`tools/sortie_duration.py` with `LANDED_OUT` counted as a ground state: a drone set down on open ground (07 D142 given
up after a late drop, D145 switched off) is on the ground there. The tool predates both and counts such a drone
airborne to the end of the run (113 false overtimes in the final batch). Not B04's file to change; a follow-up.

    python eval_results/w4_20261119/sortie_duration_landed_out.py <log dir>
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import sortie_duration as sd  # noqa: E402

sd.GROUND_STATES = set(sd.GROUND_STATES) | {"LANDED_OUT"}
sys.exit(sd.main())
