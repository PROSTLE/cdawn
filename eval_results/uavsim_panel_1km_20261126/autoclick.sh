#!/bin/bash
# Panel flight 2: wait for the runner's panel port in the newest panel2_* run, start our console on it (port 8766, so
# flight 1's console on 8765 does not clash), then send Switch off on the target drone at mission T through the console
# (autoclick.py). The console keeps running afterwards so the panel can be watched over the tunnel.
# Run in cdawn-twin:b03, --network host, /workspace read-only, /out writable.
R=/workspace/test/cdawn_runs
LOG=/out/autoclick.log
exec > >(tee -a $LOG) 2>&1
echo "autoclick.sh start $(date -u +%FT%TZ)"
until OUT=$(ls -dt $R/panel2_*/ 2>/dev/null | grep -v _schedule | head -1) && [ -n "$OUT" ] && grep -q panel_listening $OUT/events.jsonl 2>/dev/null; do
  sleep 20
done
OUT=${OUT%/}
echo "panel_listening in $OUT at $(date -u +%FT%TZ)"
cd ${CONSOLE_CODE:-/workspace/test/cdawn_panel}   # console code: the flown copy, or a copy with a newer web/ (display only)
CDAWN_UAVSIM_RUN=$OUT CDAWN_PORT=8766 python -m cdawn.server > /out/console.log 2>&1 &
CPID=$!
sleep 5
python /out/autoclick.py --url ws://127.0.0.1:8766/ws --name ardupilot_iris_gimbal_15 --t-click 900 --slot 6
echo "autoclick.py exit=$? $(date -u +%FT%TZ)"
wait $CPID
