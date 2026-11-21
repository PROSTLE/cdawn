#!/usr/bin/env bash
# 07 D200: D199's 27 raised-start flights (`../rsafe_start_20261121/fly_start.py`, README there) re-flown on this tree, to
# compare with the result files D199 kept (`../rsafe_start_20261121/start/`). Twin only.   bash <this> <out dir> [J]
set -u
OUT=${1:?out dir}; J=${2:-3}
cd "$(dirname "$0")/../.."
source .venv/bin/activate
mkdir -p "$OUT"
{
  for rs in 21 22 23 24 25 26; do for s in 1 2 3; do echo "50 $rs 20 $s"; done; done
  for s in 1 2 3; do echo "75 30 20 $s"; echo "50 20 10 $s"; done
  echo "75 25 20 1"; echo "100 25 20 1"; echo "100 30 20 1"
} | while read rc rs tm s; do
  [ -f "$OUT/start_rc${rc}_rs${rs}_tm${tm}_s${s}.json" ] || echo "$rc $rs $tm $s"
done | xargs -P "$J" -L 1 bash -c 'SPARES=1 python eval_results/rsafe_start_20261121/fly_start.py --rcomm $0 --rsafe $1 --tmax-min $2 --seed $3 --out '"$OUT"' > '"$OUT"'/start_rc$0_rs$1_tm$2_s$3.out 2>&1 || echo "FAILED $0 $1 $2 $3"'
python tools/sortie_duration.py "$OUT/logs" > "$OUT/sortie_duration.txt" 2>&1 || echo "FAILED sortie_duration"
echo ALL_DONE
