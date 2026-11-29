#!/bin/bash
# One flight of the follow-on work (final_twin_20261129, twin only):  bash t3/job.sh <set> <mode> <R_COMM> <seed> <profile>
#   set: refly500 | refly1km  -> the T1/T4 harness (h500/ or h1km/fly15.py) into rec_500/ or rec_1km/
#        t3 | t3_rs15 | t3_rs25 | t3_tm10 | t3_tm8 | t3_rs35 -> t3/fly15_t3.py into rec_t3/ (R_SAFE 15/25/35 m, T_MAX_BATTERY 10/8 min; else 20/20)
#        t5 -> h1km/fly15.py into rec_t5/ (mode frontier: B06 step 7's fallback, "our earlier frontier design")
# The flight's log folder is deleted after its record is written (disk).
cd "$(dirname "$0")/.."; S=$1 M=$2 RC=$3 SD=$4 P=$5
case $S in
  refly500) python h500/fly15.py code $M $RC $SD $P rec_500 2>>err_500.log; rm -rf "code/runs/f500/${M}_${P}_r${RC}_s${SD}" ;;
  refly1km) python h1km/fly15.py code $M $RC $SD $P rec_1km 2>>err_1km.log; rm -rf "code/runs/km1000/${M}_${P}_r${RC}_s${SD}" ;;
  t5)       python h1km/fly15.py code $M $RC $SD $P rec_t5 2>>err_t5.log; rm -rf "code/runs/km1000/${M}_${P}_r${RC}_s${SD}" ;;
  t3*)      case $S in
              t3) X='{"tag": "t3"}' ;;
              t3_rs15) X='{"tag": "t3_rs15", "params": {"R_SAFE": 15}}' ;;
              t3_rs25) X='{"tag": "t3_rs25", "params": {"R_SAFE": 25}}' ;;
              t3_tm10) X='{"tag": "t3_tm10", "params": {"T_MAX_BATTERY": 10}}' ;;
              t3_tm8) X='{"tag": "t3_tm8", "params": {"T_MAX_BATTERY": 8}}' ;;
              t3_rs35) X='{"tag": "t3_rs35", "params": {"R_SAFE": 35}}' ;;
            esac
            python t3/fly15_t3.py code $M $RC $SD $P rec_t3 "$X" 2>>err_t3.log; rm -rf "code/runs/km1000/${M}_${P}_r${RC}_s${SD}_${S}" ;;
esac
