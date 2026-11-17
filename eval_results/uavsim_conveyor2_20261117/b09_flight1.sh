#!/bin/bash
# B09 flight 1: B08's case again (8 drones, R_COMM 100, T_MAX_BATTERY 10 min, R_SAFE 20) on B02's take-off
# change (code 3348fde, in test/cdawn_3348fde). Waits for the scouting flight's ALL_DONE (one flight at a time),
# then B08's b08_flight.sh unchanged except the code folder. Ends ALL_DONE.
SCOUT_LOG=/workspace/test/cdawn_runs/b09_scout16.log
until grep -q ALL_DONE $SCOUT_LOG; do sleep 60; done
sleep 30
SCEN=b03_fleet8_headless.yaml
PAR=/workspace/test/scenarios/b08_params.yaml
CODE=/workspace/test/cdawn_3348fde
source /opt/ros/humble/setup.bash
export PYTHONPATH=/workspace/test/cdawn_deps:$PYTHONPATH
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT=/workspace/test/cdawn_runs/b09_flight1_$STAMP
echo "OUT=$OUT"; echo "start $(date -u +%T)"
cd /workspace/uavsim
timeout 900 ./bin/uavsim up ../test/scenarios/$SCEN --team cdawn 2>&1 | grep -E "run log|rror|Traceback"
echo "up done $(date -u +%T)"
cd $CODE
timeout 600 python3 -W ignore -m cdawn.backends.uavsim.runner --out ${OUT}_schedule --params $PAR \
    --policy-mode conveyor --schedule-only > ${OUT}_schedule.txt 2>&1
SX=$?
echo "schedule exit=$SX $(date -u +%T)"; head -c 1500 ${OUT}_schedule.txt; echo
if [ $SX -eq 0 ] && grep -q "\"n_slots\": 5" ${OUT}_schedule.txt; then
  timeout 14400 python3 -W ignore -m cdawn.backends.uavsim.runner --out $OUT --params $PAR \
      --policy-mode conveyor --launch-until 1000 --duration 2400 2>&1 | tail -60
  echo "runner exit=${PIPESTATUS[0]} $(date -u +%T)"
else
  echo "SCHEDULE CHECK FAILED: no flight"
fi
cd /workspace/uavsim
RUN=$(ls -dt uavsim_runs/cdawn_* | grep -v tar.gz | head -1)
timeout 300 ./bin/uavsim down ../test/scenarios/$SCEN 2>&1 | grep -E "hand in|sha256"
pkill -f mavproxy.py; pkill ruby; true
./bin/uavsim review $RUN.tar.gz -o $OUT/tracks.png 2>&1 | grep -vE "^\[INFO\]" | tail -40
cd $CODE
python3 tools/uavsim_pad_check.py /workspace/uavsim/$RUN.tar.gz --json $OUT/pad_check.json 2>&1 | grep -v INFO
python3 tools/uavsim_bag_check.py /workspace/uavsim/$RUN.tar.gz --r-safe 20 --t-max-s 600 --json $OUT/bag_check.json
echo "bag_check exit=$?"
sha256sum /workspace/uavsim/$RUN.tar.gz
echo "ARCHIVE=/workspace/uavsim/$RUN.tar.gz"
echo "end $(date -u +%T)"
echo ALL_DONE
