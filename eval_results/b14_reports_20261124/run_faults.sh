#!/bin/bash
# B14-3 task 2: the four fault profiles on the pivot line, R_COMM 50 and 100, seeds 1-5, fleet 24 (twin).
cd "$(dirname "$0")" || exit 1
source .venv/bin/activate
OUT=${OUT_ROOT:?set OUT_ROOT to the b14-reports checkout}/eval_results/b14_reports_20261124/faults_5439ba7
export OUT
{ for s in 1 2 3 4 5; do for r in 50 100; do for p in fail3 relay_loss ber_1e-4 gcs_outage; do echo "$r $s $p"; done; done; done; } |
xargs -P 6 -L 1 bash -c 'python eval_results/b14_20261124/fly.py . conveyor $0 $1 $2 $OUT'
echo ALL_DONE
