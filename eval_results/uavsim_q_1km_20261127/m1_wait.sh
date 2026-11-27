#!/bin/bash
# M1 (FLIGHTS_PENDING row 3a, 07 D248) right after Q1: waits for Q1's ALL_DONE, then 60 s, then flies the B15 merge
# commit's tree from its own folder (Q1 flies from cdawn_q, which is left as it is). Started detached in the container:
#   docker exec -d meity_uav_challenge bash /workspace/test/m1_wait.sh
L=/workspace/test/cdawn_runs/q1_flight.log
echo "m1 wait $(date -u +%FT%TZ)" >> /workspace/test/cdawn_runs/m1_wait.log
while ! grep -q ALL_DONE $L; do sleep 60; done
echo "q1 ALL_DONE seen $(date -u +%FT%TZ)" >> /workspace/test/cdawn_runs/m1_wait.log
sleep 60
echo "m1 start $(date -u +%FT%TZ)" >> /workspace/test/cdawn_runs/m1_wait.log
CODE=/workspace/test/cdawn_m1 TEAM=hackatoons bash /workspace/test/q_flight.sh m1 params_r50.yaml - 14 18 0.5018 4200 20 1200 \
    > /workspace/test/cdawn_runs/m1_flight.log 2>&1
echo "m1 end $(date -u +%FT%TZ)" >> /workspace/test/cdawn_runs/m1_wait.log
