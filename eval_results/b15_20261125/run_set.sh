#!/bin/bash
# Twin flights of brief B15: run_set.sh <code worktree> <out dir> <parallel jobs> "<R_COMM list>" "<seed list>" "<profile list>"
# The flight script is fly15.py: B13's fly.py with the design cached on disk. A record already in the out dir is not flown again.
W=$1; OUT=$2; J=$3; RC=$4; SEEDS=$5; PROF=$6
HERE=$(cd "$(dirname "$0")" && pwd)
PY=${PY:-$HERE/../../.venv/Scripts/python.exe}; [ -x "$PY" ] || PY=$HERE/../../.venv/bin/python
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONUTF8=1
mkdir -p "$OUT"
for s in $SEEDS; do for p in $PROF; do for r in $RC; do echo "$r $s $p"; done; done; done |
  xargs -P "$J" -L 1 bash -c '"$0" "$1" "$2" conveyor "$4" "$5" "$6" "$3" 2>>"$3/err.log" | tee -a "$3/batch.log"' \
    "$PY" "$HERE/fly15.py" "$W" "$OUT"
