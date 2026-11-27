#!/bin/bash
# 07 D247, twin only: one dry run of `cases.txt` line "<tag> <args>" on one tree: fly_pair.sh <before|after> <tag> <args...>
# before = origin/main 70b340c (worktree ../../../cdawn_turnhold_base), after = this branch (../..). Output <tree>/<tag>.out.
cd "$(dirname "$0")" && source ../../.venv/bin/activate
tree=$1; tag=$2; shift 2
if [ "$tree" = before ]; then root=../../../cdawn_turnhold_base; else root=../..; fi
mkdir -p "$tree"
CDAWN_DESIGN_CACHE="$(cd ../..; pwd)/runs/design_cache" python ../flights_1km_20261127/fly_twin_combo.py --root "$root" --out "$tree" --tag "$tag" "$@" > "$tree/$tag.out" 2>&1
