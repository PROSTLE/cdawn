#!/bin/bash
# B14-6 (twin): 32a07ba (the surplus as roles + policy.takeover_outer_spares) flies event-identically to 59239f8 (a bare
# 3), switch on: cells with takeovers (R_COMM 100 relay_loss seeds 4-8, fail3 seed 5) and without (R_COMM 50 relay_loss
# seeds 1-3). Compare with same_flights.py. Run from the repository root:  bash eval_results/b14_takeover3_20261125/run_carry.sh
W=$(pwd); E=$W/eval_results/b14_takeover3_20261125
export DRIVER=$W/eval_results/b14_takeover2_20261125/fly.py PAR=8
ON='{"overrides":{"policy":{"takeover":true}},"tag":"to"}'
F=$W/../cdawn_to3_fly_32a07ba; O=$E/carry_32a07ba
FLY=$F OUT=$O SEEDS="4 5 6 7 8" RCOMMS="100" PROFILES="relay_loss" EXTRA="$ON" bash $E/run_v3.sh
FLY=$F OUT=$O SEEDS="5" RCOMMS="100" PROFILES="fail3" EXTRA="$ON" bash $E/run_v3.sh
FLY=$F OUT=$O SEEDS="1 2 3" RCOMMS="50" PROFILES="relay_loss" EXTRA="$ON" bash $E/run_v3.sh
echo CARRY_DONE
