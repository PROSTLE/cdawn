#!/bin/bash
# Q7, the hand-in flight (FLIGHTS_PENDING fly row 9), right after Q3: waits for q3_wait.sh's "q3 end" line (written
# however Q3 ends), then 60 s, then flies main 81beeb5 (D259 + D261 + D262) from its own folder; the user chose this
# commit and moved Q7 ahead of the Q4 re-fly (2026-11-29). Started detached in the container (m1_wait.sh pattern):
#   docker exec -d meity_uav_challenge bash /workspace/test/q7_wait.sh
L=/workspace/test/cdawn_runs/q3_wait.log
W=/workspace/test/cdawn_runs/q7_wait.log
echo "q7 wait $(date -u +%FT%TZ)" >> $W
while ! grep -q "q3 end" $L; do sleep 60; done
echo "q3 end seen $(date -u +%FT%TZ)" >> $W
sleep 60
echo "q7 start $(date -u +%FT%TZ)" >> $W
CODE=/workspace/test/cdawn_q7_81beeb5 TEAM=hackatoons bash /workspace/test/q_flight.sh q7 params_r50.yaml - \
    14 18 0.5018 4200 20 1200 > /workspace/test/cdawn_runs/q7_flight.log 2>&1
echo "q7 end $(date -u +%FT%TZ)" >> $W
