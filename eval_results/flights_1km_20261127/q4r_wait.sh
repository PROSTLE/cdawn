#!/bin/bash
# Q4 re-flown (tag q4r) right after Q9 (the user moved Q7, the hand-in flight, then Q9, the 500 m flight, ahead of it, 2026-11-29): proves D262 in uavsim (Q4 on 1547526 had 12.79 m against R_SAFE 15 at the
# line's end). Waits for q9_wait.sh's "q9 end" line (written however Q9 ends), then 60 s, then flies main 81beeb5 from
# its own folder (the user, 2026-11-29). Started detached in the container (m1_wait.sh pattern):
#   docker exec -d meity_uav_challenge bash /workspace/test/q4r_wait.sh
L=/workspace/test/cdawn_runs/q9_wait.log
W=/workspace/test/cdawn_runs/q4r_wait.log
echo "q4r wait $(date -u +%FT%TZ)" >> $W
while ! grep -q "q9 end" $L; do sleep 60; done
echo "q9 end seen $(date -u +%FT%TZ)" >> $W
sleep 60
echo "q4r start $(date -u +%FT%TZ)" >> $W
CODE=/workspace/test/cdawn_q4_81beeb5 TEAM=hackatoons bash /workspace/test/q_flight.sh q4r params_r100_rs15.yaml - \
    12 16 0.7523 4200 15 1200 > /workspace/test/cdawn_runs/q4r_flight.log 2>&1
echo "q4r end $(date -u +%FT%TZ)" >> $W
