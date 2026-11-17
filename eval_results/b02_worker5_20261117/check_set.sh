#!/usr/bin/env bash
# B02 fifth session: the check set flown after every step (brief, "After every step, fly the check set"):
# baseline at R_COMM 50, 75, 100; fail1 at 50, 100; endurance_drop at 50, 100; fail3, ber_1e-4, combined,
# gcs_outage at 100; seed 1. Calibrated twin, uavsim_forest_500, policy.mode conveyor, fleet from the analyser.
#   bash eval_results/b02_worker5_20261117/check_set.sh <out dir> [parallel jobs, default 6]
set -u
OUT=${1:?out dir}
J=${2:-6}
cd "$(dirname "$0")/../.."
mkdir -p "$OUT"
printf '%s\n' "baseline 50" "baseline 75" "baseline 100" "fail1 50" "fail1 100" "endurance_drop 50" \
  "endurance_drop 100" "fail3 100" "ber_1e-4 100" "combined 100" "gcs_outage 100" |
  xargs -P "$J" -L 1 bash -c 'python eval_results/b02_worker4_20261117/fly_step3.py --profile "$0" --rcomm "$1" --seed 1 --out "'"$OUT"'" > "'"$OUT"'/$0_r$1.out" 2>&1 || echo "FAILED $0 $1"'
python eval_results/b02_worker5_20261117/check_table.py "$OUT" > "$OUT/table.md"
cat "$OUT/table.md"
echo ALL_DONE
