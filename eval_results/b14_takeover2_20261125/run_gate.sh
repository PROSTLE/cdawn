#!/bin/bash
# B14-5 gate batch (twin, fleet 24): fail1, fail3, relay_loss at R_COMM 50 and 100 on the given seeds, plus baseline
# flights for the identity check. Run from a flight worktree at the commit under test (never the working checkout:
# each flight imports cdawn at its start).
#   FLY=<flight worktree> OUT=<records dir> SEEDS="1 2 ..." PROFILES="fail1 fail3 relay_loss" \
#   EXTRA='{"overrides":{"policy":{"takeover":true}},"tag":"to"}' DRIVER=<fly.py> PAR=8 bash run_gate.sh
cd "${FLY:?set FLY to the flight worktree}" || exit 1
source .venv/bin/activate
export OUT EXTRA DRIVER
{ for s in ${SEEDS:?}; do for r in 50 100; do for p in ${PROFILES:?}; do echo "$r $s $p"; done; done; done; } |
xargs -P ${PAR:-8} -L 1 bash -c 'python "$DRIVER" . conveyor $0 $1 $2 "$OUT" ${EXTRA:+"$EXTRA"}'
echo ALL_DONE
