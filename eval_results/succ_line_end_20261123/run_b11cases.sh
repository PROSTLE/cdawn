#!/usr/bin/env bash
# 07 D211: B11's cases with an announced live change (B4 R_SAFE 20->25 at R_COMM 50, B7 R_COMM 100->50, B8 R_SAFE
# 20->25 at R_COMM 100, all at 300 s), seeds 1-3, flown to 4200 s on the tree before (base) and with the fix (new).
#   bash run_b11cases.sh <base tree> <new tree> [jobs]
set -u
BASE=$1; NEW=$2; J=${3:-6}
cd "$(dirname "$0")"
for t in base new; do for c in B4_rsafe20to25 B7_rcomm100to50 B8_rsafe20to25_rc100; do for s in 1 2 3; do
  echo "$t $c $s"; done; done; done | xargs -P "$J" -L 1 bash -c '
  tree=$([ "$0" = base ] && echo "'"$BASE"'" || echo "'"$NEW"'")
  DUR=4200 "$tree/.venv/bin/python" fly_param_long.py "$tree" "$1" "b11cases/$0" "$2" > /dev/null 2>&1 || echo "FAILED $0 $1 $2"'
echo ALL_DONE
