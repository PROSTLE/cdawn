#!/bin/bash
# One job of the restarted gate 2-4 queue (after the outside SIGTERM at 00:12): job.sh <kind>:<arg>
#   g4:<code dir>         gate 4 twin dry run of inject_q3r_ab at R_COMM 100, 3500 s, on that tree
#   fly:<code>:<out>:<rc:s:p>  one fly15 flight, as run2.sh
cd /Users/aryankalra/Desktop/iitb/emdispatch_twin_20261201; B=$PWD
source /Users/aryankalra/Desktop/iitb/cdawn_q4fly/.venv/bin/activate
export B15_CACHE=/Users/aryankalra/Desktop/iitb/final_twin_20261129/design_cache
H=/Users/aryankalra/Desktop/iitb/final_twin_20261129/h1km/fly15.py
IFS=: read kind a b c <<< "$1"
if [ "$kind" = g4 ]; then
  cd /Users/aryankalra/Desktop/iitb/cdawn_emdispatch/eval_results/flights_1km_20261127
  python fly_twin_combo.py --root $B/$a --rcomm 100 --inject inject/inject_q3r_ab.jsonl --duration 3500 \
    --out $B/gate4 --tag q3r_ab_$a > $B/gate4/q3r_ab_$a.out 2>&1
  exit 0
fi
ROOT=$B/$a OUT=$B/$b; IFS=. read rc s p <<< "$c"; t=conveyor_${p}_r${rc}_s${s}
[ -f $OUT/fence_$t.json ] && exit 0
python $ROOT/eval_results/geofence_20261130/fence_watch.py $ROOT $OUT/fence_$t.json $H $ROOT conveyor $rc $s $p $OUT 2>>$OUT/err.log
grep -h "\"ev\": \"emergency\|\"ev\": \"excursion_\|\"ev\": \"sweep_turn" $ROOT/runs/km1000/$t/*/events.jsonl $ROOT/runs/km1000/$t/*/judge.jsonl > $OUT/ev_$t.jsonl 2>/dev/null
rm -rf $ROOT/runs/km1000/$t
echo "$t done $(date +%H:%M)"
