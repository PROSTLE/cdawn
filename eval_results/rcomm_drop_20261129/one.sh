#!/bin/zsh
# One twin flight: one.sh <side: branch|base> <kind: w92|combo> <args...>. Run from this folder; venv inside (twin only).
cd "${0:A:h}" && source ../../.venv/bin/activate
side=$1; kind=$2; shift 2
if [[ $side == branch ]]; then root=../..; else root=../../../cdawn_rcommdrop_base; fi
if [[ $kind == w92 ]]; then
  python ../w92_params_1km_20261126/fly_w92.py --root $root --out records/w92_$side "$@"
else
  python ../flights_1km_20261127/fly_twin_combo.py --root $root --out logs/combo_$side "$@"
fi
