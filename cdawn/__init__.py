"""C-DAWN Stage 2: resilient BVLOS search-and-rescue swarm (PUSHPAK GC-1, Stage 2).

Package map (docs/01_SOLUTION.md §8; plan in docs/05_PLAN.md):
    config/    the only module that reads the world (docs/04)
    twin/      the digital-twin simulator; the only place ground truth lives
    comms/     link model, router, store-and-forward
    autonomy/  belief, tasking, relays, energy, safety, health, mission FSM
    backends/  not built yet: the uavsim backend (docs/10_UAVSIM_BACKEND.md)
    eval/      metrics, batch, tuning
    server/    console backend (FastAPI + WebSocket)
"""

__version__ = "0.1.0"

# Replayability (07 D39). Multi-threaded OpenBLAS changes the rounding of some numpy results from run
# to run; over a 40-minute mission the difference grows until outcomes differ (same seed: a flat
# battery in one process, none in another). One BLAS thread makes a logged run replay bit for bit.
# Set before numpy is loaded; an explicit environment value wins, and is recorded in provenance.
import os as _os
import sys as _sys

for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    _os.environ.setdefault(_k, "1")
if "numpy" in _sys.modules:          # numpy came first (e.g. a test module): limit its pools at run time
    try:
        from threadpoolctl import threadpool_limits as _limits
        _limits(int(_os.environ["OPENBLAS_NUM_THREADS"]))
    except ImportError:
        pass
