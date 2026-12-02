#!/bin/bash
# Comms severity at R_COMM 100 (the judged range) on the submitted flight code 747332d: BER 1e-3 / 1e-2 / 1e-1 from 0 s,
# seeds 1-10, with the harness of eval_results/final_rerun_747332d_20261201 unchanged; pulse at 1200 s, seeds 1-5; and one
# control flight (baseline, seed 1) that must equal the 160-flight batch's record. Twin only, 1 km, 3500 s.
cd "$(dirname "$0")"; source <a Python 3.13 venv with requirements.txt>/bin/activate
export B15_CACHE=<a design cache folder> CDAWN_CODE_VERSION=747332d2b33ab60f7af98970787ed258126c6d11
{ echo "sev conveyor 100 1 baseline"
  for s in 1 2 3 4 5 6 7 8 9 10; do for b in 1e-3 1e-2 1e-1; do echo "sev conveyor 100 $s bercurve_$b"; done; done
  for s in 1 2 3 4 5; do echo "ber conveyor 100 $s berpulse_1e-1"; done
} > jobs.txt
xargs -P ${1:-7} -L 1 bash job.sh < jobs.txt; echo "ALL_DONE $(date)"
