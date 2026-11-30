#!/bin/bash
# Extra twin flights for the Stage 2 report template (packet loss, comms severity, flights with logs kept).
# Same harness as the final batch (../run.sh, ../run_f20.sh): code/ = main 217af60, conveyor, 3500 s, 1 km fleet 24,
# 500 m fleet 20. Lines: <world> <R_COMM> <seed> <profile> <outdir> <keep>. keep=1: mission log on, logs kept.
#   bash extra/run_extra.sh 3
cd "$(dirname "$0")/.."; N=$1
source ../cdawn_q4fly/.venv/bin/activate
export B15_CACHE=$PWD/design_cache
{
  for w in 1km 500; do
    for p in baseline fail3 combined; do [ $w = 500 ] && [ $p != baseline ] && continue; echo "$w 50 1 $p extra/rec_logs 1"; done
  done
  for b in 1e-3 1e-2 1e-1; do for s in 1 2 3 4 5; do echo "1km 50 $s bercurve_$b extra/rec_sev_1km 0"; done; done
  for s in 1 2 3 4 5 6 7 8 9 10; do for rc in 50 100; do for w in 1km 500; do
    echo "$w $rc $s loss_20 extra/rec_loss_$w 0"; done; done; done
} | xargs -P $N -L 1 bash -c '
  w=$0 rc=$1 s=$2 p=$3 out=$4 keep=$5
  if [ $w = 1km ]; then H=h1km/fly15.py; L=code/runs/km1000/conveyor_${p}_r${rc}_s${s}; X="{}"
  else H=h500/fly15.py; L=code/runs/f500/conveyor_${p}_r${rc}_s${s}_n20; X="{\"fleet\": 20}"; fi
  if [ $keep = 1 ]; then
    [ $w = 1km ] && X="{\"tag\": \"logs\"}" || X="{\"fleet\": 20, \"tag\": \"logs\"}"
    python extra/fly_ml.py $H code conveyor $rc $s $p $out "$X" 2>>extra/err_extra.log
  else
    python $H code conveyor $rc $s $p $out "$X" 2>>extra/err_extra.log; rm -rf "$L"
  fi'
echo ALL_DONE
