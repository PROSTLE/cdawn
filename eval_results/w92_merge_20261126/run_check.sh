#!/bin/zsh
# Merge check (twin): the W9.2 merge into main (cdawn_w92merge) against the W9.2 branch tip 859fe73 (cdawn_w92tip),
# R_COMM 50, 100, 100 + R_SAFE 15 and the T_MAX 10 -> 20 rise at 300 s, seed 1, baseline; 4 flights at a time.
# main's extra commits only add the mission log (logging) and console labels, so every pair must be event-identical.
cd "${0:A:h}" && source ../../../cdawn_w92/.venv/bin/activate
mkdir -p records/w92merge records/w92tip
xargs -P 4 -L 1 python ../w92_params_1km_20261126/fly_w92.py < jobs.txt > check.log 2>&1
echo QUEUE DONE >> check.log
