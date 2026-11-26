#!/bin/zsh
# W9.2 queue: every line of jobs.txt is one fly_w92.py flight, 6 at once (xargs -L 1 keeps the quoted JSON whole).
# Records to records/, logs to runs/w92/ (gitignored).
cd "${0:A:h}" && source ../../.venv/bin/activate
mkdir -p records ../../runs/w92
xargs -P 6 -L 1 python fly_w92.py --root ../.. --out records < jobs.txt >> ../../runs/w92/queue.log 2>&1
echo QUEUE DONE >> ../../runs/w92/queue.log
