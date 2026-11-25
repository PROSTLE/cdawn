#!/bin/bash
# B14-6: the rest of the twin batch after the relay_loss cell, one batch after another (8 flights at a time).
# Run from the repository root, with the flight worktrees beside it (detached at 59239f8 and at 5439ba7).
W=$(pwd); E=$W/eval_results/b14_takeover3_20261125
V=$W/../cdawn_to3_fly_59239f8; REF=$W/../cdawn_to3_ref5439
export DRIVER=$W/eval_results/b14_takeover2_20261125/fly.py PAR=8
ON='{"overrides":{"policy":{"takeover":true}},"tag":"to"}'
S20="1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20"
# 1. gate: fail1, fail3 at R_COMM 50 and 100, seeds 1-20, switch on
FLY=$V OUT=$E/v3_59239f8 SEEDS="$S20" RCOMMS="50 100" PROFILES="fail1 fail3" EXTRA="$ON" bash $E/run_v3.sh
# 2. switch off on the same commit: R_COMM 50 relay_loss, seeds 1-20 (does the switch change anything at 50?)
FLY=$V OUT=$E/off_59239f8 SEEDS="$S20" RCOMMS="50" PROFILES="relay_loss" EXTRA= bash $E/run_v3.sh
# 3. identity: undisturbed, seeds 1-10, both ranges, switch off and on
FLY=$V OUT=$E/identity_59239f8 SEEDS="1 2 3 4 5 6 7 8 9 10" RCOMMS="50 100" PROFILES="baseline" EXTRA= bash $E/run_v3.sh
FLY=$V OUT=$E/identity_59239f8 SEEDS="1 2 3 4 5 6 7 8 9 10" RCOMMS="50 100" PROFILES="baseline" EXTRA="$ON" bash $E/run_v3.sh
# 4. generality: R_COMM 75 (fleet 24) and fleet 20 at R_COMM 100, fail1 and relay_loss, seeds 1-5, v3 and 5439ba7
FLY=$V OUT=$E/gen_59239f8 SEEDS="1 2 3 4 5" RCOMMS="75" PROFILES="fail1 relay_loss" EXTRA="$ON" bash $E/run_v3.sh
FLY=$V OUT=$E/gen_59239f8 SEEDS="1 2 3 4 5" RCOMMS="100" PROFILES="fail1 relay_loss" \
  EXTRA='{"fleet":20,"overrides":{"policy":{"takeover":true}},"tag":"to"}' bash $E/run_v3.sh
FLY=$REF OUT=$E/gen_ref_5439ba7 SEEDS="1 2 3 4 5" RCOMMS="75" PROFILES="fail1 relay_loss" EXTRA= bash $E/run_v3.sh
FLY=$REF OUT=$E/gen_ref_5439ba7 SEEDS="1 2 3 4 5" RCOMMS="100" PROFILES="fail1 relay_loss" EXTRA='{"fleet":20}' bash $E/run_v3.sh
echo REST_DONE
