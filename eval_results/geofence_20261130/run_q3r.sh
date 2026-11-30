#!/bin/bash
# Gate 2 (twin): the Q3 re-fly's inject runs on flight A's layout, R_COMM 100, 3500 s, on the fix (code tree $1),
# every pose judged against the organisers' geofence by fence_watch.py. bash run_q3r.sh <code tree> <out dir> [workers]
cd "$(dirname "$0")"; export ROOT=$(cd "$1" && pwd) OUT=$2; mkdir -p "$OUT"
source /Users/aryankalra/Desktop/iitb/cdawn_q4fly/.venv/bin/activate
export B15_CACHE=/Users/aryankalra/Desktop/iitb/final_twin_20261129/design_cache
export H=$ROOT/eval_results/flights_1km_20261127/fly_twin_combo.py INJ=$PWD/../q3r_combined_20261130/inject
printf '%s\n' none a b ab outage loss emerg all | xargs -P ${3:-4} -n 1 bash -c \
  'python fence_watch.py $ROOT $OUT/fence_$0.json $H --root $ROOT --rcomm 100 --duration 3500 --inject $INJ/$0.jsonl --out $OUT --tag $0 > $OUT/$0.out 2>&1; rm -rf $OUT/twin_logs_$0'
echo ALL_DONE
