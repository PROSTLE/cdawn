#!/bin/bash
# Pad-only with early pieces cut to land before the line's busy apron window (PAD_CUT_FRACTIONS); R_COMM 100 first.
cd "$(dirname "$0")/../.." && source .venv/bin/activate
fly_one() { python eval_results/km1000_20261123/fly.py . conveyor "$1" "$2" baseline eval_results/padonly_20261126/padonly4 \
  '{"overrides":{"policy":{"residual_land_out":false}},"tag":"padonly4"}' > /dev/null 2>&1; }
export -f fly_one
for rc in 100 50; do for s in 1 2 3 4 5; do echo "$rc $s"; done; done | xargs -P 4 -n 2 bash -c 'fly_one "$0" "$1"'
echo done
