#!/bin/bash
# Q3 (FLIGHTS_PENDING fly row 5) right after Q5: waits for q5_wait.sh's "q5 end" line (written however Q5 ends, so a
# failed Q5 schedule check does not hold Q3 back), then 60 s, then flies main 81beeb5 (D259 + D261 + D262) from its own
# folder (the user, 2026-11-29; moved 7d8cfb9 -> dfd1874 (D261) -> 81beeb5 (D262)). Started detached in the container (m1_wait.sh pattern):
#   docker exec -d meity_uav_challenge bash /workspace/test/q3_wait.sh
L=/workspace/test/cdawn_runs/q5_wait.log
W=/workspace/test/cdawn_runs/q3_wait.log
echo "q3 wait $(date -u +%FT%TZ)" >> $W
while ! grep -q "q5 end" $L; do sleep 60; done
echo "q5 end seen $(date -u +%FT%TZ)" >> $W
sleep 60
echo "q3 start $(date -u +%FT%TZ)" >> $W
CODE=/workspace/test/cdawn_q3_81beeb5 TEAM=hackatoons bash /workspace/test/q_flight.sh q3 params_r100.yaml \
    inject_q3_ab.jsonl 11 14 0.6869 4200 20 1200 > /workspace/test/cdawn_runs/q3_flight.log 2>&1
echo "q3 end $(date -u +%FT%TZ)" >> $W
