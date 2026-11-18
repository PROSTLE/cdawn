#!/usr/bin/env bash
# B04 step 2 (a): fly B02's eight loss times (fail1_t<s>, ../b02_review7_20261118/fly_failtimes.py) at R_COMM 50 and
# 100, and baseline at 50 / 75 / 100, with the analyser's fleet plus SPARES drones (../b02_review7_20261118/fly_fleet.py).
# Run from the root of a git worktree of a fixed commit; relative out dir under a runs/ folder.
#   SPARES=1 bash <this> <out dir> [jobs]
set -u
OUT=${1:?out}
J=${2:-6}
source .venv/bin/activate
mkdir -p "$OUT"
jobs_list=()
for r in 50 100; do for t in 450 525 600 675 750 825 900 1050; do jobs_list+=("fail1_t$t $r"); done; done
for r in 50 75 100; do jobs_list+=("baseline $r"); done
printf '%s\n' "${jobs_list[@]}" | xargs -P "$J" -L 1 bash -c 'REVIEW_SPARES=${SPARES:-1} python eval_results/b02_review7_20261118/fly_fleet.py --profile $0 --rcomm $1 --seed 1 --out '"$OUT"' > '"$OUT"'/$0_r$1.out 2>&1 || echo FAILED $0 $1'
echo ALL_DONE
