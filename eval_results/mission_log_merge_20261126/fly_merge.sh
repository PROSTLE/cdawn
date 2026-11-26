#!/bin/bash
# Merge check of the mission log (07 D241) on the merged tree: four flights with the log off (the batch default) and
# two with the twin's log on, against main's own merge-check records (eval_results/b14_merge_20261126/records/).
# Run from the repo root: bash eval_results/mission_log_merge_20261126/fly_merge.sh
set -u
source ../cdawn/.venv/bin/activate 2>/dev/null || source .venv/bin/activate
D=eval_results/mission_log_merge_20261126
F=eval_results/km1000_20261123/fly.py
M=eval_results/mission_log_20261124/identity/fly_mlog.py
{
  echo "python $F . conveyor 50 1 baseline $D/off"
  echo "python $F . conveyor 100 1 baseline $D/off"
  echo "python $F . conveyor 50 1 fail1 $D/off"
  echo "python $F . conveyor 100 1 fail1 $D/off"
  echo "python $M . conveyor 50 1 baseline $D/on"
  echo "python $M . conveyor 100 1 fail1 $D/on"
} | xargs -P 3 -I{} bash -c "{} > /dev/null 2>&1"
