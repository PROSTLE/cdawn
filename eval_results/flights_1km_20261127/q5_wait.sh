#!/bin/bash
# Q5 (FLIGHTS_PENDING fly row 6) right after Q4: waits for Q4's ALL_DONE, then 60 s, then flies main 1547526 from its
# own folder (Q4 flies from cdawn_q4_1547526, left as it is). Q3 waits for the fast-refill fix (07 D259), so Q5 takes
# this slot (the user, 2026-11-28). Started detached in the container (m1_wait.sh pattern):
#   docker exec -d meity_uav_challenge bash /workspace/test/q5_wait.sh
L=/workspace/test/cdawn_runs/q4_flight.log
W=/workspace/test/cdawn_runs/q5_wait.log
echo "q5 wait $(date -u +%FT%TZ)" >> $W
while ! grep -q ALL_DONE $L; do sleep 60; done
echo "q4 ALL_DONE seen $(date -u +%FT%TZ)" >> $W
sleep 60
echo "q5 start $(date -u +%FT%TZ)" >> $W
CODE=/workspace/test/cdawn_q5_1547526 TEAM=hackatoons bash /workspace/test/q_flight.sh q5 params_r50_tm10.yaml \
    inject_q5_rise.jsonl 7 11 0.1145 4200 20 1200 > /workspace/test/cdawn_runs/q5_flight.log 2>&1
echo "q5 end $(date -u +%FT%TZ)" >> $W
