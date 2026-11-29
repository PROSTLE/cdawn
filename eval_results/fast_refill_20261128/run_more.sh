#!/bin/bash
# More seeds at R_COMM 50 fail1 (11-30) on main and the fix, plus the 20 undisturbed flights on the fix, 6 at a time.
#   run_more.sh <main tree> <main tag> <fix tree> <fix tag>
HERE="$(cd "$(dirname "$0")" && pwd)"
MAIN=$1; MT=$2; FIX=$3; FT=$4
source "$FIX/.venv/bin/activate"
jobs() {
  for s in $(seq 11 30); do echo "$MAIN $MT 50 $s fail1"; echo "$FIX $FT 50 $s fail1"; done
  for s in $(seq 1 10); do for rc in 50 100; do echo "$FIX $FT $rc $s baseline"; done; done
}
one() { python "$HERE/../b15_20261125/fly15.py" "$1" conveyor "$3" "$4" "$5" "$HERE/$2" 2>>"$HERE/$2.err.log"; }
export -f one; export HERE
jobs | xargs -P 6 -L 1 bash -c 'one "$@"' _
echo ALL_DONE
