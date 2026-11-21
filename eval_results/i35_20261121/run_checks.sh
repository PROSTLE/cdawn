#!/usr/bin/env bash
# I35 check: B05's bridge gate (50 flights) then B02's check set (17 flights) in one worktree, relative out dirs.
set -u
WT=$1; J=${2:-2}
cd "$WT"
mkdir -p eval_results/w4_20261119
cp eval_results/b05_recall_20261119/fly_b05gate.sh eval_results/w4_20261119/fly_b05gate.sh
bash eval_results/w4_20261119/fly_b05gate.sh runs/i35_gate "$J"
bash eval_results/b02_worker7_20261118/check_set.sh runs/i35_check "$J"
echo CHECKS_DONE
