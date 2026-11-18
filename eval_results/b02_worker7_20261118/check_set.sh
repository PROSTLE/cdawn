#!/usr/bin/env bash
# B02 seventh session: the check set flown after every step (brief, "Next task, seventh session"): the sixth
# session's thirteen flights (../b02_worker6_20261118/check_set.sh) plus F2's four drops (T_MAX_BATTERY to 15 min at
# 900 s and at 1200 s, R_COMM 100 and 50; ../b02_review5_20261118/fly_extra.py), seed 1. Twin only.
#   bash eval_results/b02_worker7_20261118/check_set.sh <out dir> [parallel jobs, default 6]
# Run it from a git worktree of a fixed commit: each flight imports cdawn from this tree when it starts.
set -u
OUT=${1:?out dir}
J=${2:-6}
cd "$(dirname "$0")/../.."
source .venv/bin/activate
mkdir -p "$OUT/delayed" "$OUT/drops"
{
  printf 'plain %s\n' "baseline 50" "baseline 75" "baseline 100" "fail1 50" "fail1 100" "endurance_drop 50" \
    "endurance_drop 100" "fail3 100" "ber_1e-4 100" "combined 100" "gcs_outage 100"
  printf 'delayed %s\n' "baseline 100" "baseline 50"
  printf 'drops %s\n' "drop_rot900 100" "drop_rot900 50" "drop_rot1200 100" "drop_rot1200 50"
} | xargs -P "$J" -L 1 bash -c '
  if [ "$0" = plain ]; then
    python eval_results/b02_worker5_20261117/fly.py --profile "$1" --rcomm "$2" --seed 1 --out "'"$OUT"'" > "'"$OUT"'/$1_r$2.out" 2>&1 || echo "FAILED $1 $2"
  elif [ "$0" = delayed ]; then
    REVIEW_FIRST_ARM_S=20.25 REVIEW_ARM_S=7.3 python eval_results/b02_review5_20261118/fly_extra.py --profile "$1" --rcomm "$2" --seed 1 --out "'"$OUT"'/delayed" > "'"$OUT"'/delayed/$1_r$2.out" 2>&1 || echo "FAILED delayed $1 $2"
  else
    python eval_results/b02_review5_20261118/fly_extra.py --profile "$1" --rcomm "$2" --seed 1 --out "'"$OUT"'/drops" > "'"$OUT"'/drops/$1_r$2.out" 2>&1 || echo "FAILED drops $1 $2"
  fi'
{
  python eval_results/b02_worker5_20261117/check_table.py "$OUT"
  echo
  echo "With uavsim's take-off delays (first launch 20.25 s, later 7.3 s; the schedule plans 9 s):"
  echo
  python eval_results/b02_worker5_20261117/check_table.py "$OUT/delayed"
  echo
  echo "F2's drops (T_MAX_BATTERY to 15 min during rotation; f2_try2: 3 / 3 / 4 / 5 flat, 1 overtime, given up on purpose):"
  echo
  python eval_results/b02_worker5_20261117/check_table.py "$OUT/drops"
} > "$OUT/table.md"
cat "$OUT/table.md"
echo ALL_DONE
