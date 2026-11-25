#!/bin/bash
# B14-6 (twin): the gate cells with the switch off on the v3 commit, seeds 1-20, for the switch-on vs switch-off table
# on one code base (the merged 07 D228 and D232 drop out). R_COMM 50 relay_loss is in run_rest.sh step 2.
# Run from the repository root, with the flight worktree beside it:  bash eval_results/b14_takeover3_20261125/run_off.sh
W=$(pwd); E=$W/eval_results/b14_takeover3_20261125
export DRIVER=$W/eval_results/b14_takeover2_20261125/fly.py PAR=8
S20="$(seq -s ' ' 1 20)"
FLY=$W/../cdawn_to3_fly_59239f8 OUT=$E/off_59239f8 SEEDS="$S20" RCOMMS="50 100" PROFILES="fail1 fail3" EXTRA= \
  bash $E/run_v3.sh
FLY=$W/../cdawn_to3_fly_59239f8 OUT=$E/off_59239f8 SEEDS="$S20" RCOMMS="100" PROFILES="relay_loss" EXTRA= \
  bash $E/run_v3.sh
echo OFF_DONE
