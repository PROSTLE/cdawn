#!/bin/bash
# B04 check in uavsim (2026-11-19, user request): main affc43e (B04 steps 0-2, 4 + B10 runner), B10's case: 19 drones, R_COMM 50,
# T_MAX_BATTERY 20 min, R_SAFE 20, a NEW site layout (--seed 911854670, drawn 2026-11-19), no --launch-until. Undisturbed.
# Copy of B10's b10_flight.sh with only the code, seed and output name changed. Flies only if the drone-free
# schedule check gives 15 slots, fleet_needed 19 and the split chain.
SCEN=b10_fleet19_headless.yaml          # b03_fleet20_headless.yaml with name cdawn_b10_fleet19 and count 19
PAR=/workspace/test/scenarios/b09_params_r50.yaml
CODE=/workspace/test/cdawn_affc43e
SEED=911854670                           # fresh layout, drawn with secrets.randbelow(2**31-1) on 2026-11-19
source /opt/ros/humble/setup.bash
export PYTHONPATH=/workspace/test/cdawn_deps:$PYTHONPATH
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT=/workspace/test/cdawn_runs/b04check_flight_$STAMP
echo "OUT=$OUT"; echo "start $(date -u +%T)"; echo "code $(cat $CODE/COMMIT)"
cd /workspace/uavsim
timeout 1500 ./bin/uavsim up ../test/scenarios/$SCEN --team cdawn --seed $SEED 2>&1 | grep -E "run log|rror|Traceback|seed"
echo "up done $(date -u +%T)"
cp /tmp/uavsim/rescue/manifest.json ${OUT}_manifest.json   # the run's manifest, kept
cd $CODE
timeout 900 python3 -W ignore -m cdawn.backends.uavsim.runner --out ${OUT}_schedule --params $PAR \
    --policy-mode conveyor --schedule-only > ${OUT}_schedule.txt 2>&1
SX=$?
echo "schedule exit=$SX $(date -u +%T)"; head -c 1500 ${OUT}_schedule.txt; echo
if [ $SX -eq 0 ] && grep -q "\"n_slots\": 15" ${OUT}_schedule.txt && grep -q "\"fleet_needed\": 19" ${OUT}_schedule.txt \
   && grep -q "\"split\": true" ${OUT}_schedule.txt; then
  timeout 54000 python3 -W ignore -m cdawn.backends.uavsim.runner --out $OUT --params $PAR \
      --policy-mode conveyor --duration 3600 2>&1 | tail -80
  echo "runner exit=${PIPESTATUS[0]} $(date -u +%T)"
else
  echo "SCHEDULE CHECK FAILED: no flight"
fi
cd /workspace/uavsim
RUN=$(ls -dt uavsim_runs/cdawn_* | grep -v tar.gz | head -1)
timeout 600 ./bin/uavsim down ../test/scenarios/$SCEN 2>&1 | grep -E "hand in|sha256"
pkill -f mavproxy.py; pkill ruby; true
./bin/uavsim review $RUN.tar.gz -o $OUT/tracks.png 2>&1 | grep -vE "^\[INFO\]" | tail -40
cd $CODE
python3 tools/uavsim_pad_check.py /workspace/uavsim/$RUN.tar.gz --json $OUT/pad_check.json 2>&1 | grep -v INFO
python3 tools/uavsim_bag_check.py /workspace/uavsim/$RUN.tar.gz --r-safe 20 --t-max-s 1200 --json $OUT/bag_check.json
echo "bag_check exit=$?"
sha256sum /workspace/uavsim/$RUN.tar.gz
echo "ARCHIVE=/workspace/uavsim/$RUN.tar.gz"
echo "end $(date -u +%T)"
echo ALL_DONE
