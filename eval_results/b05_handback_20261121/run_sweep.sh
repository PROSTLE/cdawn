#!/usr/bin/env bash
# Flight 1's twin case at several switch-off times, at most J at a time. Usage: run_sweep.sh <worktree> <J> <times...>
WT=$1; J=$2; shift 2
cd "$WT"; source ~/Desktop/iitb/cdawn/.venv/bin/activate
SP=/private/tmp/claude-501/-Users-aryankalra-Desktop-iitb/039d327e-9e57-4286-89be-807917e7ccd5/scratchpad/sweep
for T in "$@"; do
  while [ "$(jobs -rp | wc -l)" -ge "$J" ]; do sleep 5; done
  python eval_results/uavsim_b05_20261121/flight1/fly_twin_flight1.py --tag _fix_t$T --t-off $T > $SP/t$T.log 2>&1 &
done
wait; echo SWEEP_DONE
