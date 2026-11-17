#!/usr/bin/env bash
# B02 fifth session, step 7: the check set on the committed tree, gate item 2 at R_COMM 50/75/100, verify_all,
# frontier hashes (step 7 changes the GCS in conveyor mode, the metrics and the analyser; nothing the harness flies).
cd "$(dirname "$0")/../.."
D=eval_results/b02_worker5_20261117
bash $D/check_set.sh $D/check_step7 5 > $D/check_step7.log 2>&1; echo "check set done"
for r in 50 75 100; do
  python tools/conveyor_gate.py --fleet cdawn.eval.conveyor_harness:clock_fleet --rcomm $r --workers 6 --out $D/gate2_step7_rcomm$r > /dev/null 2>&1
  echo "gate2 $r exit $?"
done
python tools/verify_all.py > $D/verify_all_step7.txt 2>&1; echo "verify_all exit $?"
python $D/frontier_hash.py > $D/frontier_hash_step7.txt 2>&1; echo "frontier_hash exit $?"
echo ALL_DONE
