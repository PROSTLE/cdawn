# FQ2b (FLIGHTS_PENDING row 2 re-flown, 07 D211): fq2_flight.sh with CODE (42142e5), OUT and --duration 4200 changed; the
# successor announced at 900 s now flies (twin: 10 take-offs from 2414 s, last landing 3791 s), so the run must reach it.
# FQ2 (FLIGHTS_PENDING row 2; 07 D209, D206, D197): copy of f1_flight.sh with CODE, OUT, PAR, --inject and the schedule
# check changed. R_COMM 40 at the start (no line at 40 m: the line built for 45 m, spacing 0.88, hops 39.6 m), R_SAFE 20,
# T_MAX_BATTERY 20 min, fleet 20 (fleet_needed 19 + 1); r_comm 100 at 300 s (line kept, D206), r_safe 21 at 900 s
# (announced, D197). The 21 m check after 900 s is done afterwards from the archive.
#!/bin/bash
# B05 Flight 1 (2026-11-21 plan): two changes in one flight, apart in time. The user's console blackout (bit-error rate 1
# from 127.6 s to 256.6 s; 07 D195: held pad drones fly their missed turns late, innermost first) and the switch-off of
# the link-slot drone on entry 17 at 700 s (08 I35: a spare bridges the hole and lands in its apron gap). Case of the
# switch-off flights: fleet 20, R_COMM 50, T_MAX_BATTERY 20 min, R_SAFE 20, --seed 1734979148 (07 D153). Copy of
# b05switchfix_flight.sh with CODE, OUT and --inject changed. Flies only if the drone-free schedule check gives 15 slots,
# fleet_needed 19 and the split chain. Code: the commit in $CODE/COMMIT (main with D195 and the I35 merge).
SCEN=b03_fleet20_headless.yaml          # 20 drones (B09 flight 3's scenario file)
PAR=/workspace/test/scenarios/fq2_params_r40.yaml
CODE=/workspace/test/cdawn_fq2b
SEED=1734979148                          # fresh layout, drawn with secrets.randbelow(2**31-1) on 2026-11-19
source /opt/ros/humble/setup.bash
export PYTHONPATH=/workspace/test/cdawn_deps:$PYTHONPATH
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT=/workspace/test/cdawn_runs/fq2bflight_$STAMP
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
   && grep -q "\"split\": true" ${OUT}_schedule.txt \
   && grep -q "\"relay_spacing_fraction\": 0.88" ${OUT}_schedule.txt; then
  timeout 54000 python3 -W ignore -m cdawn.backends.uavsim.runner --out $OUT --params $PAR \
      --policy-mode conveyor --duration 4200 --inject /workspace/test/inject_fq2.jsonl 2>&1 | tail -80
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
