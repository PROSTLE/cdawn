#!/bin/bash
# Re-fly on the fixed hand-in code 747332d (climbout-fix: 07 D265, D266) the twin sets that were still on 81beeb5 (217af60), 1 km only, every flight under
# fence_watch.py. Same seeds, settings and harnesses as eval_results/final_t3t5_20261130 (T3) and
# eval_results/final_extra_20261130 (kept logs, packet loss, comms severity, BER jump); kept logs at R_COMM 100.
# Order of priority: T3 (30), kept logs (3), packet loss (20), severity (15), BER jump (25). Twin only.
# Restart-safe: finished flights (record + fence verdict) are skipped.   bash run.sh [workers]
cd "$(dirname "$0")"
source /Users/aryankalra/Desktop/iitb/cdawn_q4fly/.venv/bin/activate
export B15_CACHE=/Users/aryankalra/Desktop/iitb/final_twin_20261129/design_cache
echo "start $(date)"
{
  for s in 1 2 3; do
    echo "t3 conveyor 40 $s baseline"; echo "t3 conveyor 75 $s baseline"; echo "t3_tm8 conveyor 50 $s baseline"
    for rc in 50 100; do for x in t3_rs15 t3_rs25 t3_tm10; do echo "$x conveyor $rc $s baseline"; done; done
    echo "t3_rs35 conveyor 40 $s baseline"
  done
  for p in baseline fail3 combined; do echo "logs conveyor 100 1 $p"; done
  for s in 1 2 3 4 5 6 7 8 9 10; do for rc in 50 100; do echo "loss conveyor $rc $s loss_20"; done; done
  for b in 1e-3 1e-2 1e-1; do for s in 1 2 3 4 5; do echo "sev conveyor 50 $s bercurve_$b"; done; done
  for s in 1 2 3 4 5; do echo "ber conveyor 50 $s baseline"; echo "ber conveyor 50 $s berjump_1e-1"; echo "ber conveyor 50 $s berpulse_1e-1"; done
  for s in 1 2 3 4 5; do echo "ber conveyor 100 $s baseline"; echo "ber conveyor 100 $s berjump_1e-1"; done
} > jobs.txt
xargs -P ${1:-4} -L 1 bash job.sh < jobs.txt
echo "ALL_DONE $(date)"
