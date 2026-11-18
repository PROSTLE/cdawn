#!/usr/bin/env bash
# B02 seventh session: gate item 4 flown again on F6 (07 D133), as ../w33_20261118/run_batch.sh. B02 gate item 4 (the 00 §4 gate), read as 07 D126: seeds 1-10 x profiles baseline, fail1, fail3, ber_1e-4, combined,
# endurance_drop x R_COMM 50, 75, 100, calibrated twin, conveyor, fleet from the analyser, logs kept (local only). Each run
# is the check-set driver (../b02_worker5_20261117/fly.py): flown until every drone is home. Reported only, seed 1: baseline
# at 50 and 100 with uavsim's take-off delays, and T_MAX_BATTERY drops to 15 min at 900 s and 1200 s at 50 and 100.
#   bash eval_results/w33_20261118/run_batch.sh [parallel jobs, default 8]
set -u
J=${1:-8}
cd "$(dirname "$0")/../.."
source .venv/bin/activate
OUT=eval_results/w33f6_20261118
mkdir -p "$OUT/runs" "$OUT/extra/delayed" "$OUT/extra/drops"
git rev-parse HEAD > "$OUT/commit.txt"
git status --porcelain -- cdawn scenarios >> "$OUT/commit.txt"
{
  for r in 100 75 50; do for p in baseline ber_1e-4 fail1 fail3 combined endurance_drop; do for s in 1 2 3 4 5 6 7 8 9 10; do
    echo "main $p $r $s"; done; done; done
  echo "delayed baseline 100 1"; echo "delayed baseline 50 1"
  for p in drop_rot900 drop_rot1200; do for r in 100 50; do echo "drop $p $r 1"; done; done
} | xargs -P "$J" -L 1 bash -c '
  case "$0" in
    main) python eval_results/b02_worker5_20261117/fly.py --profile "$1" --rcomm "$2" --seed "$3" --out "'"$OUT"'/runs" > "'"$OUT"'/runs/$1_s$3_r$2.out" 2>&1 || echo "FAILED $*" ;;
    delayed) REVIEW_FIRST_ARM_S=20.25 REVIEW_ARM_S=7.3 python eval_results/b02_review5_20261118/fly_extra.py --profile "$1" --rcomm "$2" --seed "$3" --out "'"$OUT"'/extra/delayed" > "'"$OUT"'/extra/delayed/$1_r$2.out" 2>&1 || echo "FAILED delayed $*" ;;
    drop) python eval_results/b02_review5_20261118/fly_extra.py --profile "$1" --rcomm "$2" --seed "$3" --out "'"$OUT"'/extra/drops" > "'"$OUT"'/extra/drops/$1_r$2.out" 2>&1 || echo "FAILED drop $*" ;;
  esac'
python eval_results/w33_20261118/to_runs_jsonl.py "$OUT/runs" > "$OUT/runs.jsonl"
echo ALL_DONE
