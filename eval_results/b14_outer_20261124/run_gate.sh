#!/bin/bash
# Gate set for the outer-search change (twin): R_COMM 50 seeds 1-10, R_COMM 100 seeds 1-5, baseline and fail1.
#   bash run_gate.sh <repo worktree> <out dir (relative)> [overrides JSON] [parallel]
source "$(dirname "$0")/../../.venv/bin/activate"
export REPO=$1 OUT=$2 OV=${3:-"{}"} FLY=eval_results/km1000_20261123/fly.py
P=${4:-7}
{ for s in 1 2 3 4 5 6 7 8 9 10; do for p in baseline fail1; do echo "50 $s $p"; done; done
  for s in 1 2 3 4 5; do for p in baseline fail1; do echo "100 $s $p"; done; done; } |
  xargs -P "$P" -L 1 bash -c 'python "$FLY" "$REPO" conveyor $0 $1 $2 "$OUT" "$OV"'
echo ALL_DONE
