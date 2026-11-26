#!/bin/zsh
# W9.2 F5 fix (07 D240, D241), twin: R_COMM 50 / R_SAFE 20, seeds 1-3, four lanes of three flights (at most 4 at a
# time: the Mac is shared). Run from the repository root with the venv active:
#     zsh eval_results/w92_params_1km_20261126/run_f5.sh
OUT=eval_results/w92_params_1km_20261126/records_f5
FLY=eval_results/w92_params_1km_20261126/fly_w92.py
D='[{"t":300,"name":"t_max_battery_min","value":10}]'
DR='[{"t":300,"name":"t_max_battery_min","value":10},{"t":900,"name":"t_max_battery_min","value":20}]'
R='[{"t":300,"name":"t_max_battery_min","value":20}]'
fly() { python $FLY --root . --out $OUT --rcomm 50 "$@" }
( for s in 1 2 3; do fly --seed $s --changes "$D" --tag live_tm20to10; done ) &
( for s in 1 2 3; do fly --seed $s --changes "$DR" --tag live_tm20to10to20; done ) &
( for s in 1 2 3; do fly --seed $s --tag f5base; done ) &
( for s in 1 2 3; do fly --tmax 10 --seed $s --changes "$R" --tag live_tm10to20; done ) &
wait
