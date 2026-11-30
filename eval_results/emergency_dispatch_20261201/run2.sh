#!/bin/bash
# As run.sh, and before a flight's run dir is removed its emergency and outer-search events and the judge's
# emergency_covered lines are kept in <out>/ev_<tag>.jsonl (the record's dist_events leave them out).
#   bash run2.sh <code dir> <out dir> <workers> <rc:s:p list file>
cd "$(dirname "$0")"; export B=$PWD ROOT=$PWD/$1 OUT=$PWD/$2; mkdir -p $OUT
source /Users/aryankalra/Desktop/iitb/cdawn_q4fly/.venv/bin/activate
export B15_CACHE=/Users/aryankalra/Desktop/iitb/final_twin_20261129/design_cache
export H=/Users/aryankalra/Desktop/iitb/final_twin_20261129/h1km/fly15.py
export FW=$ROOT/eval_results/geofence_20261130/fence_watch.py
cat $4 | xargs -P ${3:-4} -n 1 bash -c 'IFS=: read rc s p <<< "$0"; t=conveyor_${p}_r${rc}_s${s};
    [ -f $OUT/fence_$t.json ] && exit 0
    python $FW $ROOT $OUT/fence_$t.json $H $ROOT conveyor $rc $s $p $OUT 2>>$OUT/err.log
    grep -h "\"ev\": \"emergency\|\"ev\": \"excursion_\|\"ev\": \"sweep_turn" $ROOT/runs/km1000/$t/*/events.jsonl $ROOT/runs/km1000/$t/*/judge.jsonl > $OUT/ev_$t.jsonl 2>/dev/null
    rm -rf $ROOT/runs/km1000/$t'
echo ALL_DONE
