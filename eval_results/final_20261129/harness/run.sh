#!/bin/bash
# Final twin batch, the hand-in design (policy.mode conveyor, fleet 24) on code/ (main 217af60, duration 3500 s).
#   bash run.sh <1km|500> <workers>
# fly15.py/fly.py = eval_results/{km1000_20261123,f500_c0dc131_20261129}/ copies. Each flight's log folder is deleted
# after its record is written (disk); records in rec_<world>/.
cd "$(dirname "$0")"; W=$1; N=$2
source ../cdawn_q4fly/.venv/bin/activate
export B15_CACHE=$PWD/design_cache
H=h$W; [ "$W" = 1km ] && LOGS=code/runs/km1000 || LOGS=code/runs/f500
for s in 1 2 3 4 5 6 7 8 9 10; do for rc in 50 100; do
  for p in baseline fail1 fail2 fail3 gcs_outage ber_1e-4 emergency combined; do echo "$rc $s $p"; done; done; done | \
  xargs -P $N -L 1 bash -c 'python '"$H"'/fly15.py code conveyor "$0" "$1" "$2" rec_'"$W"' 2>>err_'"$W"'.log; rm -rf '"$LOGS"'/conveyor_"$2"_r"$0"_s"$1"'
echo ALL_DONE
