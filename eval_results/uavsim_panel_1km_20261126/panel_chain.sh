#!/bin/bash
# The panel flight's re-fly for the mid-mission click (the first flight's 900 s click was missed: VPN down), started
# 60 s after the first flight prints ALL_DONE (b14_chain.sh pattern; one flight at a time, 07 D151).
L=/workspace/test/cdawn_runs
until grep -q ALL_DONE $L/panel_flight.log; do sleep 30; done
sleep 60
echo "panel2 start $(date -u +%T)"
TEAM=hackatoons bash /workspace/test/panel_flight.sh panel2 b09_params_r50.yaml 14 18 0.5018 3700 > $L/panel2_flight.log 2>&1
echo "panel2 end $(date -u +%T)"
