"""Does the console's New run (cdawn.server.app.console_run) accept each round-4 start? Twin, seed 1.
Prints the start, accepted fleet or the refusal sentence, and the wall time of the call.

    python console_starts.py <repo>
"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from cdawn.server.app import console_run

for rc, rs, tm in [(40, 20, 20), (30, 20, 20), (30, 15, 20), (40, 20, 10), (50, 20, 8), (50, 20, 20)]:
    t0 = time.time()
    try:
        r = console_run({"scenario": "uavsim_forest_500", "seed": 1,
                         "params": {"R_COMM": rc, "R_SAFE": rs, "T_MAX_BATTERY": tm}})
        out = f"accepted, fleet {r['fleet']}"
    except ValueError as e:
        out = f"refused: {e}"
    print(f"R_COMM {rc} R_SAFE {rs} T_MAX {tm}: {out} ({time.time() - t0:.1f} s)", flush=True)
