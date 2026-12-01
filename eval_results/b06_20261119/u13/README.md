# B06 step 2 (U13 + U14): one console for both simulators, twin gate (2026-11-19)

No `uavsim` here: B05's **fake fleet** (the real `cdawn/backends/uavsim/runner.py` and `inject.py` on fake ArduCopters,
`tests/test_uavsim_conveyor_hook.py`, 8 drones, `R_COMM` 100, `T_MAX_BATTERY` 10 min, conveyor), flown live at twice
real time by `fake_live.py`. The `uavsim` gate is the proof flight booked with B05 (B06 Progress).

- `tests/test_server_uavsim.py` (24): every drone the runner logs is shown with its logged position, state and battery;
  mission time from the runner's `t_start`; a Switch off sent over the console's WebSocket reaches the runner's
  `/command` and is applied once; the controls the runner does not take answer "twin-only"; the runner is used only
  when its panel port answers; roles from the log equal the twin's `role_of`.
- From source (macOS arm64, `.venv`): console on `CDAWN_UAVSIM_RUN` / `CDAWN_UAVSIM_PANEL`; a row Switch off of `d0`
  from the browser applied by the runner at mission time 52.4 s. `lag_probe.py` over 90 s with a second client joining
  at 45 s: `lag_fake_fleet.txt`.
- From the Docker image: `cdawn:b06` plus pymavlink in a throwaway test image (`FROM cdawn:b06`, `pip install
  pymavlink==2.4.50`, not committed: the fake fleet needs it, the console does not), fake runner and console in one
  container. "Switch off a link relay" from the browser → the console picked `d0` from the logged roles → applied
  (`docker_disturbance.txt`, `docker_uavsim_fake_fleet.jpg`); lag over 60 s `lag_fake_fleet_docker.txt`. Every page
  request went to 127.0.0.1.

Lag is an upper bound: a record read now was not in the file at the console's previous read (`prev_poll`), so runner
write → delivered ≤ receive time − `prev_poll`, on one machine's clock.

> **2026-12-02 (07 D273):** the console screenshots this file names were removed from the repository (an old design of the page); the logs and text records stay. To see one: `git show 42ac437:<its path>`.
