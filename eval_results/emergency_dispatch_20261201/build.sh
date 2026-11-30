#!/bin/bash
# Code tree for a twin batch, built as final_twin_91f_20261130/code was: git archive <commit> cdawn scenarios tools,
# forest_1km duration 2400 -> 3500, fence_watch.py in eval_results/geofence_20261130/.   bash build.sh <commit> <dir>
set -e
C=$1; D=$2; R=/Users/aryankalra/Desktop/iitb/cdawn_emdispatch
mkdir -p $D && git -C $R archive $C cdawn scenarios tools | tar -x -C $D
sed -i '' 's/duration_s: 2400/duration_s: 3500/' $D/scenarios/forest_1km.yaml
mkdir -p $D/eval_results/geofence_20261130 && git -C $R show $C:eval_results/geofence_20261130/fence_watch.py > $D/eval_results/geofence_20261130/fence_watch.py
git -C $R rev-parse $C > $D/COMMIT
