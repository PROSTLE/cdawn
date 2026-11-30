#!/bin/bash
# Final twin batch re-flown on the geofence-fixed hand-in code 91f002d (2026-11-30 evening). Same as
# final_twin_20261129/run.sh 1km (fleet 24, conveyor, --vary, seeds 1-10, R_COMM 50 and 100, 8 profiles, 3500 s, same
# fly15.py and design cache), but every flight runs under eval_results/geofence_20261130/fence_watch.py, which judges
# every pose against the organisers' geofence (forest + corridor + apron). Twin only.
#   bash run.sh [workers]
cd "$(dirname "$0")"; export B=$PWD ROOT=$PWD/code OUT=$PWD/rec_1km; mkdir -p $OUT
source /Users/aryankalra/Desktop/iitb/cdawn_q4fly/.venv/bin/activate
export B15_CACHE=/Users/aryankalra/Desktop/iitb/final_twin_20261129/design_cache
export H=/Users/aryankalra/Desktop/iitb/final_twin_20261129/h1km/fly15.py
export FW=$ROOT/eval_results/geofence_20261130/fence_watch.py
for s in 1 2 3 4 5 6 7 8 9 10; do for rc in 50 100; do
  for p in baseline fail1 fail2 fail3 gcs_outage ber_1e-4 emergency combined; do echo "$rc:$s:$p"; done; done; done | \
  xargs -P ${1:-4} -n 1 bash -c 'IFS=: read rc s p <<< "$0"; t=conveyor_${p}_r${rc}_s${s};
    [ -f $OUT/fence_$t.json ] && exit 0
    python $FW $ROOT $OUT/fence_$t.json $H $ROOT conveyor $rc $s $p $OUT 2>>$B/err.log; rm -rf $ROOT/runs/km1000/$t'
echo ALL_DONE
