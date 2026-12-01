#!/bin/bash
# Gates 3 + 4 (twin): the final batch of final_twin_91f_20261130/run.sh (eval_results/final_91f_20261130/harness/run.sh)
# re-flown on the climb-out fix: fleet 24, conveyor, --vary, seeds 1-10, R_COMM 50 and 100, 8 profiles, 3500 s, the same
# fly15.py, every flight under fence_watch.py. As emergency_dispatch_20261201/run2.sh, each flight's emergency and
# outer-search events and the judge's emergency_covered lines are kept in rec_1km/ev_<tag>.jsonl before its log is
# deleted (gate 4 reads them for the 40 emergency / combined flights).   bash run_gate3.sh [workers]
cd "$(dirname "$0")"; export B=$PWD ROOT=$PWD/code OUT=$PWD/rec_1km; mkdir -p $OUT
source /Users/aryankalra/Desktop/iitb/cdawn_q4fly/.venv/bin/activate
export B15_CACHE=$PWD/design_cache
export H=/Users/aryankalra/Desktop/iitb/final_twin_20261129/h1km/fly15.py
export FW=$ROOT/eval_results/geofence_20261130/fence_watch.py
echo "start $(date)"
for s in 1 2 3 4 5 6 7 8 9 10; do for rc in 50 100; do
  for p in baseline fail1 fail2 fail3 gcs_outage ber_1e-4 emergency combined; do echo "$rc:$s:$p"; done; done; done | \
  xargs -P ${1:-4} -n 1 bash -c 'IFS=: read rc s p <<< "$0"; t=conveyor_${p}_r${rc}_s${s};
    [ -f $OUT/fence_$t.json ] && exit 0
    rm -f "${OUT:?}/${t:?}.json"; rm -rf "${ROOT:?}/runs/km1000/${t:?}"
    python $FW $ROOT $OUT/fence_$t.json $H $ROOT conveyor $rc $s $p $OUT 2>>$B/err_gate3.log
    grep -h "\"ev\": \"emergency\|\"ev\": \"excursion_\|\"ev\": \"sweep_turn" $ROOT/runs/km1000/$t/*/events.jsonl $ROOT/runs/km1000/$t/*/judge.jsonl > $OUT/ev_$t.jsonl 2>/dev/null
    rm -rf $ROOT/runs/km1000/$t'
echo "ALL_DONE $(date)"
