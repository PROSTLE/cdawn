#!/bin/sh
# Run the C-DAWN image (docs/05 W3.0). Usage:
#
#   scripts/run.sh console                 # console at http://localhost:${CDAWN_PORT:-8765}
#   scripts/run.sh tests                   # the test suite inside the container
#   scripts/run.sh batch --seeds 1 --profiles baseline     # results in ./out/batch_<utc stamp>/
#
# Environment:
#   CDAWN_IMAGE   image tag (default cdawn)
#   CDAWN_PORT    host port for the console (default 8765)
#   CDAWN_OUT     host folder for batch results and logs (default ./out)
#   CDAWN_PARAMS  host path of an evaluator params.yaml (R_SAFE, R_COMM, T_MAX_BATTERY); mounted
#                 read-only and used instead of scenarios/params.yaml (docs/04 §2)
set -eu
verb="${1:-console}"
[ $# -gt 0 ] && shift
image="${CDAWN_IMAGE:-cdawn}"
out="${CDAWN_OUT:-$PWD/out}"
mkdir -p "$out"
out="$(cd "$out" && pwd)"
set -- "$verb" "$@"
args="--rm --user $(id -u):$(id -g) -v $out:/out"
if [ -n "${CDAWN_PARAMS:-}" ]; then
  p="$(cd "$(dirname "$CDAWN_PARAMS")" && pwd)/$(basename "$CDAWN_PARAMS")"
  args="$args -v $p:/params/params.yaml:ro -e CDAWN_PARAMS=/params/params.yaml"
fi
case "$verb" in
  console)
    mkdir -p "$out/runs"
    # console session logs land in the mounted folder too
    tty=""
    [ -t 0 ] && [ -t 1 ] && tty="-it"
    exec docker run $args $tty -p "${CDAWN_PORT:-8765}:8765" -v "$out/runs:/app/runs" "$image" "$@" ;;
  *)
    exec docker run $args "$image" "$@" ;;
esac
