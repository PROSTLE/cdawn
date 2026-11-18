"""B02 seventh review: the worker's driver (`../b02_worker5_20261117/fly.py`, or this folder's fly_failtimes.py profiles)
with the fleet set to the analyser's `fleet_needed` plus REVIEW_SPARES drones (env), the spares on their pads, to see
whether hand-overs then refill a lost drone's later turns (07 D99, D118). Same arguments as fly.py; extra profiles
fail1_t<s> as fly_failtimes.py.

    REVIEW_SPARES=1 python eval_results/b02_review7_20261118/fly_fleet.py --profile fail1 --rcomm 50 --seed 1 --out <dir>
"""
import os
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
drv = here.parent / "b02_worker5_20261117" / "fly.py"
src = drv.read_text(encoding="utf-8")
old = "    return min(ch.fleet_needed, len(w.pads))"
assert old in src, "fly.py changed"
src = src.replace(old, f"    return min(ch.fleet_needed + {int(os.environ.get('REVIEW_SPARES', '1'))}, len(w.pads))")
if "--profile" in sys.argv and sys.argv[sys.argv.index("--profile") + 1].startswith("fail1_t"):
    import runpy  # noqa: F401  (the profile patch of fly_failtimes.py, without running its driver)
    ft = (here / "fly_failtimes.py").read_text(encoding="utf-8").split("here = Path(__file__)")[0]
    exec(compile(ft, str(here / "fly_failtimes.py"), "exec"), {"__name__": "fly_failtimes_patch", "__file__": str(here / "fly_failtimes.py")})
sys.argv[0] = str(drv)
exec(compile(src, str(drv), "exec"), {"__name__": "__main__", "__file__": str(drv)})
