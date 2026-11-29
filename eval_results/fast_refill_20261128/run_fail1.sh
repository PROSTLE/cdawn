#!/bin/bash
# Quick twin check of one fix tree: fail1 seeds 1-10 at R_COMM 50/100 and the three loss Q runs, 6 at a time.
#   run_fail1.sh <tree> <tag>
HERE="$(cd "$(dirname "$0")" && pwd)"
R=$1; T=$2
source "$R/.venv/bin/activate"
Q="$R/eval_results/flights_1km_20261127"
jobs() {
  echo "q q3_ab --rcomm 100 --inject $Q/inject/inject_q3_ab.jsonl"
  echo "q q3_b --rcomm 100 --inject $Q/inject/inject_q3_b.jsonl"
  echo "q e16_t900 --rcomm 50 --inject $HERE/inject_e16_t900.jsonl"
  for s in 1 2 3 4 5 6 7 8 9 10; do for rc in 50 100; do echo "f $rc $s fail1"; done; done
}
one() {
  kind=$1; shift
  if [ "$kind" = q ]; then
    tag=$1; shift; mkdir -p "$HERE/q_$T"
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
