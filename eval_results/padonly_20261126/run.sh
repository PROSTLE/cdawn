#!/bin/bash
# Paired twin check: outer-search pieces may land out (today) vs pad only (policy.residual_land_out false).
cd "$(dirname "$0")/../.." && source .venv/bin/activate
F=eval_results/km1000_20261123/fly.py
OUT=eval_results/padonly_20261126
PAD='{"overrides":{"policy":{"residual_land_out":false}},"tag":"padonly"}'
{
for rc in 50 100; do for s in 1 2 3 4 5; do
  echo "python $F . conveyor $rc $s baseline $OUT/landout"
  echo "python $F . conveyor $rc $s baseline $OUT/padonly '$PAD'"
done; done
} | xargs -P 4 -I{} bash -c "{} > /dev/null 2>&1"
echo done
