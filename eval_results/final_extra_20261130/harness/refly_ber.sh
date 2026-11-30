#!/bin/bash
# re-fly the 4 records flown before the windows were made uniform (13:44 IST)
cd ~/Desktop/iitb/final_twin_20261129
source ~/Desktop/iitb/cdawn_q4fly/.venv/bin/activate
export B15_CACHE=$PWD/design_cache
one() { python extra/fly_ber.py h1km/fly15.py code conveyor 50 $2 $1 extra/rec_ber_1km && rm -rf code/runs/km1000/conveyor_$1_r50_s$2; }
export -f one
printf "baseline 1\nberjump_1e-1 1\nbaseline 2\nberjump_1e-1 2\n" | xargs -P 3 -L 1 bash -c 'one "$0" "$1"' >> extra/refly_ber.out 2>> extra/err_refly.log
echo ALL_DONE $(date) >> extra/refly_ber.out
