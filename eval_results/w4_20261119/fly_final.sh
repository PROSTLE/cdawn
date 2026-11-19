#!/usr/bin/env bash
# B04 step 7, the final batch: varied seeds 1-5 x the eleven profiles + drop_rot900, drop_rot1200 x R_COMM 50, 100,
# fleet fleet_needed + 1 (fly_gate.py, SPARES=1), logs kept. Re-run to resume: flights with a result are skipped. Run from a worktree of a fixed commit with a relative out dir.
#   bash eval_results/w4_20261119/fly_final.sh runs/w4_final [parallel jobs, default 8]
set -u
OUT=${1:?out dir}; J=${2:-8}
cd "$(dirname "$0")/../.."
source .venv/bin/activate
mkdir -p "$OUT"
for p in baseline fail1 fail2 fail3 relay_loss ber_1e-4 gcs_outage interference emergency endurance_drop combined drop_rot900 drop_rot1200; do
  for r in 50 100; do for s in 1 2 3 4 5; do [ -f "$OUT/${p}_s${s}_r${r}.json" ] || echo "$p $r $s"; done; done
done | xargs -P "$J" -L 1 bash -c 'SPARES=1 python eval_results/b04_worker2_20261118/fly_gate.py --profile $0 --rcomm $1 --seed $2 --out '"$OUT"' > '"$OUT"'/$0_s$2_r$1.out 2>&1 || echo "FAILED $0 $1 $2"'
python tools/sortie_duration.py "$OUT/logs" > "$OUT/sortie_duration.txt" 2>&1 || echo "FAILED sortie_duration"
echo ALL_DONE
