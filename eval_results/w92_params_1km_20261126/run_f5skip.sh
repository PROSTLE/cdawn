#!/bin/zsh
# W9.2 F5 follow-up (07 D242), twin: run_f5.sh's four lanes re-flown on the land-out skip, records to records_f5skip/
# (run_f5.sh's own records_f5/ are kept as flown; fly_w92.py skips a record that exists). R_COMM 50 / R_SAFE 20,
# seeds 1-3, at most 4 flights at a time. Run from the repository root with the venv active:
#     zsh eval_results/w92_params_1km_20261126/run_f5skip.sh
OUT=eval_results/w92_params_1km_20261126/records_f5skip
FLY=eval_results/w92_params_1km_20261126/fly_w92.py
D='[{"t":300,"name":"t_max_battery_min","value":10}]'
DR='[{"t":300,"name":"t_max_battery_min","value":10},{"t":900,"name":"t_max_battery_min","value":20}]'
R='[{"t":300,"name":"t_max_battery_min","value":20}]'
fly() { python $FLY --root . --out $OUT --rcomm 50 "$@" }
( for s in 1 2 3; do fly --tmax 10 --seed $s --changes "$R" --tag live_tm10to20; done ) &
( for s in 1 2 3; do fly --seed $s --tag f5base; done ) &
( for s in 1 2 3; do fly --seed $s --changes "$D" --tag live_tm20to10; done ) &
( for s in 1 2 3; do fly --seed $s --changes "$DR" --tag live_tm20to10to20; done ) &
wait
