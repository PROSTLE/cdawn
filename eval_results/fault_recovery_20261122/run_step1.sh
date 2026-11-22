#!/usr/bin/env bash
# Fault recovery step 1 (twin): single switch-offs by role x time x R_COMM x seed, plus the paired undisturbed flights.
# Run from a worktree pinned to a commit, with this folder copied in:  bash eval_results/fault_recovery_20261122/run_step1.sh <out> [J]
set -u
OUT=${1:?out dir}; J=${2:-3}
cd "$(dirname "$0")/../.."; SEEDS=${SEEDS:-1}
source .venv/bin/activate
mkdir -p "$OUT"
{
  for r in 50 100; do for s in ${SEEDS:-1 2 3}; do echo "none 0 $r $s"; done; done
  for r in 50 100; do for s in ${SEEDS:-1 2 3}; do for t in 500 1000 1500; do for role in link_mast link_far search pad; do
    echo "$role $t $r $s"; done; done; done; done
} | while read role t r s; do
  [ -f "$OUT/${role}_t${t}_s${s}_r${r}.json" ] || echo "$role $t $r $s"
done | xargs -P "$J" -L 1 bash -c 'python eval_results/fault_recovery_20261122/fly_switchoff.py --role $0 --t $1 --rcomm $2 --seed $3 --out '"$OUT"' --logs runs/fr_logs > '"$OUT"'/$0_t$1_s$3_r$2.out 2>&1 || echo "FAILED $0 $1 $2 $3"'
echo ALL_DONE
