#!/bin/bash
# Gate 1 (twin): the final batch's harness (final_twin_20261129/h1km/fly15.py, fleet 24, conveyor, --vary, 3500 s) on
# the fix, R_COMM 50 and 100, seeds 1-5, baseline / fail1 / fail3 / combined; every pose judged by fence_watch.py.
#   RCS="100" bash run_batch.sh <code tree with duration_s 3500> <out dir> [workers]   (RCS: ranges, default "50 100")
cd "$(dirname "$0")"; export ROOT=$(cd "$1" && pwd) OUT=$(mkdir -p "$2" && cd "$2" && pwd) W=$PWD
source /Users/aryankalra/Desktop/iitb/cdawn_q4fly/.venv/bin/activate
export B15_CACHE=/Users/aryankalra/Desktop/iitb/final_twin_20261129/design_cache
export H=/Users/aryankalra/Desktop/iitb/final_twin_20261129/h1km/fly15.py
for s in 1 2 3 4 5; do for rc in ${RCS:-50 100}; do for p in baseline fail1 fail3 combined; do echo "$rc:$s:$p"; done; done; done | \
  xargs -P ${3:-4} -n 1 bash -c 'IFS=: read rc s p <<< "$0"; t=conveyor_${p}_r${rc}_s${s};
    python $W/fence_watch.py $ROOT $OUT/fence_$t.json $H $ROOT conveyor $rc $s $p $OUT 2>>$OUT/err.log; rm -rf $ROOT/runs/km1000/$t'
echo ALL_DONE
