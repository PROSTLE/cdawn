#!/usr/bin/env bash
# B02 seventh review: re-fly check-set flights on the adopted commit and sweep the fail1 failure time on both commits.
#   bash run_flights.sh <worktree of 487ddea> <worktree of 9a769af>
set -u
OLD=$1; NEW=$2; R=eval_results/b02_review7_20261118
{
  echo "$NEW fly.py baseline"; echo "$NEW fly.py fail1"; echo "$NEW fly.py combined"
  for t in 450 525 675 750 825 900 1050; do echo "$NEW fly_failtimes.py fail1_t$t"; echo "$OLD fly_failtimes.py fail1_t$t"; done
  echo "$OLD fly.py fail1"
} | xargs -P 8 -L 1 bash -c '
  cd "$0" && source .venv/bin/activate
  d='"$R"'/flights_$(git rev-parse --short HEAD)
  mkdir -p $d
  if [ "$1" = fly.py ]; then drv=eval_results/b02_worker5_20261117/fly.py; else drv='"$R"'/fly_failtimes.py; fi
  python $drv --profile "$2" --rcomm 50 --seed 1 --out $d > $d/$2_r50.out 2>&1 || echo "FAILED $0 $*"'
echo ALL_DONE
