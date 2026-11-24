#!/bin/bash
# B14-3: the takeover rejoin (be7de96) on the fault set and the 20-seed fail1 cells, plus identity checks (twin, fleet 24).
cd "$(dirname "$0")" || exit 1
source .venv/bin/activate
OUT=${OUT_ROOT:?set OUT_ROOT to the b14-reports checkout}/eval_results/b14_reports_20261124/take_be7de96
export OUT
{ for s in 1 2 3 4 5; do for r in 50 100; do for p in relay_loss fail3; do echo "$r $s $p"; done; done; done
  for s in $(seq 1 20); do for r in 100 50; do echo "$r $s fail1"; done; done
  echo "50 1 baseline"; echo "100 1 baseline"; echo "100 2 baseline"; echo "50 11 baseline"; echo "50 2 gcs_outage"; echo "100 3 ber_1e-4"; } |
xargs -P ${PAR:-8} -L 1 bash -c 'python eval_results/b14_20261124/fly.py . conveyor $0 $1 $2 $OUT'
echo ALL_DONE
