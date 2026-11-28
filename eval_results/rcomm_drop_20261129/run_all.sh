#!/bin/zsh
# Every line of jobs.txt on the branch and on main (base), 7 at a time; one log per flight in logs/.
cd "${0:A:h}" && source ../../.venv/bin/activate
mkdir -p logs records
python - <<'PY'
import shlex, subprocess, concurrent.futures as cf, pathlib
jobs = []
for line in pathlib.Path("jobs.txt").read_text().splitlines():
    if not line.strip(): continue
    kind, *rest = shlex.split(line.replace('[{', "'[{").replace('}]', "}]'"))
    for side in ("branch", "base"):
        tag = "_".join([side, kind] + [r for r in rest if not r.startswith("[")]).replace("/", "_").replace(".", "")[-120:]
        jobs.append((side, kind, rest, tag))
def run(j):
    side, kind, rest, tag = j
    with open(f"logs/{tag}.out", "w") as f:
        return subprocess.call(["./one.sh", side, kind, *rest], stdout=f, stderr=subprocess.STDOUT)
with cf.ThreadPoolExecutor(7) as ex:
    for j, rc in zip(jobs, ex.map(run, jobs)):
        print(j[3], rc, flush=True)
PY
echo ALL_DONE
