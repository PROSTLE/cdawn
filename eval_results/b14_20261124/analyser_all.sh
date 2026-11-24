#!/bin/bash
# Brief B14 analyser table on the committed code (analyser output, not a simulation): every shape, spacing kind and
# half-angle at R_COMM 50 and 100 for each relay spacing; then the half-spacing shift estimate for gapped rays.
cd "$(dirname "$0")/../.." || exit 1
source .venv/bin/activate
D=eval_results/b14_20261124/analyser
mkdir -p $D
for r in 50 100; do for f in 0.8 0.85 0.9 0.95; do
  python eval_results/b14_20261124/pivot_table.py $r $f > $D/table_r${r}_${f}.txt 2>&1
done; done
for f in 0.8 0.95; do python eval_results/b14_20261124/half_shift.py 100 $f > $D/half_shift_r100_${f}.txt 2>&1; done
echo ANALYSER_DONE
