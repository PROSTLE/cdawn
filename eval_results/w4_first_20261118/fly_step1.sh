#!/usr/bin/env bash
# Brief B04 step 1: every profile of scenarios/eval_profiles.yaml (the eleven plus F2's drops) once, varied seeds 1-3
# (step 0, 07 D139), R_COMM 50 and 100, logs kept, with B02's flight driver (../b04_worker1_20261118/fly_vary.py).
# Run it from a git worktree of 770950e (each flight imports cdawn when it starts):
#   bash eval_results/w4_first_20261118/fly_step1.sh [parallel jobs, default 4]
# The flights of 2026-11-18 were written to eval_results/b04_worker1_20261118/runs/step1 (gitignored); flights.jsonl
# here is every flight's JSON, summary.py makes the README's table from it.
set -u
cd "$(dirname "$0")/../.."
source .venv/bin/activate
OUT=eval_results/w4_first_20261118/runs
mkdir -p $OUT
for p in baseline fail1 fail2 fail3 relay_loss ber_1e-4 gcs_outage interference emergency endurance_drop combined drop_rot900 drop_rot1200; do
  for r in 50 100; do for s in 1 2 3; do echo "$p $r $s"; done; done
done | xargs -P "${1:-4}" -L 1 bash -c 'python eval_results/b04_worker1_20261118/fly_vary.py --profile "$0" --rcomm "$1" --seed "$2" --out '"$OUT"' > '"$OUT"'/$0_r$1_s$2.out 2>&1 || echo "FAILED $0 $1 $2"'
echo ALL_DONE
