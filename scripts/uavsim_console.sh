#!/bin/bash
# Our control panel (console) on a `uavsim` flight started by scripts/run_uavsim.sh (docs/RUN_IN_UAVSIM.md).
#
#   scripts/uavsim_console.sh <run folder> [panel port]        # then open http://localhost:${CDAWN_PORT:-8765}
#
# Runs our own image (`docker build -t cdawn .` once) on the host network beside their container. The console reads
# the runner's events.jsonl (CDAWN_UAVSIM_RUN) and sends commands to the runner's panel port (CDAWN_UAVSIM_PANEL,
# 127.0.0.1, default 8790, as run_uavsim.sh's --panel-port); their checkout is mounted read-only for their trees'
# drawing (CDAWN_UAVSIM_FOREST). Start it once the flight log shows "flight:": it falls back to the twin if no runner
# answers on the port. It listens on every interface with no login: use it on a trusted network only.
set -euo pipefail
[ $# -ge 1 ] && [ "$1" != -h ] && [ "$1" != --help ] || { sed -n 2,11p "$0"; exit 0; }
rundir=$(cd "$1" && pwd)
port=${2:-8790}
their=$(cd "$rundir/../../.." && pwd)                 # <their repo>/test/cdawn_runs/<name>
[ -x "$their/uavsim/bin/uavsim" ] || { echo "not a run folder under <their repo>/test/cdawn_runs/: $rundir" >&2; exit 1; }
name=$(basename "$rundir")
exec docker run --rm --network host -v "$their:/workspace:ro" \
  -e CDAWN_UAVSIM_RUN="/workspace/test/cdawn_runs/$name/runner" -e CDAWN_UAVSIM_PANEL="$port" \
  -e CDAWN_UAVSIM_FOREST=/workspace/uavsim/worlds/fragments -e CDAWN_PORT="${CDAWN_PORT:-8765}" \
  "${CDAWN_IMAGE:-cdawn}" console
