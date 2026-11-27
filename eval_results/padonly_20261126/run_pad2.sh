#!/bin/bash
# Pad-only with the pad-landing reserve in each piece (sizing tail), seeds 1-5, R_COMM 50 and 100.
cd "$(dirname "$0")/../.." && source .venv/bin/activate
fly_one() { python eval_results/km1000_20261123/fly.py . conveyor "$1" "$2" baseline eval_results/padonly_20261126/padonly2 \
  '{"overrides":{"policy":{"residual_land_out":false}},"tag":"padonly2"}' > /dev/null 2>&1; }
export -f fly_one
for rc in 50 100; do for s in 1 2 3 4 5; do echo "$rc $s"; done; done | xargs -P 3 -n 2 bash -c 'fly_one "$0" "$1"'
echo done
