#!/bin/bash
# twin dry runs for the Q3 re-fly add-on, hand-in code 81beeb5, R_COMM 100, 3500 s
cd "$(dirname "$0")"
source /Users/aryankalra/Desktop/iitb/cdawn_q4fly/.venv/bin/activate
H=../wt_81beeb5/eval_results/flights_1km_20261127/fly_twin_combo.py
for t in none a b ab outage loss emerg all; do echo $t; done | xargs -P 4 -I{} bash -c \
  "python $H --root ../wt_81beeb5 --rcomm 100 --duration 3500 --inject inj/{}.jsonl --out twin --tag {} > {}.out 2>&1"
echo ALL_DONE
