cd /Users/aryankalra/Desktop/iitb/cdawn_b06
export PYTHONPATH=$PWD
P=../cdawn/.venv/bin/python
for rc in 50 100; do for v in 22 23 24 25; do for sd in 1 2 3; do
  ( $P /private/tmp/claude-501/-Users-aryankalra-Desktop-iitb/25eaa72a-a2a1-4a08-8de8-a568a4470c4e/scratchpad/probe.py r_safe $v 1500 $rc $sd 2>&1 | tail -1 > "/private/tmp/claude-501/-Users-aryankalra-Desktop-iitb/25eaa72a-a2a1-4a08-8de8-a568a4470c4e/scratchpad/rs_${rc}_${v}_${sd}.json" ) &
done; done; wait; done; echo ALL_DONE
