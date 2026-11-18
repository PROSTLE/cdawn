#!/usr/bin/env bash
# Brief B04's check set, flown after every step (brief, "Task"): B02's seventeen flights at seed 1
# (../b02_worker7_20261118/check_set.sh, which also writes B02's table), fail1 at R_COMM 50 with the loss at 450, 675
# and 900 s (../b02_review7_20261118/fly_failtimes.py), and gate item 2 at 50, 75 and 100 (tools/conveyor_gate.py with
# conveyor_harness:clock_fleet, as B02's seventh session flew gate2_f6_rcomm*.md). Twin only. Then B04's own table
# (check_table.py: D121 recovery per loss with its slot, all_home over every drone not lost to an injection, the
# GCS's loss alarms). Run it from a git worktree of a fixed commit; give a relative out dir under a runs/ folder.
#   bash eval_results/b04_worker1_20261118/check_set.sh <out dir> [parallel jobs, default 6]
set -u
OUT=${1:?out dir}
J=${2:-6}
cd "$(dirname "$0")/../.."
source .venv/bin/activate
mkdir -p "$OUT/failtimes"
bash eval_results/b02_worker7_20261118/check_set.sh "$OUT" "$J" > "$OUT/b02_check_set.log" 2>&1
printf '%s\n' 450 675 900 | xargs -P "$J" -I{} bash -c \
  'python eval_results/b02_review7_20261118/fly_failtimes.py --profile fail1_t{} --rcomm 50 --seed 1 --out "'"$OUT"'/failtimes" > "'"$OUT"'/failtimes/fail1_t{}_r50.out" 2>&1 || echo "FAILED failtimes {}"'
for r in 50 75 100; do
  python tools/conveyor_gate.py --fleet cdawn.eval.conveyor_harness:clock_fleet --rcomm $r --out "$OUT/gate2_rcomm$r" \
    --workers "$J" > "$OUT/gate2_rcomm$r.log" 2>&1 || echo "FAILED gate2 $r"
done
python eval_results/b04_worker1_20261118/check_table.py "$OUT" "$OUT/delayed" "$OUT/drops" "$OUT/failtimes" > "$OUT/table_b04.md"
for r in 50 75 100; do echo "gate item 2, R_COMM $r:"; sed -n '5,12p' "$OUT/gate2_rcomm$r.md"; done >> "$OUT/table_b04.md"
cat "$OUT/table_b04.md"
echo ALL_DONE
