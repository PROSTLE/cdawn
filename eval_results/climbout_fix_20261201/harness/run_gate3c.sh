#!/bin/bash
# Gates 3 + 4 (twin), continued at 6 workers from run_gate3.sh's job list (same flights, same harness, same events kept).
# Each flight takes a lock folder locks/<tag> (mkdir is atomic) so no two runners fly one flight; finished flights (fence
# verdict present) are skipped. The first jobs "W:<pid>" hold a worker slot until that PID (a flight of the first
# runner, already locked) ends, so at most 6 flights run at once.   bash run_gate3c.sh <pid> <pid> <pid>
cd "$(dirname "$0")"; export B=$PWD ROOT=$PWD/code OUT=$PWD/rec_1km; mkdir -p $OUT locks
source /Users/aryankalra/Desktop/iitb/cdawn_q4fly/.venv/bin/activate
export B15_CACHE=$PWD/design_cache
export H=/Users/aryankalra/Desktop/iitb/final_twin_20261129/h1km/fly15.py
export FW=$ROOT/eval_results/geofence_20261130/fence_watch.py
echo "start $(date)"
{ for p in "$@"; do echo "W:$p:x"; done
  for s in 1 2 3 4 5 6 7 8 9 10; do for rc in 50 100; do
    for p in baseline fail1 fail2 fail3 gcs_outage ber_1e-4 emergency combined; do echo "$rc:$s:$p"; done; done; done; } | \
  xargs -P 6 -n 1 bash -c 'IFS=: read rc s p <<< "$0";
    if [ "$rc" = W ]; then while kill -0 $s 2>/dev/null; do sleep 10; done; exit 0; fi
    t=conveyor_${p}_r${rc}_s${s}
    [ -f $OUT/fence_$t.json ] && exit 0
    mkdir locks/$t 2>/dev/null || exit 0
    rm -f "${OUT:?}/${t:?}.json"; rm -rf "${ROOT:?}/runs/km1000/${t:?}"
    python $FW $ROOT $OUT/fence_$t.json $H $ROOT conveyor $rc $s $p $OUT 2>>$B/err_gate3.log
    grep -h "\"ev\": \"emergency\|\"ev\": \"excursion_\|\"ev\": \"sweep_turn" $ROOT/runs/km1000/$t/*/events.jsonl $ROOT/runs/km1000/$t/*/judge.jsonl > $OUT/ev_$t.jsonl 2>/dev/null
    rm -rf "${ROOT:?}/runs/km1000/${t:?}"'
echo "ALL_DONE $(date)"
