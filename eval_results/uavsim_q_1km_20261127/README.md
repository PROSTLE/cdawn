# The 1 km queue in `uavsim` (07 D245): Q0 flown, Q2 flying (2026-11-27)

Rows of [`docs/FLIGHTS_PENDING.md`](../../docs/FLIGHTS_PENDING.md). Chain `q_chain.sh` on the simulator machine (Q0, then Q2
60 s after it), started detached in the organisers' container at 2026-11-27 02:17:53 UTC on `main` `352382e`, script
`../flights_1km_20261127/q_flight.sh`, the organisers' image of 2026-11-24, `b14_fleet24_1km_headless.yaml`, fleet 24,
`--seed 1734979148`, team `hackatoons`. Archives are kept outside the repository (`../uavsim_runs/`).

## Q0: R_COMM 40, no line (07 D238) — flown, passes its checks except the mission log check

`params_r40.yaml` (R_COMM 40, R_SAFE 20, T_MAX 20 min). Script 02:17:53 → `ALL_DONE` 02:27:03 UTC (9 min 10 s wall).

| Check | `uavsim` | File |
|---|---|---|
| runner ends cleanly with the console's flag | `mission_not_possible` at 0.0 s: "no conveyor line fits at R_COMM 40 m (no relay spacing from 0.8 to 0.95 x R_COMM flies; at 0.95: two drones come within 17.6 m, below R_SAFE + buffer)", the twin's sentence (`../w92_params_1km_20261126/` step 2); `mission_end` why `mission_not_possible`; runner exit 0; no traceback | `events.jsonl`, `q0_flight.log` |
| 0 take-offs | 0 `pilot_takeoff`; every drone airborne 0.0 s in 0 sorties (`uavsim_bag_check.py`, exit 0, no airborne pair) | `bag_check.json` |
| every drone on its pad | 24 of 24 `ON PAD`, offset 0.00 m (`uavsim_pad_check.py --events`, pass) | `pad_check.json` |
| mission log (row L) | **`mission_log_check.py` exit 1, 3 problems**: the log holds one `mission` record (`abort`, note `mission_not_possible`, sim time 0.0) and no `start`; the checker wants a start record first and both a start and an end | `mission_log/mission.jsonl` |

Archive `hackatoons_20261127T021753Z.tar.gz`, SHA-256 `0088e6092b27464bd220411b10cbb8b856345fb705b2f8ebbf525286d113e41a`
(the same on the machine and on the Mac).

**Open (mission log):** on a refused start either the writer should also log a `start` record before its `abort`, or the
checker should accept an `abort`-only log; which one the organisers' `LOGGING.md` (03 S71) asks for is not checked here.

## Q2: live T_MAX drop — flying

Started 02:28:03 UTC; `uavsim up` done 02:31:18; schedule check passed 02:39:12 (`n_slots` 14, `fleet_needed` 18,
`covered_fraction` 0.5018, as the twin); runner `t_start` 50.846 s; first line drone airborne at mission 59 s; the mission
log is written live and opens with its `start` record (`clock` `ardupilot_time_boot_ms`; row L expected
`camera_header_stamp`: to check against `LOGGING.md` after the flight). Expected `ALL_DONE` about 12:40–13:20 UTC
(estimate from 10 h 17 min to 10 h 52 min).
