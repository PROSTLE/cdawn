"""Fly B16's twin set with eval_results/km1000_20261123/fly.py unchanged (so records compare with B13/B14/B15):
uavsim_forest_1000, fleet 24, seeds 1-5, R_COMM 50 and 100, profiles baseline and fail1. Twin only.

    python run_set.py <out dir> [--extra JSON] [--par N] [--seeds 1-5] [--rcomm 50,100] [--profiles baseline,fail1]
"""
import argparse, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("--extra", default="{}"); ap.add_argument("--par", type=int, default=5)
ap.add_argument("--seeds", default="1-5"); ap.add_argument("--rcomm", default="50,100")
ap.add_argument("--profiles", default="baseline,fail1"); ap.add_argument("--mode", default="conveyor")
a = ap.parse_args()
lo, hi = (int(x) for x in a.seeds.split("-")) if "-" in a.seeds else (int(a.seeds),) * 2
jobs = [(r, s, p) for s in range(lo, hi + 1) for r in a.rcomm.split(",") for p in a.profiles.split(",")]
def one(j):
    r, s, p = j
    out = subprocess.run([sys.executable, str(REPO / "eval_results/km1000_20261123/fly.py"), str(REPO), a.mode, r, str(s),
                          p, a.out, a.extra], cwd=REPO, capture_output=True, text=True)
    print((out.stdout.strip() or out.stderr.strip()[-400:]), flush=True)
with ThreadPoolExecutor(a.par) as ex:
    list(ex.map(one, jobs))
