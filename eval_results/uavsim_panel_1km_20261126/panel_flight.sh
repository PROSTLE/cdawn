#!/bin/bash
# Panel switch-off on the 1 km forest: b14_flight2.sh (B14 flight B re-flown) with CODE, OUT and --panel-port changed; the switch-off is clicked in our console (cdawn.server in uavsim mode, beside this container on the host network), not read from an inject file.
# the design cache and the schedule check changed; no --inject (undisturbed). --duration past the schedule's last landing
# (Mac: 3199 s at R_COMM 50, 3308 s at 100; the line outlives mission.duration_s, conveyor.line_end_s, 07 D101): the
# runner stops by itself once the line has ended and every drone is home (all_home_after_line_end).
# Usage: b14_flight.sh <tag> <params file> <expected n_slots> <expected fleet_needed> <expected covered_fraction> <duration>
TAG=$1; PAR=/workspace/test/scenarios/$2; NSLOT=$3; FLEET=$4; COV=$5; DUR=$6
SCEN=b14_fleet24_1km_headless.yaml       # the organisers' forest_rescue.yaml at 1c84ba1, 24 drones, headless
CODE=/workspace/test/cdawn_panel
TEAM=${TEAM:-hackatoons}                 # the team name (07 change log 2026-11-24); flight A ran as cdawn
SEED=1734979148                          # B05's layout seed (07 D153), reused so A and B share one layout
source /opt/ros/humble/setup.bash
export PYTHONPATH=/workspace/test/cdawn_deps:$PYTHONPATH
export CDAWN_DESIGN_CACHE=/workspace/test/cdawn_runs/design_cache_b14   # F3: the schedule-only build warms it
mkdir -p $CDAWN_DESIGN_CACHE
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT=/workspace/test/cdawn_runs/${TAG}_$STAMP
echo "OUT=$OUT"; echo "start $(date -u +%T)"; echo "code $(cat $CODE/COMMIT)"; echo "params $(grep -v '^#' $PAR | tr '\n' ' ')"
cd /workspace/uavsim
timeout 1800 ./bin/uavsim up ../test/scenarios/$SCEN --team $TEAM --seed $SEED 2>&1 | grep -E "run log|rror|Traceback|seed"
echo "up done $(date -u +%T)"
cp /tmp/uavsim/rescue/manifest.json ${OUT}_manifest.json
cd $CODE
timeout 5400 python3 -W ignore -m cdawn.backends.uavsim.runner --out ${OUT}_schedule --params $PAR \
    --policy-mode conveyor --schedule-only > ${OUT}_schedule.txt 2>&1
SX=$?
echo "schedule exit=$SX $(date -u +%T)"; head -c 1500 ${OUT}_schedule.txt; echo
if [ $SX -eq 0 ] && grep -q "\"n_slots\": $NSLOT," ${OUT}_schedule.txt && grep -q "\"fleet_needed\": $FLEET," ${OUT}_schedule.txt \
   && grep -q "\"covered_fraction\": $COV" ${OUT}_schedule.txt \
   && grep -q "\"relay_spacing_fraction\": 0.95" ${OUT}_schedule.txt; then
  timeout 64800 python3 -W ignore -m cdawn.backends.uavsim.runner --out $OUT --params $PAR \
      --policy-mode conveyor --duration $DUR --panel-port 8790 2>&1 | tail -80
  echo "runner exit=${PIPESTATUS[0]} $(date -u +%T)"
else
  echo "SCHEDULE CHECK FAILED: no flight"
fi
cd /workspace/uavsim
RUN=$(ls -dt uavsim_runs/${TEAM}_* | grep -v tar.gz | head -1)
timeout 900 ./bin/uavsim down ../test/scenarios/$SCEN 2>&1 | grep -E "hand in|sha256"
pkill -f mavproxy.py; pkill ruby; true
./bin/uavsim review $RUN.tar.gz -o $OUT/tracks.png 2>&1 | grep -vE "^\[INFO\]" | tail -40
cd $CODE
python3 tools/uavsim_pad_check.py /workspace/uavsim/$RUN.tar.gz --events $OUT/events.jsonl --json $OUT/pad_check.json 2>&1 | grep -v INFO
python3 tools/uavsim_bag_check.py /workspace/uavsim/$RUN.tar.gz --r-safe 20 --t-max-s 1200 --json $OUT/bag_check.json
echo "bag_check exit=$?"
sha256sum /workspace/uavsim/$RUN.tar.gz
echo "ARCHIVE=/workspace/uavsim/$RUN.tar.gz"
echo "end $(date -u +%T)"
echo ALL_DONE
