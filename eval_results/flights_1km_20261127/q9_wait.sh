#!/bin/bash
# Q9 / R1 (FLIGHTS_PENDING row R1): the hand-in code 81beeb5 on the organisers' 500 m forest, undisturbed R_COMM 50,
# right after Q7: waits for q7_wait.sh's "q7 end" line (written however Q7 ends), then 60 s. The 500 m simulator is a
# clone of the organisers' repository at 0875e3e in /workspace/test/uavsim_0875e3e (build/ copied from /workspace/uavsim,
# whose plugins 0875e3e does not change); /workspace/uavsim is not touched. q_flight_v2.sh is the repository's
# q_flight.sh (takes SCEN, UAVSIM, CDAWN_SCEN), installed under a new name so the running flights' script is not
# replaced (the user, 2026-11-29). Started detached in the container:
#   docker exec -d meity_uav_challenge bash /workspace/test/q9_wait.sh
L=/workspace/test/cdawn_runs/q7_wait.log
W=/workspace/test/cdawn_runs/q9_wait.log
echo "q9 wait $(date -u +%FT%TZ)" >> $W
while ! grep -q "q7 end" $L; do sleep 60; done
echo "q7 end seen $(date -u +%FT%TZ)" >> $W
sleep 60
echo "q9 start $(date -u +%FT%TZ)" >> $W
cd /workspace/test
CODE=/workspace/test/cdawn_q9_81beeb5 TEAM=hackatoons SCEN=fleet20_500m_headless.yaml \
    UAVSIM=/workspace/test/uavsim_0875e3e CDAWN_SCEN=uavsim_forest_500 \
    bash /workspace/test/q_flight_v2.sh q9 params_r50.yaml - 15 19 0.8704 4200 20 1200 \
    > /workspace/test/cdawn_runs/q9_flight.log 2>&1
echo "q9 end $(date -u +%FT%TZ)" >> $W
