#!/bin/bash
# Second runner of run_gate3.sh's job list, taken from the other end (more workers once gate 2 is done). A flight is
# skipped if its fence verdict exists or the first runner's log folder for it exists (in flight there).
cd "$(dirname "$0")"; export B=$PWD ROOT=$PWD/code OUT=$PWD/rec_1km; mkdir -p $OUT
source /Users/aryankalra/Desktop/iitb/cdawn_q4fly/.venv/bin/activate
export B15_CACHE=$PWD/design_cache
export H=/Users/aryankalra/Desktop/iitb/final_twin_20261129/h1km/fly15.py
export FW=$ROOT/eval_results/geofence_20261130/fence_watch.py
echo "start $(date)"
for s in 10 9 8 7 6 5 4 3 2 1; do for rc in 100 50; do
  for p in combined emergency ber_1e-4 gcs_outage fail3 fail2 fail1 baseline; do echo "$rc:$s:$p"; done; done; done | \
  xargs -P ${1:-4} -n 1 bash -c 'IFS=: read rc s p <<< "$0"; t=conveyor_${p}_r${rc}_s${s};
    [ -f $OUT/fence_$t.json ] && exit 0
    [ -d $ROOT/runs/km1000/$t ] && exit 0
    rm -f "${OUT:?}/${t:?}.json"
    python $FW $ROOT $OUT/fence_$t.json $H $ROOT conveyor $rc $s $p $OUT 2>>$B/err_gate3b.log
    grep -h "\"ev\": \"emergency\|\"ev\": \"excursion_\|\"ev\": \"sweep_turn" $ROOT/runs/km1000/$t/*/events.jsonl $ROOT/runs/km1000/$t/*/judge.jsonl > $OUT/ev_$t.jsonl 2>/dev/null
    rm -rf "${ROOT:?}/runs/km1000/${t:?}"'
echo "ALL_DONE $(date)"
