#!/bin/bash
# Follow-on twin work after T1/T4 (final_twin_20261129). Waits for run_500.out's ALL_DONE, then with 3 workers (7 in all
# while the 1 km batch's 4 run): re-fly the 500 m records written before the harness patch, T3, T5 at R_COMM 50; then
# waits for run_1km.out's ALL_DONE and with 6 workers: re-fly the 1 km pre-patch records, T5 at R_COMM 100.
cd "$(dirname "$0")/.."
source ../cdawn_q4fly/.venv/bin/activate
export B15_CACHE=$PWD/design_cache
mkdir -p rec_t3 rec_t5
until grep -q ALL_DONE run_500.out; do sleep 300; done
echo "500 done $(date)"
python t3/prepatch.py rec_500 refly500 > t3/jobs_a.txt
for s in 1 2 3; do
  echo "t3 conveyor 40 $s baseline"; echo "t3 conveyor 75 $s baseline"; echo "t3_tm8 conveyor 50 $s baseline"
  for rc in 50 100; do for x in t3_rs15 t3_rs25 t3_tm10; do echo "$x conveyor $rc $s baseline"; done; done
done >> t3/jobs_a.txt
for s in 1 2 3 4 5; do for p in baseline fail1; do echo "t5 frontier 50 $s $p"; done; done >> t3/jobs_a.txt
xargs -P 3 -L 1 bash t3/job.sh < t3/jobs_a.txt
echo "phase A done $(date)"
until grep -q ALL_DONE run_1km.out; do sleep 300; done
echo "1km done $(date)"
python t3/prepatch.py rec_1km refly1km > t3/jobs_b.txt
for s in 1 2 3 4 5; do for p in baseline fail1; do echo "t5 frontier 100 $s $p"; done; done >> t3/jobs_b.txt
xargs -P 6 -L 1 bash t3/job.sh < t3/jobs_b.txt
echo "AFTER_DONE $(date)"
