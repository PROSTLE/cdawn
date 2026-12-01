#!/bin/bash
# After the kept-log flights (rec_logs/, logs in extra/logs/<tag>/<run>/): run tools/mission_log_check.py on each log,
# write the sha256 of every log file, make the §10 plots (extra/plot_timeseries.py, unchanged) and the excerpt of the
# combined flight's mission log (every mission and report record, the first 3 records of each comms type, every
# switch_route record, plus the log's README.md and images/). Twin only.   bash postlogs.sh
cd "$(dirname "$0")"; W=$PWD
source /Users/aryankalra/Desktop/iitb/cdawn_q4fly/.venv/bin/activate
PY3=/Library/Frameworks/Python.framework/Versions/3.13/bin/python3          # matplotlib
mkdir -p post/mission_log_check post/plots post/mission_log_excerpt
for d in extra/logs/*/; do
  tag=$(basename $d); run=$(ls -d $d*/ | head -1)
  python code/tools/mission_log_check.py $run > post/mission_log_check/$tag.txt 2>&1; echo "$tag check exit $?"
  $PY3 extra/plot_timeseries.py rec_logs/$tag.json $run post/plots
done
(cd extra/logs && find . -type f | sort | xargs shasum -a 256) > post/logs_sha256.txt
run=$(ls -d extra/logs/conveyor_combined_r100_s1_logs/*/ | head -1)
cp $run/mission_log/README.md post/mission_log_excerpt/; rm -rf post/mission_log_excerpt/images; cp -R $run/mission_log/images post/mission_log_excerpt/
python - "$run/mission_log/mission.jsonl" > post/mission_log_excerpt/mission_excerpt.jsonl <<'EOF'
import json, sys
from collections import Counter
seen = Counter()
for line in open(sys.argv[1], encoding="utf-8"):
    r = json.loads(line)
    k = r.get("kind")
    if k in ("mission", "report"):
        print(line, end="")
    elif k == "comms":
        t = r.get("type")
        if t == "switch_route" or seen[t] < 3:
            print(line, end="")
        seen[t] += 1
EOF
wc -l post/mission_log_excerpt/mission_excerpt.jsonl; du -sh extra/logs
