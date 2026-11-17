#!/usr/bin/env bash
# B02 sixth session: the check set flown after every step (brief, "Next task, sixth session"): the fifth
# session's eleven flights (../b02_worker5_20261117/check_set.sh) plus `baseline` at R_COMM 100 and 50 with
# uavsim's take-off delays in the twin's physics only (the run's first launch 20.25 s, every later one 7.3 s,
# launch command -> velocity control; ../b02_review5_20261118/fly_extra.py), seed 1.
#   bash eval_results/b02_worker6_20261118/check_set.sh <out dir> [parallel jobs, default 6]
set -u
OUT=${1:?out dir}
J=${2:-6}
cd "$(dirname "$0")/../.."
mkdir -p "$OUT/delayed"
{
  printf 'plain %s\n' "baseline 50" "baseline 75" "baseline 100" "fail1 50" "fail1 100" "endurance_drop 50" \
    "endurance_drop 100" "fail3 100" "ber_1e-4 100" "combined 100" "gcs_outage 100"
  printf 'delayed %s\n' "baseline 100" "baseline 50"
} | xargs -P "$J" -L 1 bash -c '
  if [ "$0" = plain ]; then
    python eval_results/b02_worker5_20261117/fly.py --profile "$1" --rcomm "$2" --seed 1 --out "'"$OUT"'" > "'"$OUT"'/$1_r$2.out" 2>&1 || echo "FAILED $1 $2"
  else
    REVIEW_FIRST_ARM_S=20.25 REVIEW_ARM_S=7.3 python eval_results/b02_review5_20261118/fly_extra.py --profile "$1" --rcomm "$2" --seed 1 --out "'"$OUT"'/delayed" > "'"$OUT"'/delayed/$1_r$2.out" 2>&1 || echo "FAILED delayed $1 $2"
  fi'
{
  python eval_results/b02_worker5_20261117/check_table.py "$OUT"
  echo
  echo "With uavsim's take-off delays (first launch 20.25 s, later 7.3 s; the schedule plans 9 s):"
  echo
  python eval_results/b02_worker5_20261117/check_table.py "$OUT/delayed"
} > "$OUT/table.md"
cat "$OUT/table.md"
echo ALL_DONE
