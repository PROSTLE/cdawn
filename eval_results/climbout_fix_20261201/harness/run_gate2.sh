#!/bin/bash
# Gate 2 (twin): the breaching flight first, then T3 R_SAFE 25 / 30 at R_COMM 50 / 100, seeds 1-3, and R_SAFE 15.
cd "$(dirname "$0")"
source /Users/aryankalra/Desktop/iitb/cdawn_q4fly/.venv/bin/activate
export B15_CACHE=$PWD/design_cache
echo "start $(date)"
{ echo "t3_rs25 conveyor 100 1 baseline"
  for s in 1 2 3; do for rc in 100 50; do for x in t3_rs25 t3_rs30 t3_rs15; do
    [ "$x $rc $s" = "t3_rs25 100 1" ] || echo "$x conveyor $rc $s baseline"; done; done; done
} > jobs_gate2.txt
xargs -P ${1:-4} -L 1 bash job_t3.sh < jobs_gate2.txt
echo "ALL_DONE $(date)"
