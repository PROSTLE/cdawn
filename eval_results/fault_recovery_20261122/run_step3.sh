#!/usr/bin/env bash
# Fault recovery step 3 (twin): no spare left. (a) a second drone switched off while the spare is busy: the first a link
# drone near the mast at 500 s (the spare bridges it from about 766 s) or a drone on its pad at 500 s (07 D200: the spare
# takes its turn), the second at 900 s by role; (b) the spare switched off on its pad at the start (grounded), then one
# drone by role at 500 / 1000 / 1500 s. R_COMM 50 with seeds 1-3, R_COMM 100 with seed 1 (step 1's three seeds gave the
# same recovery and connectivity within 0.0005 in every case). The paired undisturbed flights are step 1's
# none_t0_* (same commit's own: run with role none first).
#   bash eval_results/fault_recovery_20261122/run_step3.sh <out> [J]     (RS='"50 1" "100 1"' for seed 1 only)
set -u
OUT=${1:?out dir}; J=${2:-3}
cd "$(dirname "$0")/../.."
source .venv/bin/activate
mkdir -p "$OUT"
{
  for rs in ${RS:-"50 1" "50 2" "50 3" "100 1"}; do set -- $rs; echo "none 0 $1 $2 -"; done
  for rs in ${RS:-"50 1" "50 2" "50 3" "100 1"}; do set -- $rs; r=$1; s=$2
    for first in link_mast pad; do for role in link_mast link_far search pad; do
      echo "${first}+second:${role}@900 500 $r $s -"; done; done
    for t in 500 1000 1500; do for role in link_mast link_far search pad; do echo "$role $t $r $s g"; done; done
  done
} | xargs -P "$J" -L 1 bash -c '
  if [ "$4" = g ]; then G="--ground-spare --tag _grounded"; else G=""; fi
  n=$(echo "$0" | sed "s/:/-/; s/@/at/; s/+/_/")
  [ -f "'"$OUT"'/${n}_t$1_s$3_r$2$( [ "$4" = g ] && echo _grounded ).json" ] && exit 0
  python eval_results/fault_recovery_20261122/fly_switchoff.py --role "$0" --t $1 --rcomm $2 --seed $3 $G --out "'"$OUT"'" --logs runs/fr_logs > "'"$OUT"'/${n}_t$1_s$3_r$2$4.out" 2>&1 || echo "FAILED $*"'
echo ALL_DONE
