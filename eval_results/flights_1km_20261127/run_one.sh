#!/bin/bash
# One twin dry run in the background: run_one.sh <tag> <args to fly_twin_combo.py ...>; output <tag>.out, PID printed.
cd "$(dirname "$0")" && source ../../.venv/bin/activate
tag=$1; shift
nohup python fly_twin_combo.py --root ../.. --out twin --tag "$tag" "$@" > "$tag.out" 2>&1 &
echo "$tag $!"
