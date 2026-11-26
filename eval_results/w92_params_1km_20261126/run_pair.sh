#!/bin/zsh
# Paired check of the F1 fix (07 D236): every line of jobs_pair.txt is one fly_w92.py flight on the 0f7bbf6 or 8be7946
# worktree, 6 at once. Records to records_pair/<commit>/, logs to each worktree's runs/w92/ (gitignored).
cd "${0:A:h}" && source ../../.venv/bin/activate
mkdir -p records_pair/0f7bbf6 records_pair/8be7946
xargs -P 6 -L 1 python fly_w92.py < jobs_pair.txt >> ../../runs/w92/pair_queue.log 2>&1
echo QUEUE DONE >> ../../runs/w92/pair_queue.log
