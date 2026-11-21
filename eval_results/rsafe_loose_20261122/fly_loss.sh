#!/usr/bin/env bash
# Issue 1 of the 07 D199 follow-up: fail1, fail3 (and relay_loss, which always takes a link drone) at R_COMM 50, start
# R_SAFE 20 / 23 / 25 / 26 m, seeds 1-2, fleet fleet_needed + 1. Twin only.   bash <this> <out dir> [J]
set -u
OUT=${1:?out dir}; J=${2:-3}
cd "$(dirname "$0")/../.."
source .venv/bin/activate
mkdir -p "$OUT"
for p in fail1 fail3 relay_loss; do for rs in 20 23 25 26; do for s in 1 2; do
  [ -f "$OUT/${p}_rc50_rs${rs}_s${s}.json" ] || echo "$p $rs $s"
done; done; done | xargs -P "$J" -L 1 bash -c 'SPARES=1 python eval_results/rsafe_loose_20261122/fly_loss.py --profile $0 --rcomm 50 --rsafe $1 --seed $2 --out '"$OUT"' > '"$OUT"'/$0_rc50_rs$1_s$2.out 2>&1 || echo "FAILED $0 $1 $2"'
python tools/sortie_duration.py "$OUT/logs" > "$OUT/sortie_duration.txt" 2>&1 || echo "FAILED sortie_duration"
echo ALL_DONE
