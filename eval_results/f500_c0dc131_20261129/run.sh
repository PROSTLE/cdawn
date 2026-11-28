#!/bin/bash
# 500 m twin check of main c0dc131 (2026-11-29): 20 flights, uavsim_forest_500, fleet 24, conveyor, seeds 1-5,
# R_COMM 50/100, baseline/fail1, 2 at a time. Run from the repo root:  bash eval_results/f500_c0dc131_20261129/run.sh
# fly.py is km1000_20261123/fly.py with only the scenario and the log folder changed; fly15.py is b15_20261125/fly15.py
# (disk design cache) pointing at it. Records go to records/ (a record already there is not flown again).
HERE=eval_results/f500_c0dc131_20261129
source .venv/bin/activate
for s in 1 2 3 4 5; do for rc in 50 100; do for p in baseline fail1; do echo "$rc $s $p"; done; done; done | \
  xargs -P 2 -L 1 bash -c 'python '"$HERE"'/fly15.py . conveyor "$0" "$1" "$2" '"$HERE"'/records 2>>'"$HERE"'/err.log'
echo ALL_DONE
