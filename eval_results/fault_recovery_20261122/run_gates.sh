#!/usr/bin/env bash
# B04's gate set (B05's fly_b05gate.sh: 50 flights) and/or B02's check set (17 flights) in a worktree pinned to a commit,
# relative out dirs, at most J flights at a time.   bash run_gates.sh <worktree> <J> gate|check|both <out prefix>
set -u
WT=$1; J=$2; WHAT=$3; P=${4:-runs/fr}
cd "$WT"
mkdir -p eval_results/w4_20261119
cp eval_results/b05_recall_20261119/fly_b05gate.sh eval_results/w4_20261119/fly_b05gate.sh
case $WHAT in gate|both) bash eval_results/w4_20261119/fly_b05gate.sh "${P}_gate" "$J" ;; esac
case $WHAT in check|both) bash eval_results/b02_worker7_20261118/check_set.sh "${P}_check" "$J" ;; esac
echo GATES_DONE
