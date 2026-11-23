cd /Users/aryankalra/Desktop/iitb/cdawn_b06
export PYTHONPATH=$PWD
P=../cdawn/.venv/bin/python
for a in "none 0" "ber 1" "ber 1e-3" "loss 1" "loss 0.3" "r_comm 10" "r_comm 30" "r_comm 100" "r_safe 5" "r_safe 25" "r_safe 30" "r_safe 40" "t_max_battery_min 5" "t_max_battery_min 10" "t_max_battery_min 15"; do
  ( $P /private/tmp/claude-501/-Users-aryankalra-Desktop-iitb/25eaa72a-a2a1-4a08-8de8-a568a4470c4e/scratchpad/probe.py $a 1500 2>&1 | tail -1 > "/private/tmp/claude-501/-Users-aryankalra-Desktop-iitb/25eaa72a-a2a1-4a08-8de8-a568a4470c4e/scratchpad/out_${a// /_}.json" ) &
done
wait; echo ALL_DONE
