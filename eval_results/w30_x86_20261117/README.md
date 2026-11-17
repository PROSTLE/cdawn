# W3.0 follow-up — the twin image built and run on real x86-64 (2026-11-17)

Brief [B03](../../docs/briefs/B03_apron_and_fleet_scaling_in_uavsim.md) step 3, the R01 follow-up:
until now the twin's Docker image had been built only on the development Mac (arm64). Built and
run on the simulator machine (x86-64, Docker 29.6.0), Docker only, from this repository at
`4d1b8f1` plus B03's two fixes in this commit (`scripts/entrypoint.sh`,
`tests/test_uavsim_fleettest.py`). The image's `CDAWN_CODE_VERSION` label says `4d1b8f1`.

```bash
docker build --build-arg CDAWN_CODE_VERSION=4d1b8f1 -t cdawn-twin:b03 .
CDAWN_IMAGE=cdawn-twin:b03 scripts/run.sh tests
CDAWN_IMAGE=cdawn-twin:b03 scripts/run.sh batch --seeds 1 --profiles baseline
```

| Check | Result | File |
|---|---|---|
| `docker build` | **builds**: `linux/amd64`, 123 MB, image `sha256:26d23328…5c5ec` | `run2.log` |
| `run.sh tests` | **171 passed, 7 skipped, 4 failed** (all four in `tests/test_twin_calibration.py`, below) | `run2.log`, `tests_summary.txt` |
| `run.sh batch --seeds 1 --profiles baseline` | **runs**: 1 run on 22 workers in 30 s; completion 10 / 10, 0 collisions, 0 out-of-charge, 0 geofence exits, 0 sorties over `T_MAX_BATTERY`, minimum separation 17.87 m (19 violations: today's planner, as the calibrated twin's baseline batch also shows, `eval_results/w33cal_20261116/`) | `summary.md`, `runs.jsonl` |

**Two faults found by running the whole suite in the image:**

1. **The test command collected the measurement tools.** `run.sh tests` ran `pytest` in `/app` with
   no path, so it also imported `tools/*_test.py` (`uavsim_marker_test.py` since W1.x, and B03's
   `uavsim_apron_test.py`, `uavsim_scale_test.py`), which need `pymavlink`, absent from this image:
   4 collection errors, no test ran (`run1_collection_errors.log`). B03's new
   `tests/test_uavsim_fleettest.py` also lacked the `pymavlink` skip the other `uavsim` tests have.
   **Fixed:** with no arguments the entrypoint now runs `tests/` (as `python -m pytest -q` does on
   the Mac), and the new test skips without `pymavlink`.
2. **B02's calibration tests need evidence the image leaves out.** `tests/test_twin_calibration.py`
   reads `eval_results/` (for example `eval_results/uavsim_w12_20261116/link.jsonl`), which
   `.dockerignore` excludes on purpose: `FileNotFoundError` and empty pooled rows, 4 failures. **Not
   fixed here** (B02's file): it goes to B02 in STATUS (skip when the evidence is absent, or copy those
   few files into the image).

`runs.jsonl` holds no file paths at all; R01's absolute-path finding about provenance is B06's.
