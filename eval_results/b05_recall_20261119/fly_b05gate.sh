#!/usr/bin/env bash
# B05 (07 D175): B04 final batch's bridge and drop profiles (fail1, relay_loss, drop_rot900, drop_rot1200, combined x
# R_COMM 50, 100 x seeds 1-5, fleet fleet_needed + 1) on a fixed commit. Copy it to eval_results/w4_20261119/ of a worktree
# of that commit and run it there with a relative out dir:   bash eval_results/w4_20261119/fly_b05gate.sh runs/gate 4
set -u
OUT=${1:?out dir}; J=${2:-8}
cd "$(dirname "$0")/../.."
source .venv/bin/activate
mkdir -p "$OUT"
for p in fail1 relay_loss drop_rot900 drop_rot1200 combined; do
  for r in 50 100; do for s in 1 2 3 4 5; do [ -f "$OUT/${p}_s${s}_r${r}.json" ] || echo "$p $r $s"; done; done
done | xargs -P "$J" -L 1 bash -c 'SPARES=1 python eval_results/b04_worker2_20261118/fly_gate.py --profile $0 --rcomm $1 --seed $2 --out '"$OUT"' > '"$OUT"'/$0_s$2_r$1.out 2>&1 || echo "FAILED $0 $1 $2"'
python tools/sortie_duration.py "$OUT/logs" > "$OUT/sortie_duration.txt" 2>&1 || echo "FAILED sortie_duration"
echo ALL_DONE
