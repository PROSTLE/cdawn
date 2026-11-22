#!/bin/bash
# Fly the jobs in jobs.txt ("<label> <seed> <mode> <profile>"), 3 at a time, each from the worktree of its label:
# $REPO_before (b12-merge 5ef249a), $REPO_after (the fix), $REPO_base (origin/main b03d590, no B12).
# Records go to records/<label>/<tag>.json; a record already there is not flown again.
# Usage (from the repository root): REPO_before=... REPO_after=... REPO_base=... bash <this dir>/run.sh
HERE="eval_results/b12_sparefix_20261123"
export REPO_before REPO_after REPO_base HERE
xargs -P 3 -L 1 bash -c 'label=$0; seed=$1; mode=$2; prof=$3; repo_var="REPO_$label"; repo="${!repo_var}";
  tag="D50_${prof//:/-}_s${seed}_${mode}"; out="$HERE/records/$label"; [ -f "$out/$tag.json" ] && exit 0;
  python "$HERE/fly_late.py" "$repo" D50 "$seed" "$out" "$mode" "$prof"' < "$HERE/jobs.txt"
