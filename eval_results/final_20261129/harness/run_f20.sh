#!/bin/bash
# 500 m final batch at fleet 20 (the organisers' 500 m fleet), otherwise as run.sh 500:
# hand-in code code/ (217af60), conveyor, seeds 1-10, R_COMM 50/100, 8 profiles, 3500 s. Records in rec_500_f20/
# (<mode>_<profile>_r<R_COMM>_s<seed>_n20.json); each flight's log folder deleted after its record.  bash run_f20.sh 3
cd "$(dirname "$0")"; N=$1
source ../cdawn_q4fly/.venv/bin/activate
export B15_CACHE=$PWD/design_cache
for s in 1 2 3 4 5 6 7 8 9 10; do for rc in 50 100; do
  for p in baseline fail1 fail2 fail3 gcs_outage ber_1e-4 emergency combined; do echo "$rc $s $p"; done; done; done | \
  xargs -P $N -L 1 bash -c 'python h500/fly15.py code conveyor "$0" "$1" "$2" rec_500_f20 '"'"'{"fleet": 20}'"'"' 2>>err_500_f20.log; rm -rf code/runs/f500/conveyor_"$2"_r"$0"_s"$1"_n20'
echo ALL_DONE
