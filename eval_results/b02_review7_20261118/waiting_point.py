"""B02 seventh review, for brief B09's follow-up (d): where the entrant waits (`formation.entry_point`) against the mast
(the GCS) and the gate relay, by R_COMM, on the commit this runs from. Analyser output, an estimate, not a flight.

    python eval_results/b02_review7_20261118/waiting_point.py
"""
import math
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.autonomy import formation as fm  # noqa: E402
from cdawn.config import load_params, load_scenario, parse_manifest  # noqa: E402
from cdawn.twin.sim import make_manifest  # noqa: E402
from cdawn.twin.world import build_world  # noqa: E402

sc, ep = load_scenario("uavsim_forest_500"), load_params()
w = build_world(sc, 1)
man = parse_manifest(make_manifest(sc, w, len(w.pads)), "<review>")
print("commit", subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip())
for rc in (50.0, 60.0, 75.0, 100.0):
    inp = fm.inputs_from_scenario(sc, man, rc, ep.r_safe_m, ep.t_max_battery_s)
    ch = fm.design(inp)
    e = fm.entry_point(ch, inp)
    pads = min(math.dist(e, p) for p in inp.pads_xy)
    print(f"R_COMM {rc:.0f}: split {getattr(ch, "split", False)}, {ch.n_slots} slots; waiting point {tuple(round(x, 1) for x in e)}; "
          f"to the mast {math.dist(e, inp.gcs_xy):.1f} m, to the gate {math.dist(e, ch.gate_xy):.1f} m, "
          f"gate to the mast {math.dist(ch.gate_xy, inp.gcs_xy):.1f} m, nearest pad {pads:.1f} m; "
          f"in range of the mast: {math.dist(e, inp.gcs_xy) <= rc}, of the gate: {math.dist(e, ch.gate_xy) <= rc}")
