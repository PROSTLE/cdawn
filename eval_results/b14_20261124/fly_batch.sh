#!/bin/bash
# Brief B14 twin batch: the pivot line (design_start's choice) on the 1 km mirror, seeds 1-5, R_COMM 50 and 100,
# baseline and fail1, fleet 24, 4 flights at a time (shared Mac). Each flight has its own log folder (fly.py: runs/km1000/<tag>).
# Records: eval_results/b14_20261124/<out>/<tag>.json (<out>: first argument, default twin). Run from the repository root.
cd "$(dirname "$0")/../.." || exit 1
source .venv/bin/activate
OUT=${1:-twin}
export OUT
jobs=()
for s in 1 2 3 4 5; do for r in 50 100; do for p in baseline fail1; do jobs+=("$r $s $p"); done; done; done
printf '%s\n' "${jobs[@]}" | xargs -P 4 -L 1 bash -c 'python eval_results/b14_20261124/fly.py . conveyor $0 $1 $2 eval_results/b14_20261124/$OUT'
echo BATCH_DONE
