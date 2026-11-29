#!/bin/bash
# One twin dry run in the background on this worktree's code: run_one.sh <outdir> <tag> <args to fly_twin_combo.py ...>
here="$(cd "$(dirname "$0")" && pwd)"; root="${ROOT:-$(cd "$here/../.." && pwd)}"  # ROOT: fly another checkout (the base)
cd "$here" && source "$root/.venv/bin/activate"
out=$1; tag=$2; shift 2
mkdir -p "$out"
nohup python "$root/eval_results/flights_1km_20261127/fly_twin_combo.py" --root "$root" --out "$out" --tag "$tag" "$@" > "$out/$tag.out" 2>&1 &
echo "$tag $!"
