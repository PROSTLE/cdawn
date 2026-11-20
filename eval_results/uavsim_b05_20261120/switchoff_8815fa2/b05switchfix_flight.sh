#!/bin/bash
# B05 step 2 re-flown (2026-11-20) with the runner-stall fix (07 D178): the switch-off flight. B10's case at fleet 20 (fleet_needed + 1, D144's spare), R_COMM 50,
# T_MAX_BATTERY 20 min, R_SAFE 20, on the undisturbed flight's layout (--seed 1734979148, 07 D153). Code: 8815fa2 (main with 07 D178);
# the first flight was e65d962 (COMMIT file). At mission time 700 s the panel's switch off
# of ardupilot_iris_gimbal_16 (inject_switchoff.jsonl, chosen before the flight, 07 D156). Copy of b05undist_flight.sh with
# the code, the output name and --inject changed; this is b05switch_flight.sh with CODE and OUT changed. Flies only if the drone-free schedule check gives 15 slots,
# fleet_needed 19 and the split chain.
SCEN=b03_fleet20_headless.yaml          # 20 drones (B09 flight 3's scenario file)
PAR=/workspace/test/scenarios/b09_params_r50.yaml
CODE=/workspace/test/cdawn_b05stall
SEED=1734979148                          # fresh layout, drawn with secrets.randbelow(2**31-1) on 2026-11-19
source /opt/ros/humble/setup.bash
export PYTHONPATH=/workspace/test/cdawn_deps:$PYTHONPATH
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT=/workspace/test/cdawn_runs/b05switchfix_flight_$STAMP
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
      --policy-mode conveyor --duration 3600 --inject /workspace/test/inject_switchoff.jsonl 2>&1 | tail -80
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
