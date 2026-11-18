#!/bin/bash
# B05 side step, two flights at once (07 D134), retried 2026-11-19 beside the B04 check flight (affc43e, 19 drones,
# R_COMM 50, seed 911854670) in container meity_uav_challenge (host network).
# This runs in container meity_par2: fresh from the saved image cdawn/meity-uav-challenge:w1-20261116, bridge network,
# --init, its own copy of the organisers' repo (~/pushpak/meity_par, d42d39e) at /workspace, the main flight's run
# folder read-only at /main_runs, and Gazebo / ROS 2 kept inside the container: GZ_PARTITION=cdawnpar, GZ_IP=127.0.0.1,
# ROS_DOMAIN_ID=37, ROS_LOCALHOST_ONLY=1. On 2026-11-17 neither container set these, so the host-network container's
# discovery multicast reached the bridge network and the two simulations (same world and topic names) could hear each
# other: the suspected cause of the freeze at 3.9 s.
# Order (B05): 1 drone, 4 drones, then the real case (19 drones, R_COMM 50, battery 20 min, R_SAFE 20, a second fresh
# layout, seed 2014416983). Each step runs only if the one before passed: the runner exits 0, a drone took off, no
# LinkStalled and no lockstep warning (Drained n packets / Duplicate input frame) in any tmux pane. par_watch.py
# touches /workspace/test/par_stop if the main flight slows by more than 10 %; this script then stops its runner.
export GZ_PARTITION=cdawnpar GZ_IP=127.0.0.1 ROS_DOMAIN_ID=37 ROS_LOCALHOST_ONLY=1
source /opt/ros/humble/setup.bash
export PYTHONPATH=/workspace/test/cdawn_deps:$PYTHONPATH
CODE=/workspace/test/cdawn_affc43e
T=/workspace/test
date -u +%FT%TZ > $T/par_chain.started
echo "chain start $(date -u +%T) code $(cat $CODE/COMMIT)"; env | grep -E "^(GZ_|ROS_DOMAIN|ROS_LOCAL)" | sort

lockstep_scan() {   # append every lockstep warning now in any pane of the uavsim tmux session
  for p in $(tmux list-panes -a -F '#{session_name}:#{window_index}.#{pane_index}' 2>/dev/null); do
    tmux capture-pane -p -S - -t "$p" 2>/dev/null | grep -E "Drained|Duplicate input frame" | sed "s|^|$p |"
  done >> $1.lockstep_raw
}

fly() {   # fly NAME SCEN MODE DURATION PARAMS SEED [SLOTCHECK]
  local NAME=$1 SCEN=$2 MODE=$3 DUR=$4 PAR=$5 SEED=$6 STAMP OUT RPID RX
  STAMP=$(date -u +%Y%m%dT%H%M%SZ); OUT=$T/cdawn_runs/par2_${NAME}_$STAMP
  echo "== $NAME OUT=$OUT start $(date -u +%T)"
  cd /workspace/uavsim
  timeout 1500 ./bin/uavsim up ../test/scenarios/$SCEN --team cdawnpar ${SEED:+--seed $SEED} 2>&1 | grep -E "run log|rror|Traceback|seed"
  echo "up done $(date -u +%T)"
  cp /tmp/uavsim/rescue/manifest.json ${OUT}_manifest.json
  cd $CODE
  if [ "$MODE" = conveyor ]; then
    timeout 900 python3 -W ignore -m cdawn.backends.uavsim.runner --out ${OUT}_schedule --params $PAR \
        --policy-mode conveyor --schedule-only > ${OUT}_schedule.txt 2>&1
    if ! (grep -q "\"n_slots\": 15" ${OUT}_schedule.txt && grep -q "\"fleet_needed\": 19" ${OUT}_schedule.txt \
          && grep -q "\"split\": true" ${OUT}_schedule.txt); then
      echo "SCHEDULE CHECK FAILED: no flight"; RX=99
    fi
  fi
  if [ -z "$RX" ]; then
    python3 -W ignore -m cdawn.backends.uavsim.runner --out $OUT ${PAR:+--params $PAR} \
        --policy-mode $MODE --duration $DUR > ${OUT}_runner.log 2>&1 &
    RPID=$!; local n=0
    while kill -0 $RPID 2>/dev/null; do
      sleep 20; n=$((n+1))
      [ $((n % 6)) -eq 0 ] && lockstep_scan $OUT
      if [ -f $T/par_stop ]; then echo "par_stop seen $(date -u +%T): $(cat $T/par_stop)"; kill -INT $RPID; fi
    done
    wait $RPID; RX=$?
    lockstep_scan $OUT
  fi
  echo "runner exit=$RX $(date -u +%T)"; tail -3 ${OUT}_runner.log 2>/dev/null | cut -c1-400
  cd /workspace/uavsim
  RUN=$(ls -dt uavsim_runs/cdawnpar_* | grep -v tar.gz | head -1)
  timeout 600 ./bin/uavsim down ../test/scenarios/$SCEN 2>&1 | grep -E "hand in|sha256"
  pkill -f mavproxy.py; pkill ruby; true
  ./bin/uavsim review $RUN.tar.gz -o ${OUT}/tracks.png 2>&1 | grep -E "sim time|wall clock|layout seed"
  sort -u ${OUT}.lockstep_raw 2>/dev/null > ${OUT}.lockstep; local LS=$(wc -l < ${OUT}.lockstep 2>/dev/null || echo 0)
  local AIR=$(grep -c '"pilot_air"' $OUT/events.jsonl 2>/dev/null); local STALL=$(grep -c LinkStalled ${OUT}_runner.log 2>/dev/null)
  echo "check $NAME: runner_exit=$RX took_off=$AIR lockstep_lines=$LS linkstalled=$STALL"
  if [ "$MODE" = conveyor ]; then
    cd $CODE
    python3 tools/uavsim_pad_check.py /workspace/uavsim/$RUN.tar.gz --json $OUT/pad_check.json 2>&1 | grep -v INFO
    python3 tools/uavsim_bag_check.py /workspace/uavsim/$RUN.tar.gz --r-safe 20 --t-max-s 1200 --json $OUT/bag_check.json
    echo "bag_check exit=$?"
  fi
  sha256sum /workspace/uavsim/$RUN.tar.gz; echo "ARCHIVE=/workspace/uavsim/$RUN.tar.gz"
  [ "$RX" -eq 0 ] && [ "${AIR:-0}" -gt 0 ] && [ "$LS" -eq 0 ] && [ "${STALL:-0}" -eq 0 ] && [ ! -f $T/par_stop ]
}

fly one w1_one_drone_headless.yaml frontier 240 "" "" \
 && fly four b03_fleet4_headless.yaml frontier 240 "" "" \
 && fly real19 b10_fleet19_headless.yaml conveyor 3600 $T/scenarios/b09_params_r50.yaml 2014416983
echo "chain result=$? end $(date -u +%T)"
date -u +%FT%TZ > $T/par_chain.ended
echo ALL_DONE
