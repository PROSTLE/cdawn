#!/bin/bash
# Flight A (R_COMM 50) then flight B (R_COMM 100) on one campus visit, one at a time (07 D151); pattern of fq34_chain.sh.
# Expected schedules from the twin mirror on the Mac (code 5439ba7): A 14 slots, fleet 18, covered 0.5018; B 11 slots,
# fleet 14, covered 0.6869.
T=/workspace/test
L=$T/cdawn_runs
echo "chain start $(date -u +%T)"
bash $T/b14_flight.sh a b09_params_r50.yaml 14 18 0.5018 3700 > $L/b14a_flight.log 2>&1
echo "A returned $(date -u +%T)"
if ! grep -q '^ALL_DONE' $L/b14a_flight.log; then echo "A printed no ALL_DONE: B not started"; exit 1; fi
sleep 60
# live processes only: the container keeps hundreds of old zombies (state Z)
live() { ps -eo stat=,pid=,args= | awk '$1 !~ /^Z/' | grep -E 'gz sim|arducopter|cdawn.backends.uavsim.runner|mavproxy.py|b14_flight.sh' | grep -v grep | awk '{print $2}' ; }
n=0
while [ -n "$(live)" ]; do
  if [ $n -ge 60 ]; then echo "still live after 30 min: B not started"; exit 1; fi
  echo "waiting, live: $(live | tr '\n' ' ') $(date -u +%T)"; sleep 30; n=$((n+1))
done
echo "B start $(date -u +%T)"
bash $T/b14_flight.sh b b09_params.yaml 11 14 0.6869 3700 > $L/b14b_flight.log 2>&1
echo "B returned $(date -u +%T)"
echo CHAIN_DONE
