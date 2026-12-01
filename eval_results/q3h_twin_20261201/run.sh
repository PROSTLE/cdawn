#!/bin/bash
# q3h twin dry run: q3f's inject (inject_q3r_ab.jsonl) on 28a8ae8, flight A's layout, R_COMM 100, 3500 s, under fence_watch.
W=/Users/aryankalra/Desktop/iitb/q3h_twin_20261201; D=$W/code_28a8ae8
source /Users/aryankalra/Desktop/iitb/cdawn_q4fly/.venv/bin/activate
export B15_CACHE=/Users/aryankalra/Desktop/iitb/final_twin_20261129/design_cache
cd $D/eval_results/flights_1km_20261127
python $D/eval_results/geofence_20261130/fence_watch.py $D $W/out/fence_q3h_28a8ae8.json fly_twin_combo.py \
  --root $D --rcomm 100 --inject inject/inject_q3r_ab.jsonl --duration 3500 --out $W/out --tag q3h_28a8ae8
echo "exit $? $(date +%H:%M:%S)"
