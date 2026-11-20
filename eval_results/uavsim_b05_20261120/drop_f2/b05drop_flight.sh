#!/bin/bash
# B05 review F2 and F3 (07 D179): the combined flight (b05comb_flight.sh, 2026-11-19) flown again on the code that fixes
# the T_MAX_BATTERY drop: one memoised computation for every drone (07 D181), a fast exit's brake before its home leg
# (D183) and a successor line that flies one pass once whole (D182); COMMIT file. The same case for a direct comparison:
# fleet 20 (fleet_needed + 1), R_COMM 50, T_MAX_BATTERY 20 min, R_SAFE 20, --seed 1734979148 and the same panel
# commands (inject_combined.jsonl, chosen before the first flight): radio off for gimbal_13 at mission time 460 s, the
# emergency mark at (0, 200) at 630 s, radio on at 700 s, bit-error rate 1e-3 from 850 to 1000 s, T_MAX_BATTERY
# 20 -> 15 min at 1250 s. Copy of b05comb_flight.sh with the code, the output name and --duration changed (4200: the
# successor flies after the first line's end; the runner still stops once all are home after the last landing).
# Flies only if the drone-free schedule check gives 15 slots, fleet_needed 19 and the split chain.
SCEN=b03_fleet20_headless.yaml          # 20 drones (B09 flight 3's scenario file)
PAR=/workspace/test/scenarios/b09_params_r50.yaml
CODE=/workspace/test/cdawn_b05drop
SEED=1734979148                          # the combined flight's layout (drawn 2026-11-19)
source /opt/ros/humble/setup.bash
export PYTHONPATH=/workspace/test/cdawn_deps:$PYTHONPATH
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT=/workspace/test/cdawn_runs/b05drop_flight_$STAMP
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
  timeout 64800 python3 -W ignore -m cdawn.backends.uavsim.runner --out $OUT --params $PAR \
      --policy-mode conveyor --duration 4200 --inject /workspace/test/inject_combined.jsonl 2>&1 | tail -80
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
