# Mission log in the organisers' schema (07 D229, 03 S70) — twin and fake fleet only

Code: branch `mission-log` cut from `main` `f239786`. macOS arm64, `.venv`. **No `uavsim` flight**: the next one must
check the log (docs/FLIGHTS_PENDING.md row L).

## Identity: the log changes nothing the swarm does (twin, 1 km)

`eval_results/km1000_20261123/fly.py`, scenario `uavsim_forest_1000`, fleet 24, varied take-offs, full 2400 s.
`before` = `f239786`; `after_off` = this branch, log off (the batch default); `after_on` = this branch with the twin's
mission log switched on (`identity/fly_mlog.py`). Records in `identity/<variant>/<flight>.json`.

| flight | metrics dict before = after_off = after_on | schedule flown, conveyor schedule | `events.jsonl` / `judge.jsonl` (provenance line dropped) |
|---|---|---|---|
| `conveyor_baseline_r50_s1` (4 of 10 sites, 0 hard-constraint events) | identical | identical | identical SHA (`5b1f8bf19bcf` / `4a1c21a0b959`) in all three |
| `conveyor_fail1_r100_s2` (7 of 10 sites, 0 hard-constraint events) | identical | identical | not compared: `after_off` and `after_on` started in the same second and shared a run folder; the metrics are computed from each run's own in-memory events |

## What the log holds on a full 1 km twin flight (`conveyor_baseline_r50_s1`, log on)

`twin_1km_sample/`: `check.txt` (`tools/mission_log_check.py`: OK), `mission_excerpt.jsonl` (49 of 117 666 records:
the two mission records, the 4 reports, the first 40 records and the first of each record type), `images/` (the
twin's drawn markers), `README.md` (the one written into every log, before the team name changed to Hackatoons). Full log 38 MB, 2.04 comms records per drone
per simulated second (telemetry 1 Hz, beacon summary 1 Hz, coverage, plans, reports, image chunks). In the twin the
`image` is the ArUco marker drawn from the manifest's dictionary (`image_source: twin_synthetic`); in `uavsim` it is
the camera frame the drone decoded the marker in, with an outlined copy.

## Tests

`tests/test_mission_log.py`: PNG writer, outline, strict JSON, the camera clock offset, a deliberately broken log;
the fake fleet (8 fake ArduCopters, a fake camera showing each drone one marker beyond 150 m from its pad): schema,
one report per GCS claim with its frame and outlined copy, relayed reports, comms types and volume, COMMAND_LONG by
name, setpoint summaries, sim time from the camera stamps; a 485 s twin flight with the log on and off: same events
and truth log, schema, synthetic images, relays.
