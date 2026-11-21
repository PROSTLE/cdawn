#!/bin/bash
# the 20-flight blackout set (07 D195) in tree $1 into $2, $3 at a time (as the previous B05 session's run_blk.sh)
T=$1; OUT=$2; J=${3:-3}; mkdir -p $OUT; cd $T
PY=/Users/aryankalra/Desktop/iitb/cdawn/.venv/bin/python
for p in blk_trace blk_late; do for r in 50 100; do for s in 1 2 3 4 5; do echo "$p $r $s"; done; done; done | \
  xargs -P $J -L 1 bash -c 'SPARES=1 '"$PY"' eval_results/b05_blackout_20261121/fly_blackout.py --profile $0 --rcomm $1 --seed $2 --out '"$OUT"'/$0_s$2_r$1 > '"$OUT"'/$0_s$2_r$1.out 2>&1'
echo finished $T
