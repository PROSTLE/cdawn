#!/usr/bin/env bash
# B02 seventh review: the split chain (run from a worktree of 9a769af) with spare drones on their pads, to check that a
# B04 gate "a lost drone's later turns are flown by a spare" is reachable.  bash run_spares.sh <worktree of 9a769af>
set -u
cd "$1" && source .venv/bin/activate
R=eval_results/b02_review7_20261118; d=$R/spares_$(git rev-parse --short HEAD); mkdir -p $d
{
  echo "1 baseline 50"; echo "1 fail1 50"; echo "1 fail1_t750 50"; echo "1 fail1_t900 50"; echo "2 fail1 50"
  echo "1 fail1 100"; echo "1 fail3 50"
} | xargs -P 7 -L 1 bash -c '
  o='"$d"'/n$0; mkdir -p $o
  REVIEW_SPARES=$0 python '"$R"'/fly_fleet.py --profile $1 --rcomm $2 --seed 1 --out $o > $o/$1_r$2.out 2>&1 || echo "FAILED $0 $*"'
echo ALL_DONE
