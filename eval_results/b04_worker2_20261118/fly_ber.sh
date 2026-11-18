#!/usr/bin/env bash
# B04 step 3: the bit-error curve. Rates 1e-5 .. 1e-1 (profiles bercurve_*), R_COMM 50 and 100, varied seeds 1-3,
# fleet fleet_needed + 1 (fly_gate.py). Run from the worktree whose code is measured:
#   bash eval_results/b04_worker2_20261118/fly_ber.sh runs/<dir> [parallel jobs]
set -u
out=${1:?out dir}; par=${2:-6}
source .venv/bin/activate
mkdir -p "$out"
for e in ${RATES:-1e-5 1e-4 1e-3 3e-3 1e-2 3e-2 1e-1}; do for r in 50 100; do for s in 1 2 3; do
  echo "$e $r $s"
done; done; done | xargs -P "$par" -L 1 bash -c \
  'SPARES=1 python eval_results/b04_worker2_20261118/fly_gate.py --profile bercurve_$0 --rcomm $1 --seed $2 --out '"$out"' > '"$out"'/bercurve_$0_r$1_s$2.log 2>&1 < /dev/null; echo done $0 $1 $2'
