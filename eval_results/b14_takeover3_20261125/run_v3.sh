#!/bin/bash
# B14-6 batch (twin): `../b14_takeover2_20261125/run_gate.sh` with the ranges as a variable (R_COMM 75 for the generality
# check). Run from a flight worktree at the commit under test (each flight imports cdawn at its start).
#   FLY=<flight worktree> OUT=<records dir> SEEDS="1 2 ..." RCOMMS="50 100" PROFILES="fail1 fail3 relay_loss" \
#   EXTRA='{"overrides":{"policy":{"takeover":true}},"tag":"to"}' DRIVER=<fly.py> PAR=8 bash run_v3.sh
cd "${FLY:?set FLY to the flight worktree}" || exit 1
source .venv/bin/activate
export OUT EXTRA DRIVER
{ for s in ${SEEDS:?}; do for r in ${RCOMMS:-50 100}; do for p in ${PROFILES:?}; do echo "$r $s $p"; done; done; done; } |
xargs -P ${PAR:-8} -L 1 bash -c 'python "$DRIVER" . conveyor $0 $1 $2 "$OUT" ${EXTRA:+"$EXTRA"}'
echo ALL_DONE
