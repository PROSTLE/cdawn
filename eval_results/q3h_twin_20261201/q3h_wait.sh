#!/bin/bash
# q3h: q3f's flight (params_r100.yaml, inject_q3r_ab.jsonl: comms outage 600-690 s, switch-offs gimbal_11 at 900 s and
# gimbal_9 at 1500 s, packet loss 0.2 at 1050-1200 s, emergency region (-300, -300) at 1300 s) on the hand-in code
# 28a8ae8 (07 D263-D266). Waits for b100_28a8ae8_run.sh's "b100 (28a8ae8) end" line (q_flight.sh shuts the simulator
# down first), then 60 s.
#   docker exec -d meity_uav_challenge bash /workspace/test/q3h_wait.sh
L=/workspace/test/cdawn_runs/b100_28a8ae8_wait.log
W=/workspace/test/cdawn_runs/q3h_wait.log
echo "q3h wait $(date -u +%FT%TZ)" >> $W
while ! grep -qF "b100 (28a8ae8) end" $L; do sleep 30; done
echo "b100 (28a8ae8) end seen $(date -u +%FT%TZ)" >> $W
sleep 60
echo "q3h start $(date -u +%FT%TZ)" >> $W
CODE=/workspace/test/cdawn_q3h_28a8ae8 TEAM=hackatoons bash /workspace/test/q_flight.sh q3h params_r100.yaml \
    inject_q3r_ab.jsonl 11 14 0.6869 4200 20 1200 > /workspace/test/cdawn_runs/q3h_flight.log 2>&1
echo "q3h end $(date -u +%FT%TZ)" >> $W
