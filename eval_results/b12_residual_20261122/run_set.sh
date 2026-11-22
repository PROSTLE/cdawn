#!/bin/bash
# Fly a B12 set: jobs "<repo> <case> <seed> <mode> <profile>" from stdin, N at a time, into <out>.
# Usage: run_set.sh <out> <N> < jobs.txt      (repo-relative paths; the .venv of the B12 worktree)
OUT=$1; N=${2:-8}
HERE="$(cd "$(dirname "$0")" && pwd)"
xargs -P "$N" -L 1 bash -c 'repo=$0; case=$1; seed=$2; mode=$3; prof=$4;
  tag="${case}_${prof}_s${seed}_${mode}"; [ -f "'"$OUT"'/$tag.json" ] && exit 0;
  python "'"$HERE"'/fly_b12.py" "$repo" "$case" "$seed" "'"$OUT"'" "$mode" "$prof"'
