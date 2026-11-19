#!/usr/bin/env bash
# B04 review F1's gate (07 D164): the three cases of fly_f1.py at R_COMM 50 and 100, varied seeds 1-5. Run from a tree
# whose code is under test, with this folder in it (the driver imports cdawn from its own tree).
#   bash eval_results/b05_f1_20261119/fly_gate.sh <tree> <out dir> [parallel jobs, default 8]
set -u
TREE=${1:?tree}; OUT=${2:?out dir}; J=${3:-8}
DRV="$TREE/eval_results/b05_f1_20261119/fly_f1.py"   # the tree's own copy: it imports cdawn from that tree
cd "$TREE"; source .venv/bin/activate; mkdir -p "$OUT"
for c in emergency combined linkmark; do for r in 50 100; do for s in 1 2 3 4 5; do
  [ -f "$OUT/${c}_s${s}_r${r}.json" ] || echo "$c $r $s"; done; done; done |
  xargs -P "$J" -L 1 bash -c 'python '"$DRV"' --case $0 --rcomm $1 --seed $2 --out '"$OUT"' > '"$OUT"'/$0_s$2_r$1.out 2>&1 || echo "FAILED $0 $1 $2"'
echo ALL_DONE
