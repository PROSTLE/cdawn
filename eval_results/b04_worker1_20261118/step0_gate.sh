#!/usr/bin/env bash
# Brief B04 step 0 gate: (1) frontier and unvaried conveyor flights replay bit for bit against the commit before
# step 0 (OLD, a worktree of 0f7dc33); (2) a varied seed replays bit for bit; (3) a 10-seed group of fail1 at
# R_COMM 50 with varied seeds. Run from a worktree of the step 0 commit:
#   bash eval_results/b04_worker1_20261118/step0_gate.sh <old tree> [jobs]
set -u
OLD=${1:?old tree}
J=${2:-6}
cd "$(dirname "$0")/../.."
source .venv/bin/activate
D=eval_results/b04_worker1_20261118
mkdir -p $D/runs/vary_fail1_r50
NEW=$(pwd)
{
  for T in "$NEW" "$OLD"; do
    printf 'hash %s frontier baseline 100 1\n' "$T"
    printf 'hash %s frontier fail1 100 1\n' "$T"
    printf 'hash %s frontier fail1 50 2\n' "$T"
    printf 'hash %s conveyor baseline 100 1\n' "$T"
    printf 'hash %s conveyor fail1 50 1\n' "$T"
  done
  printf 'vhash %s conveyor fail1 50 1 vary\n' "$NEW" "$NEW"
  for s in 1 2 3 4 5 6 7 8 9 10; do printf 'fly %s\n' "$s"; done
} | xargs -P "$J" -L 1 bash -c '
  if [ "$0" = fly ]; then
    python '"$D"'/fly_vary.py --profile fail1 --rcomm 50 --seed "$1" --out '"$D"'/runs/vary_fail1_r50 > '"$D"'/runs/vary_fail1_r50/fail1_s$1.out 2>&1 || echo "FAILED fly $1"
  else
    python '"$D"'/replay_hash.py "$1" "$2" "$3" "$4" "$5" $6 --strip-new >> '"$D"'/runs/replay_$0.jsonl 2>> '"$D"'/runs/replay_err.txt || echo "FAILED $*"
  fi'
echo ALL_DONE
