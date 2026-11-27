#!/bin/bash
# The 1 km queue (docs/FLIGHTS_PENDING.md, 07 D245): Q0 then Q2, one at a time, 60 s apart (07 D151).
L=/workspace/test/cdawn_runs
echo "q0 start $(date -u +%FT%TZ)"
TEAM=hackatoons bash /workspace/test/q_flight.sh q0 params_r40.yaml - - - - 600 20 1200 > $L/q0_flight.log 2>&1
echo "q0 end $(date -u +%FT%TZ)"
sleep 60
echo "q2 start $(date -u +%FT%TZ)"
TEAM=hackatoons bash /workspace/test/q_flight.sh q2 params_r50.yaml inject_q2_tmax.jsonl 14 18 0.5018 4200 20 600 > $L/q2_flight.log 2>&1
echo "q2 end $(date -u +%FT%TZ)"
echo CHAIN_DONE
