#!/bin/bash
# B14-3 task 3: the 20-seed table on the pivot line (twin, fleet 24): R_COMM 100 seeds 1-20, R_COMM 50 seeds 11-20
# (seeds 1-10 at R_COMM 50 are the records of twin_29d5e8a, the same R_COMM 50 design), baseline and fail1.
cd "$(dirname "$0")" || exit 1
source .venv/bin/activate
OUT=${OUT_ROOT:?set OUT_ROOT to the b14-reports checkout}/eval_results/b14_reports_20261124/table_5439ba7
export OUT
{ for s in $(seq 1 20); do for p in baseline fail1; do echo "100 $s $p"; done; done
  for s in $(seq 11 20); do for p in baseline fail1; do echo "50 $s $p"; done; done; } |
xargs -P ${PAR:-3} -L 1 bash -c 'python eval_results/b14_20261124/fly.py . conveyor $0 $1 $2 $OUT'
echo ALL_DONE
