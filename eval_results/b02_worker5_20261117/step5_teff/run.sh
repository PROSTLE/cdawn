#!/usr/bin/env bash
# B02 step 5: choosing T_eff (07 D99, D118). Harness: GCS outages of 90 (the gcs_outage profile), 300 (gate item 2's
# case) and 600 s, a chain drone lost, a pad drone lost, at T_eff 120, 200 and 360 s, loss 0 and 30 %, R_COMM 50 and
# 100. Twin: fail1, fail3 and gcs_outage at R_COMM 100, seed 1, T_eff 120 and 200 (360 is the step's own flights).
cd "$(dirname "$0")/../../.."
D=eval_results/b02_worker5_20261117/step5_teff
for te in 120 200 360; do
  python eval_results/b02_worker5_20261117/step5_gate.py --workers 4 --t-eff $te --rates 0,0.3 --ranges 50,100 \
    --cases h_lost,h_lost_on_pad,h_gcs_outage_90s,h_gcs_outage_300s,h_gcs_outage_600s --out $D/harness_teff$te > /dev/null
done &
for te in 120 200; do
  for p in fail1 fail3 gcs_outage; do
    python eval_results/b02_worker5_20261117/fly.py --profile $p --rcomm 100 --seed 1 --t-eff $te --out $D/twin_teff$te > $D/twin_teff${te}_$p.out 2>&1 &
  done
done
wait
echo ALL_DONE
