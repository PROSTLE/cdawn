#!/bin/sh
# Container entry point: console | tests | batch [args] | any other command (docs/05 W3.0).
set -e
verb="${1:-console}"
[ $# -gt 0 ] && shift
case "$verb" in
  console)
    exec python -m cdawn.server "$@" ;;
  tests)
    # the suite is tests/: with no path, pytest would also collect tools/*_test.py (measurement tools,
    # not tests), which need pymavlink, absent from this image (B03 step 3, 2026-11-17)
    [ $# -eq 0 ] && set -- tests
    exec python -m pytest -q -p no:cacheprovider "$@" ;;
  batch)
    # results and logs go to the mounted /out unless --out is given
    case " $* " in
      *" --out "*) exec python -m cdawn.eval.batch "$@" ;;
      *) exec python -m cdawn.eval.batch --out "/out/batch_$(date -u +%Y%m%dT%H%M%S)" "$@" ;;
    esac ;;
  *)
    exec "$verb" "$@" ;;
esac
