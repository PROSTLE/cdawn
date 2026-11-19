#!/usr/bin/env bash
# B04 review: re-fly a sample of the flights whose raw logs were not kept, each from a detached worktree of its commit
# (../b04rv_<sha>), and one final-batch flight from ../b04_fly_50744d4. Outputs under each worktree's runs/b04rv/.
set -u
W=/Users/aryankalra/Desktop/iitb
fly() { local wt=$1; shift; (cd "$W/$wt" && source .venv/bin/activate && "$@") ; }
fly b04rv_5d96b44 python eval_results/b04_worker3_20261119/s7_fly.py --sigma 0.33 --rate 0.17 --seed 2 --out runs/b04rv/noise_s2 > $W/b04rv_5d96b44/s7_noise_s2.log 2>&1 &
fly b04rv_a6e25fe python eval_results/b04_worker3_20261119/s7_fly.py --sigma 0.33 --rate 0.17 --seed 2 --out runs/b04rv/noise_s2 > $W/b04rv_a6e25fe/s7_noise_s2.log 2>&1 &
fly b04rv_340991c env SPARES=1 python eval_results/b04_worker2_20261118/fly_gate.py --profile bercurve_1e-3 --rcomm 50 --seed 1 --out runs/b04rv > $W/b04rv_340991c/ber1e-3.log 2>&1 &
fly b04rv_340991c env SPARES=1 python eval_results/b04_worker2_20261118/fly_gate.py --profile bercurve_3e-2 --rcomm 100 --seed 1 --out runs/b04rv > $W/b04rv_340991c/ber3e-2.log 2>&1 &
fly b04rv_770c7a2 env SPARES=1 python eval_results/b04_worker2_20261118/fly_gate.py --profile emergency --rcomm 100 --seed 1 --out runs/b04rv > $W/b04rv_770c7a2/em.log 2>&1 &
fly b04_fly_50744d4 env SPARES=1 python eval_results/b04_worker2_20261118/fly_gate.py --profile fail2 --rcomm 50 --seed 3 --out runs/b04rv > $W/b04_fly_50744d4/rv_fail2.log 2>&1 &
wait; echo ALL_DONE
