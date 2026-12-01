#!/bin/bash
# One twin flight of the 747332d re-run (final_rerun_747_20261201, twin only), under fence_watch.py:
#   bash job.sh <set> <mode> <R_COMM> <seed> <profile>
# Harnesses are the originals' (final_twin_20261129: h1km/fly15.py, t3/fly15_t3.py, extra/fly_ml.py, extra/fly_ber.py),
# unchanged. Every flight writes rec_<set>/<tag>.json and rec_<set>/fence_<tag>.json (fence_watch.py's verdict).
# A flight with both files is skipped; a record without its fence verdict (stopped mid-write) is flown again.
#   set: t3 | t3_rs15 | t3_rs25 | t3_tm10 | t3_tm8 | t3_rs35  -> t3/fly15_t3.py into rec_t3/
#        logs -> extra/fly_ml.py h1km/fly15.py (mission log on, log kept) into rec_logs/, log moved to extra/logs/<tag>/
#        loss | sev -> h1km/fly15.py into rec_loss_1km/ | rec_sev_1km/
#        ber  -> extra/fly_ber.py h1km/fly15.py into rec_ber_1km/
cd "$(dirname "$0")"; S=$1 M=$2 RC=$3 SD=$4 P=$5
ROOT=$PWD/code FW=$PWD/code/eval_results/geofence_20261130/fence_watch.py H=$PWD/h1km/fly15.py
base=${M}_${P}_r${RC}_s${SD}
case $S in
  t3*)  case $S in
          t3) X='{"tag": "t3"}' ;;
          t3_rs15) X='{"tag": "t3_rs15", "params": {"R_SAFE": 15}}' ;;
          t3_rs25) X='{"tag": "t3_rs25", "params": {"R_SAFE": 25}}' ;;
          t3_tm10) X='{"tag": "t3_tm10", "params": {"T_MAX_BATTERY": 10}}' ;;
          t3_tm8) X='{"tag": "t3_tm8", "params": {"T_MAX_BATTERY": 8}}' ;;
          t3_rs35) X='{"tag": "t3_rs35", "params": {"R_SAFE": 35}}' ;;
        esac
        OUT=rec_t3 TAG=${base}_${S}; CMD=(t3/fly15_t3.py $ROOT $M $RC $SD $P $PWD/$OUT "$X") ;;
  logs) OUT=rec_logs TAG=${base}_logs; CMD=(extra/fly_ml.py $H $ROOT $M $RC $SD $P $PWD/$OUT '{"tag": "logs"}') ;;
  loss) OUT=rec_loss_1km TAG=$base; CMD=($H $ROOT $M $RC $SD $P $PWD/$OUT) ;;
  sev)  OUT=rec_sev_1km TAG=$base; CMD=($H $ROOT $M $RC $SD $P $PWD/$OUT) ;;
  ber)  OUT=rec_ber_1km TAG=$base; CMD=(extra/fly_ber.py $H $ROOT $M $RC $SD $P $PWD/$OUT) ;;
  *) echo "unknown set $S" >&2; exit 2 ;;
esac
mkdir -p $OUT
F=$OUT/fence_$TAG.json R=$OUT/$TAG.json
[ -f $F ] && [ -f $R ] && exit 0
rm -f $R $F; rm -rf $ROOT/runs/km1000/$TAG            # half-flown: fly again from the start
python $FW $ROOT $PWD/$F "${CMD[@]}" 2>>err_$S.log
if [ $S = logs ]; then
  mkdir -p extra/logs; rm -rf extra/logs/$TAG; mv $ROOT/runs/km1000/$TAG extra/logs/$TAG
else
  rm -rf $ROOT/runs/km1000/$TAG
fi
