#!/usr/bin/env bash
# 07 D199 follow-up, issues 3 and 4: undisturbed flights at R_COMM 50, start R_SAFE 20-26 m, seed 1 (route to the mast
# by phase, `mast_route.py`), and fleets smaller than the line at 0.8 needs at R_SAFE 20 (R_COMM 50 fleet 9, 75 fleet 6,
# 100 fleet 5, seeds 1-2), which D199's fallback flies at a wider spacing where they were refused. Twin only.
#   bash <this> <out dir> [J]
set -u
OUT=${1:?out dir}; J=${2:-3}
cd "$(dirname "$0")/../.."
source .venv/bin/activate
mkdir -p "$OUT"
{
  for rs in 20 21 22 23 24 25 26; do echo "baseline 50 $rs 1 -"; done
  for s in 1 2; do echo "baseline 50 20 $s 9"; echo "baseline 75 20 $s 6"; echo "baseline 100 20 $s 5"; done
} | while read p rc rs s fl; do
  tag="${p}_rc${rc}_rs${rs}"; [ "$fl" = "-" ] || tag="${tag}_f${fl}"
  [ -f "$OUT/${tag}_s${s}.json" ] || echo "$p $rc $rs $s $fl $tag"
done | xargs -P "$J" -L 1 bash -c 'F=""; [ "$4" = "-" ] || F="--fleet $4"; SPARES=1 python eval_results/rsafe_loose_20261122/fly_loss.py --profile $0 --rcomm $1 --rsafe $2 --seed $3 $F --out '"$OUT"' > '"$OUT"'/$5_s$3.out 2>&1 || echo "FAILED $0 $1 $2 $3 $4"'
python tools/sortie_duration.py "$OUT/logs" > "$OUT/sortie_duration.txt" 2>&1 || echo "FAILED sortie_duration"
echo ALL_DONE
