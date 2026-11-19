#!/bin/bash
# B05 step 3, first question (2026-11-19): what does uavsim do with a drone whose autopilot has stopped? A short 4-drone
# flight (W2.1's scenario, frontier mode, b08_params: R_COMM 100, T_MAX_BATTERY 10 min, R_SAFE 20) on 2b382ac (07 D157). Once
# ardupilot_iris_gimbal_1 is airborne after runner time 150 s, kill_sitl.py SIGKILLs its arducopter process from outside
# our code. Read afterwards from the archive: the dead drone's Gazebo pose (does it fall, hover, drift?), whether the
# world kept stepping (the other three drones' clocks and the lockstep warnings), and whether our runner noticed from
# silence alone and kept flying the other three. Runs after the step 2 flight; flights stay one at a time (07 D151).
SCEN=w2_four_drones_headless.yaml
PAR=/workspace/test/scenarios/b08_params.yaml
CODE=/workspace/test/cdawn_b05step3
SEED=20261119
VICTIM=ardupilot_iris_gimbal_1
source /opt/ros/humble/setup.bash
export PYTHONPATH=/workspace/test/cdawn_deps:$PYTHONPATH
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT=/workspace/test/cdawn_runs/b05probe_flight_$STAMP
echo "OUT=$OUT"; echo "start $(date -u +%T)"; echo "code $(cat $CODE/COMMIT)"
cd /workspace/uavsim
timeout 900 ./bin/uavsim up ../test/scenarios/$SCEN --team cdawn --seed $SEED 2>&1 | grep -E "run log|rror|Traceback|seed"
echo "up done $(date -u +%T)"
cp /tmp/uavsim/rescue/manifest.json ${OUT}_manifest.json
cd $CODE
python3 /workspace/test/kill_sitl.py --events-glob "$OUT/events.jsonl" --manifest /tmp/uavsim/rescue/manifest.json \
    --drone $VICTIM --mission-t 150 --runner-clock --require-airborne --airborne-wait-s 250 \
    --log ${OUT}_kill.jsonl --give-up-s 3000 > ${OUT}_kill.txt 2>&1 &
KILLER=$!
timeout 2400 python3 -W ignore -m cdawn.backends.uavsim.runner --out $OUT --params $PAR \
    --policy-mode frontier --duration 480 2>&1 | tail -60
echo "runner exit=${PIPESTATUS[0]} $(date -u +%T)"
kill $KILLER 2>/dev/null; cat ${OUT}_kill.txt
cd /workspace/uavsim
RUN=$(ls -dt uavsim_runs/cdawn_* | grep -v tar.gz | head -1)
grep -rhoE "Drained[^\"]{0,80}|lockstep[^\"]{0,80}|[Tt]imeout[^\"]{0,80}" $RUN 2>/dev/null | sort | uniq -c | head -20
timeout 600 ./bin/uavsim down ../test/scenarios/$SCEN 2>&1 | grep -E "hand in|sha256"
pkill -f mavproxy.py; pkill ruby; true
cd $CODE
python3 tools/uavsim_bag_check.py /workspace/uavsim/$RUN.tar.gz --r-safe 20 --t-max-s 600 --json $OUT/bag_check.json
echo "bag_check exit=$?"
sha256sum /workspace/uavsim/$RUN.tar.gz
echo "ARCHIVE=/workspace/uavsim/$RUN.tar.gz"
echo "end $(date -u +%T)"
echo ALL_DONE
