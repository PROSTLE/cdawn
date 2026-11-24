#!/bin/bash
# B14-3 task 3: main's band (66f9f91, as roll_66f9f91) on seeds 11-20, R_COMM 50 and 100, baseline and fail1 (twin, fleet 24).
cd "$(dirname "$0")" || exit 1
source .venv/bin/activate
# (started after the fault batch had ended)
OUT=${OUT_ROOT:?set OUT_ROOT to the b14-reports checkout}/eval_results/b14_reports_20261124/band_66f9f91
export OUT
{ for s in $(seq 11 20); do for r in 100 50; do for p in baseline fail1; do echo "$r $s $p"; done; done; done; } |
xargs -P ${PAR:-6} -L 1 bash -c 'python eval_results/km1000_20261123/fly.py . conveyor $0 $1 $2 $OUT'
echo ALL_DONE
