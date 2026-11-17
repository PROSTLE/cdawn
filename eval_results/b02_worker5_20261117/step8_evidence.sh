#!/usr/bin/env bash
# B02 fifth session, step 8 (07 D122): frontier mode, seeds 4 and 1 at R_COMM 100 (the brief's re-fly) on the committed
# tree; the conveyor check set; gate item 2; verify_all; frontier hashes (step 8 changes frontier mode on purpose).
cd "$(dirname "$0")/../.."
D=eval_results/b02_worker5_20261117
for sd in 4 1; do python $D/step8/fly_frontier.py . $sd $D/step8/after > $D/step8/after_s$sd.out 2>&1 & done
bash $D/check_set.sh $D/check_step8 4 > $D/check_step8.log 2>&1; echo "check set done"
wait
for r in 50 75 100; do
  python tools/conveyor_gate.py --fleet cdawn.eval.conveyor_harness:clock_fleet --rcomm $r --workers 6 --out $D/gate2_step8_rcomm$r > /dev/null 2>&1
  echo "gate2 $r exit $?"
done
python tools/verify_all.py > $D/verify_all_step8.txt 2>&1; echo "verify_all exit $?"
python $D/frontier_hash.py > $D/frontier_hash_step8.txt 2>&1; echo "frontier_hash exit $?"
echo ALL_DONE
