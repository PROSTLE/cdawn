#!/bin/bash
# One flight of the 1 km queue (docs/FLIGHTS_PENDING.md rows Q0-Q7): ../uavsim_panel_1km_20261126/panel_flight.sh with
# the params file, the inject file and the judged R_SAFE / T_MAX as arguments, and the mission log check (row L).
# Runs inside the organisers' container, detached (CLAUDE.md §5):
#   docker exec -d meity_uav_challenge bash -c "TEAM=hackatoons bash /workspace/test/q_flight.sh q1 params_r50.yaml \
#     inject_q1.jsonl 14 18 0.5018 3700 20 1200 > /workspace/test/cdawn_runs/q1_flight.log 2>&1"
# Usage: q_flight.sh <tag> <params file> <inject file or -> <n_slots> <fleet_needed> <covered_fraction> <duration>
#                    <R_SAFE to judge> <T_MAX s to judge>
# The expected n_slots / fleet_needed / covered_fraction come from the twin dry run's line (FLIGHTS_PENDING row).
# Q0 (no line) passes n_slots "-": the runner must end on mission_not_possible with 0 take-offs.
TAG=$1; PAR=/workspace/test/scenarios/$2; INJ=$3; NSLOT=$4; FLEET=$5; COV=$6; DUR=$7; RSAFE=$8; TMAXS=$9
SCEN=${SCEN:-b14_fleet24_1km_headless.yaml}   # the organisers' forest_rescue.yaml, 24 drones, headless (as flights A, B2, 0c)
UAVSIM=${UAVSIM:-/workspace/uavsim}     # the organisers' repository; Q9 (500 m): a clean copy at their 0875e3e
CDAWN_SCEN=${CDAWN_SCEN:-uavsim_forest_1000}   # our runner's world; Q9: uavsim_forest_500 (the runner's default is 1000)
CODE=${CODE:-/workspace/test/cdawn_q}    # the commit's tree with a COMMIT file (FLIGHTS_PENDING "How to fly one")
TEAM=${TEAM:-hackatoons}
SEED=1734979148                          # flight A's layout (07 D153), so every 1 km flight compares with A and 0c
source /opt/ros/humble/setup.bash
export PYTHONPATH=/workspace/test/cdawn_deps:$PYTHONPATH
export CDAWN_DESIGN_CACHE=/workspace/test/cdawn_runs/design_cache_q
mkdir -p $CDAWN_DESIGN_CACHE
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT=/workspace/test/cdawn_runs/${TAG}_$STAMP
INJARG=""; [ "$INJ" != "-" ] && INJARG="--inject /workspace/test/scenarios/$INJ"
echo "OUT=$OUT"; echo "world $SCEN / $CDAWN_SCEN from $UAVSIM"; echo "start $(date -u +%T)"; echo "code $(cat $CODE/COMMIT)"; echo "params $(grep -v '^#' $PAR | tr '\n' ' ')"
[ -n "$INJARG" ] && { echo "inject:"; grep -v '^#' /workspace/test/scenarios/$INJ; }
cd $UAVSIM
timeout 1800 ./bin/uavsim up /workspace/test/scenarios/$SCEN --team $TEAM --seed $SEED 2>&1 | grep -E "run log|rror|Traceback|seed"
echo "up done $(date -u +%T)"
cp /tmp/uavsim/rescue/manifest.json ${OUT}_manifest.json
cd $CODE
if [ "$NSLOT" = "-" ]; then
  timeout 5400 python3 -W ignore -m cdawn.backends.uavsim.runner --scenario $CDAWN_SCEN --out $OUT --params $PAR --policy-mode conveyor \
      --duration $DUR 2>&1 | tail -40
  echo "runner exit=${PIPESTATUS[0]} $(date -u +%T)"
else
  timeout 5400 python3 -W ignore -m cdawn.backends.uavsim.runner --scenario $CDAWN_SCEN --out ${OUT}_schedule --params $PAR \
      --policy-mode conveyor --schedule-only > ${OUT}_schedule.txt 2>&1
  SX=$?
  echo "schedule exit=$SX $(date -u +%T)"; head -c 1500 ${OUT}_schedule.txt; echo
  if [ $SX -eq 0 ] && grep -q "\"n_slots\": $NSLOT," ${OUT}_schedule.txt && grep -q "\"fleet_needed\": $FLEET," ${OUT}_schedule.txt \
     && grep -q "\"covered_fraction\": $COV" ${OUT}_schedule.txt; then
    timeout 64800 python3 -W ignore -m cdawn.backends.uavsim.runner --scenario $CDAWN_SCEN --out $OUT --params $PAR \
        --policy-mode conveyor --duration $DUR --panel-port 8790 $INJARG 2>&1 | tail -80
    echo "runner exit=${PIPESTATUS[0]} $(date -u +%T)"
  else
    echo "SCHEDULE CHECK FAILED: no flight"
  fi
fi
cd $UAVSIM
RUN=$(ls -dt uavsim_runs/${TEAM}_* | grep -v tar.gz | head -1)
timeout 900 ./bin/uavsim down /workspace/test/scenarios/$SCEN 2>&1 | grep -E "hand in|sha256"
pkill -f mavproxy.py; pkill ruby; true    # inside the organisers' container only, as every earlier flight script
./bin/uavsim review $RUN.tar.gz -o $OUT/tracks.png 2>&1 | grep -vE "^\[INFO\]" | tail -40
cd $CODE
python3 tools/uavsim_pad_check.py $UAVSIM/$RUN.tar.gz --events $OUT/events.jsonl --json $OUT/pad_check.json 2>&1 | grep -v INFO
python3 tools/uavsim_bag_check.py $UAVSIM/$RUN.tar.gz --r-safe $RSAFE --t-max-s $TMAXS --json $OUT/bag_check.json
echo "bag_check exit=$?"
python3 tools/mission_log_check.py $OUT; echo "mission_log_check exit=$?"
sha256sum $UAVSIM/$RUN.tar.gz
echo "ARCHIVE=$UAVSIM/$RUN.tar.gz"
echo "end $(date -u +%T)"
echo ALL_DONE
