#!/usr/bin/env bash
# B02 sixth review: today's code (487ddea) with slowed landings. bash run_slowland.sh <worktree at 487ddea>
set -u
export WT=$1
HERE=$(cd "$(dirname "$0")" && pwd)
source "$HERE/../../.venv/bin/activate"
cd "$WT"
O=$HERE/runs/slowland; mkdir -p $O
printf "%s\n" "6 50" "11 50" "11 100" "11 75" | xargs -P 4 -L 1 bash -c '
  mkdir -p '"$O"'/x$0; REVIEW_LAND_EXTRA_S=$0 python '"$HERE"'/fly_slowland.py --profile baseline --rcomm $1 --seed 1 \
    --out '"$O"'/x$0 > '"$O"'/x$0/baseline_r$1.out 2>&1 || echo "FAILED $0 $1"'
echo ALL_DONE
