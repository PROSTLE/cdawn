#!/bin/bash
# One twin T3 flight on the climb-out fix (climbout_fix_20261201, twin only), under fence_watch.py, as
# final_rerun_35b_20261201/job.sh flies it (same harness t3/fly15_t3.py, copied unchanged):
#   bash job_t3.sh <set> <mode> <R_COMM> <seed> <profile>     set: t3_rs15 | t3_rs25 | t3_rs30
# Writes rec_t3/<tag>.json and rec_t3/fence_<tag>.json; a flight with both is skipped; the log is deleted after.
cd "$(dirname "$0")"; S=$1 M=$2 RC=$3 SD=$4 P=$5
ROOT=$PWD/code FW=$PWD/code/eval_results/geofence_20261130/fence_watch.py
case $S in
  t3_rs15) X='{"tag": "t3_rs15", "params": {"R_SAFE": 15}}' ;;
  t3_rs25) X='{"tag": "t3_rs25", "params": {"R_SAFE": 25}}' ;;
  t3_rs30) X='{"tag": "t3_rs30", "params": {"R_SAFE": 30}}' ;;
  *) echo "unknown set $S" >&2; exit 2 ;;
esac
OUT=rec_t3 TAG=${M}_${P}_r${RC}_s${SD}_${S}; mkdir -p $OUT
F=$OUT/fence_$TAG.json R=$OUT/$TAG.json
[ -f $F ] && [ -f $R ] && exit 0
rm -f $R $F; rm -rf $ROOT/runs/km1000/$TAG
python $FW $ROOT $PWD/$F t3/fly15_t3.py $ROOT $M $RC $SD $P $PWD/$OUT "$X" 2>>err_$S.log
rm -rf $ROOT/runs/km1000/$TAG
