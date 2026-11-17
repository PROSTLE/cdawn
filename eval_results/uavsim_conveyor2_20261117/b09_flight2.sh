#!/bin/bash
# B09 flight 2 (brief B09 "What to fly" 2): the scouting flight's case again (16 drones, R_COMM 100, T_MAX_BATTERY 20 min)
# on main with B02's take-off change, end rule and entrant change; the runner flies the end rule (no --launch-until).
# Copy of b09_scout.sh: code from CODE, run until the line has ended and every drone is home.
SCEN=b03_fleet16_headless.yaml
PAR=/workspace/test/scenarios/b09_params.yaml
CODE=/workspace/test/cdawn_flight2   # the commit flown is in $CODE/COMMIT
source /opt/ros/humble/setup.bash
export PYTHONPATH=/workspace/test/cdawn_deps:$PYTHONPATH
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT=/workspace/test/cdawn_runs/b09_flight2_$STAMP
echo "OUT=$OUT"; echo "start $(date -u +%T)"; echo "code $(cat $CODE/COMMIT)"
cd /workspace/uavsim
timeout 1500 ./bin/uavsim up ../test/scenarios/$SCEN --team cdawn 2>&1 | grep -E "run log|rror|Traceback"
echo "up done $(date -u +%T)"
cp /tmp/uavsim/rescue/manifest.json ${OUT}_manifest.json   # the run's manifest, kept (the scouting flight's was overwritten)
cd $CODE
timeout 900 python3 -W ignore -m cdawn.backends.uavsim.runner --out ${OUT}_schedule --params $PAR \
    --policy-mode conveyor --schedule-only > ${OUT}_schedule.txt 2>&1
SX=$?
echo "schedule exit=$SX $(date -u +%T)"; head -c 1500 ${OUT}_schedule.txt; echo
if [ $SX -eq 0 ] && grep -q "\"n_slots\": 13" ${OUT}_schedule.txt; then
  timeout 28800 python3 -W ignore -m cdawn.backends.uavsim.runner --out $OUT --params $PAR \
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
