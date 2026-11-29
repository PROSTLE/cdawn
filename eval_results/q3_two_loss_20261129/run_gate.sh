#!/bin/bash
# D261 gate, twin only: the D259 gate set on one tree (the fix), against the records of `daca61f` already flown in
# eval_results/fast_refill_20261128/ (fix_daca61f/, q_fix_daca61f/). 6 flights at a time.
#   run_gate.sh <tree> <tag>
# Seeded: R_COMM 50 and 100, baseline and fail1, seeds 1-10, and R_COMM 50 fail1 seeds 11-30 (km1000_20261123/fly.py
# through b15_20261125/fly15.py, records in <tag>/, logs in <tree>/runs/km1000/). Q dry runs and the loss cases:
# flights_1km_20261127/fly_twin_combo.py (flight A's layout, 2400 s), records and logs in q_<tag>/.
HERE="$(cd "$(dirname "$0")" && pwd)"
R=$1; T=$2
source "$R/.venv/bin/activate"
Q="$R/eval_results/flights_1km_20261127"
jobs() {
  echo "q q3_ab --rcomm 100 --inject $Q/inject/inject_q3_ab.jsonl"
  echo "q q3_b --rcomm 100 --inject $Q/inject/inject_q3_b.jsonl"
  echo "q e16_t900 --rcomm 50 --inject $HERE/inject_e16_t900.jsonl"
  echo "q q1_all --rcomm 50 --inject $Q/inject/inject_q1_all.jsonl"
  echo "q q2_tmax --rcomm 50 --inject $Q/inject/inject_q2_tmax.jsonl"
  echo "q q4_overlap --rcomm 100 --rsafe 15"
  echo "q q5_rise --rcomm 50 --tmax 10 --inject $Q/inject/inject_q5_rise.jsonl"
  echo "q q6_rsafe25 --rcomm 50 --rsafe 25"
  for s in $(seq 1 10); do for rc in 50 100; do for p in fail1 baseline; do echo "f $rc $s $p"; done; done; done
  for s in $(seq 11 30); do echo "f 50 $s fail1"; done
}
one() {
  kind=$1; shift
  if [ "$kind" = q ]; then
    tag=$1; shift; mkdir -p "$HERE/q_$T"
    [ -f "$HERE/q_$T/twin_$tag.json" ] && exit 0
    python "$Q/fly_twin_combo.py" --root "$R" --out "$HERE/q_$T" --tag "$tag" "$@" > "$HERE/q_$T/$tag.out" 2>&1
    echo "q $tag rc=$?"
  else
    python "$HERE/../b15_20261125/fly15.py" "$R" conveyor "$1" "$2" "$3" "$HERE/$T" 2>>"$HERE/$T.err.log"
  fi
}
export -f one; export HERE Q R T
mkdir -p "$HERE/$T"
jobs | xargs -P 6 -L 1 bash -c 'one "$@"' _
echo ALL_DONE
