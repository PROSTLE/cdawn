#!/bin/bash
# Fleet curve on 500 m (2026-11-29): fleets 19 / 20 / 22 (24 is run.sh's records/), the rest as run.sh; 3 at a time.
# Run from the repo root:  bash eval_results/f500_c0dc131_20261129/run_fleet.sh
HERE=eval_results/f500_c0dc131_20261129
source .venv/bin/activate
for n in 19 20 22; do for s in 1 2 3 4 5; do for rc in 50 100; do for p in baseline fail1; do echo "$rc $s $p $n"; done; done; done; done | \
  xargs -P 3 -L 1 bash -c 'python '"$HERE"'/fly15.py . conveyor "$0" "$1" "$2" '"$HERE"'/records_fleet "{\"fleet\": $3}" 2>>'"$HERE"'/err_fleet.log'
echo ALL_DONE
