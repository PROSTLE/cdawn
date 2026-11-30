#!/bin/bash
# Q3 re-fly on the geofence fix (tag q3f, main 91f002d, 07 D263; the user let Claude decide, 2026-11-30): the q3r flight on
# 81beeb5 was stopped about 1.5 h in so this flight carries the organisers new geofence rule. Same params, inject and
# schedule check as q3r (formation untouched by the fix). Waits for q3r_wait.sh "q3r end" line (its script shuts the
# simulator down first), then 60 s.
#   docker exec -d meity_uav_challenge bash /workspace/test/q3f_wait.sh
L=/workspace/test/cdawn_runs/q3r_wait.log
W=/workspace/test/cdawn_runs/q3f_wait.log
echo "q3f wait $(date -u +%FT%TZ)" >> $W
while ! grep -q "q3r end" $L; do sleep 30; done
echo "q3r end seen $(date -u +%FT%TZ)" >> $W
sleep 60
echo "q3f start $(date -u +%FT%TZ)" >> $W
CODE=/workspace/test/cdawn_q3_91f002d TEAM=hackatoons bash /workspace/test/q_flight.sh q3f params_r100.yaml \
    inject_q3r_ab.jsonl 11 14 0.6869 4200 20 1200 > /workspace/test/cdawn_runs/q3f_flight.log 2>&1
echo "q3f end $(date -u +%FT%TZ)" >> $W
