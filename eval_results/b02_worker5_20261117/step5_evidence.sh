#!/usr/bin/env bash
# B02 fifth session, step 5's harness and suite evidence, one after the other (the check set is check_set.sh):
# step 5's matrix, gate item 2 at R_COMM 50/75/100, steps 1-2 in the harness, verify_all, frontier hashes.
cd "$(dirname "$0")/../.."
D=eval_results/b02_worker5_20261117
python $D/step5_gate.py --workers 8 --out $D/step5_gate > $D/step5_gate.log 2>&1; echo "step5_gate exit $?"
python $D/step5_gate.py --workers 8 --no-gcs --rates 0,0.3 --out $D/step5_gate_nogcs > /dev/null 2>&1; echo "step5_gate no-gcs exit $?"
for r in 50 75 100; do
  python tools/conveyor_gate.py --fleet cdawn.eval.conveyor_harness:clock_fleet --rcomm $r --workers 8 --out $D/gate2_step5_rcomm$r > /dev/null 2>&1
  echo "gate2 $r exit $?"
done
python $D/step1_gate.py --workers 8 --out $D/step12345_gate > $D/step12345_gate.log 2>&1; echo "step1_gate exit $?"
python tools/verify_all.py > $D/verify_all_step5.txt 2>&1; echo "verify_all exit $?"
python $D/frontier_hash.py > $D/frontier_hash_step5.txt 2>&1; echo "frontier_hash exit $?"
echo ALL_DONE
