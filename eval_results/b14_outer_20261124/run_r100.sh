#!/bin/bash
# R_COMM 100 part of run_gate.sh only (seeds 1-5, baseline and fail1), for a second runner on the same out dir.
source "$(dirname "$0")/../../.venv/bin/activate"
export REPO=$1 OUT=$2 OV=${3:-"{}"} FLY=eval_results/km1000_20261123/fly.py
P=${4:-4}
{ for s in 1 2 3 4 5; do for p in baseline fail1; do echo "100 $s $p"; done; done; } |
  xargs -P "$P" -L 1 bash -c 'python "$FLY" "$REPO" conveyor $0 $1 $2 "$OUT" "$OV"'
echo ALL_DONE
