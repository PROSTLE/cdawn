#!/bin/bash
# Fast-refill gate (D258), twin only: 40 seeded flights (fleet 24, seeds 1-10, R_COMM 50/100, baseline/fail1) and the
# Q dry runs plus the two loss cases (flights_1km_20261127 layout, 2400 s) on each of two trees, 6 at a time.
#   run_gate.sh <main worktree> <main tag> <fix worktree> <fix tag>
# From b15_merge_20261127/run_gate.sh. Seeded flights: km1000_20261123/fly.py through b15_20261125/fly15.py (disk design
# cache), records in <tag>/, logs in <tree>/runs/km1000/. Q dry runs: fly_twin_combo.py of the fix tree flying the
# tree it is given (--root), records and logs in q_<tag>/. Inject files are read from the fix tree (same for both).
HERE="$(cd "$(dirname "$0")" && pwd)"
MAIN=$1; MT=$2; FIX=$3; FT=$4
source "$FIX/.venv/bin/activate"
Q="$FIX/eval_results/flights_1km_20261127"
jobs() {
  for tree in "$MAIN|$MT" "$FIX|$FT"; do
    R=${tree%%|*}; T=${tree##*|}
    echo "q $R $T q3_ab --rcomm 100 --inject $Q/inject/inject_q3_ab.jsonl"
    echo "q $R $T q3_b --rcomm 100 --inject $Q/inject/inject_q3_b.jsonl"
    echo "q $R $T e16_t900 --rcomm 50 --inject $HERE/inject_e16_t900.jsonl"
    echo "q $R $T q1_all --rcomm 50 --inject $Q/inject/inject_q1_all.jsonl"
    echo "q $R $T q2_tmax --rcomm 50 --inject $Q/inject/inject_q2_tmax.jsonl"
    echo "q $R $T q4_overlap --rcomm 100 --rsafe 15"
    echo "q $R $T q5_rise --rcomm 50 --tmax 10 --inject $Q/inject/inject_q5_rise.jsonl"
    echo "q $R $T q6_rsafe25 --rcomm 50 --rsafe 25"
  done
  for s in 1 2 3 4 5 6 7 8 9 10; do for rc in 50 100; do for p in fail1 baseline; do
    echo "f $MAIN $MT $rc $s $p"; echo "f $FIX $FT $rc $s $p"; done; done; done
}
one() {
  kind=$1; R=$2; T=$3; shift 3
  if [ "$kind" = q ]; then
    tag=$1; shift
    mkdir -p "$HERE/q_$T"
    [ -f "$HERE/q_$T/twin_$tag.json" ] && exit 0
    python "$Q/fly_twin_combo.py" --root "$R" --out "$HERE/q_$T" --tag "$tag" "$@" > "$HERE/q_$T/$tag.out" 2>&1
    echo "q $T $tag rc=$?"
  else
    python "$HERE/../b15_20261125/fly15.py" "$R" conveyor "$1" "$2" "$3" "$HERE/$T" 2>>"$HERE/$T.err.log"
  fi
}
export -f one; export HERE Q
mkdir -p "$HERE/$MT" "$HERE/$FT"
jobs | xargs -P 6 -L 1 bash -c 'one "$@"' _
echo ALL_DONE
