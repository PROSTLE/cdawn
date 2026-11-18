#!/usr/bin/env bash
# B02 sixth review: re-flights on 487ddea from a clean worktree (seed 1). bash run_flights.sh <worktree>
set -u
export WT=$1
HERE=$(cd "$(dirname "$0")" && pwd)
source "$HERE/../../.venv/bin/activate"
cd "$WT"
git rev-parse HEAD > $HERE/flights_commit.txt; git status --porcelain -- cdawn scenarios >> $HERE/flights_commit.txt
O=$HERE/runs
mkdir -p $O/plain $O/delayed $O/delayed24 $O/drops $O/r85
{
  echo "plain baseline 100"; echo "plain baseline 50"
  echo "delayed baseline 100"; echo "delayed baseline 50"
  echo "delayed24 baseline 100"
  echo "drops drop_rot900 100"; echo "drops drop_rot600 50"; echo "drops drop_rot1500 100"
  echo "r85 baseline 85"
} | xargs -P 9 -L 1 bash -c '
  case "$0" in
    plain|r85|drops) python '"$HERE"'/fly_review.py --profile "$1" --rcomm "$2" --seed 1 --out '"$O"'/$0 > '"$O"'/$0/$1_r$2.out 2>&1 || echo "FAILED $0 $*" ;;
    delayed) REVIEW_FIRST_ARM_S=20.25 REVIEW_ARM_S=7.3 python '"$HERE"'/fly_review.py --profile "$1" --rcomm "$2" --seed 1 --out '"$O"'/$0 > '"$O"'/$0/$1_r$2.out 2>&1 || echo "FAILED $0 $*" ;;
    delayed24) REVIEW_FIRST_ARM_S=24.0 REVIEW_ARM_S=7.3 python '"$HERE"'/fly_review.py --profile "$1" --rcomm "$2" --seed 1 --out '"$O"'/$0 > '"$O"'/$0/$1_r$2.out 2>&1 || echo "FAILED $0 $*" ;;
  esac'
echo ALL_DONE
