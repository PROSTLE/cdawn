#!/bin/bash
# Mid-flight BER jump / pulse (twin), 1 km, fleet 24, conveyor, 3500 s, as run_extra.sh. Waits for the fleet-20 500 m
# batch (160 records in rec_500_f20, its xargs PID 7137 gone). Baselines are flown through the same wrapper for the
# windowed comparison (their metrics are checked against ../final_20261129/rec_1km). Logs deleted after each record.
#   bash extra/run_ber.sh 3
cd "$(dirname "$0")/.."; N=$1
until [ "$(ls rec_500_f20 | wc -l)" -ge 160 ] && ! ps -p 7137 >/dev/null; do sleep 30; done
echo "START $(date)"
source ../cdawn_q4fly/.venv/bin/activate
export B15_CACHE=$PWD/design_cache
{
  for s in 1 2 3 4 5; do echo "50 $s baseline"; echo "50 $s berjump_1e-1"; echo "50 $s berpulse_1e-1"; done
  for s in 1 2 3 4 5; do echo "100 $s baseline"; echo "100 $s berjump_1e-1"; done
} | xargs -P $N -L 1 bash -c 'python extra/fly_ber.py h1km/fly15.py code conveyor "$0" "$1" "$2" extra/rec_ber_1km 2>>extra/err_ber.log; rm -rf code/runs/km1000/conveyor_"$2"_r"$0"_s"$1"'
echo "ALL_DONE $(date)"
