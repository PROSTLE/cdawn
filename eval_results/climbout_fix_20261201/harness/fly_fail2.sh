#!/bin/bash
# Gate 2 (new): the gate-3 flight that broke on 9907739 (fail2 R_COMM 100 seed 1, 07 D266), on the current code tree,
# under fence_watch.py, log deleted after. Twin.
cd "$(dirname "$0")"; source /Users/aryankalra/Desktop/iitb/cdawn_q4fly/.venv/bin/activate
export B15_CACHE=$PWD/design_cache ROOT=$PWD/code
t=conveyor_fail2_r100_s1
python $ROOT/eval_results/geofence_20261130/fence_watch.py $ROOT $PWD/rec_g2/fence_$t.json /Users/aryankalra/Desktop/iitb/final_twin_20261129/h1km/fly15.py $ROOT conveyor 100 1 fail2 $PWD/rec_g2 2>>err_g2.log
rm -rf "/Users/aryankalra/Desktop/iitb/climbout_fix_20261201/code/runs/km1000/$t"
echo "DONE $(date)"
