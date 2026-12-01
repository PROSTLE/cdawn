# A drone switched off from our control panel, 1 km forest, `uavsim` (2026-11-25/27)

Two full `uavsim` flights of the B14 pivot line on the 1 km forest, each with one drone switched off mid-mission
**from our console's Switch off**, the command reaching the runner over its panel port (`--panel-port 8790`). There is
no `--inject` file: `inject_schedule` is `[]` in both runs, so the switch-off can only have come from the panel.

- **Code flown:** `c120f9e` (B14 merged into `main`, 07 D235). The runner and the GCS fly it unchanged.
- **Simulator:** the organisers' repository `1c84ba1` and their image of 2026-11-24
  (`sha256:d72f77cf9d841cfb351b0e49cce279803fde94f1bb1784b9334eef20e04d098f`), in their container.
- **Settings:** seed 1734979148 (flight A's layout, `../uavsim_b14_20261124/`), fleet 24, R_COMM 50, R_SAFE 20,
  T_MAX_BATTERY 20 min, `--duration 3700`, `--team hackatoons`.
- **Console:** our image `cdawn-twin:b03`
  (`sha256:26d23328ad9ca5d2622a402bb2a55b4ed4b062bd7f4d2b11e1af8b1658b5c5ec`), in its own container on the same
  machine, reading the runner's `events.jsonl` (`CDAWN_UAVSIM_RUN`) and sending commands to its panel port
  (`CDAWN_UAVSIM_PANEL=8790`).

The twin dry run chose the victim and the time (`fly_twin_panel.py`, `twin_panel_*.json`). Its pick was line entry 16:
slot 6 of 14, a search slot on the ray, at mission 900 s. That entry recovers by 07 D121 inside the mission and costs
one site. A gate or link drone cuts the whole line (entry 21: 7 sites, 4 inside 10 s).

## Flight 1: switch-off at mission 2729 s (clicked)

The 900 s click was missed: the VPN to the machine was down from about 01:00 to 07:30 UTC. On reconnecting, Switch off
was clicked by hand in the panel on `ardupilot_iris_gimbal_16`, which was on station, slot 3, search. A twin dry run at
2760 s had been done first (`twin_panel_t2760_e-1.json`). Screenshots, 800×600: `screens/1_before_T45m27.jpg`,
`2_click_row.jpg`, `3_after_T45m29.jpg`.

Started 2026-11-25 23:50:11 UTC (`panel_flight.sh panel …`), `ALL_DONE` 10:05:07 UTC; runner `t_start` 34.796 s.
Archive SHA-256 `94299e28055e21358cefedcbf8f08b38fd4a9f6a661868c665a4e6cf3e8860f3`. Evidence: `flight1/`.

## Flight 2: switch-off at mission 900 s (sent by script through the console)

Chained after flight 1 (`panel_chain.sh`), started 2026-11-26 10:06:25 UTC; `ALL_DONE` 20:32:28 UTC; runner `t_start`
33.795 s. Archive SHA-256 `a3139967982a621a3ff5924d4607d4b005c5428afc902d2ca8db75814f67a647`. Evidence: `flight2/`.

The VPN dropped often, so a person could not be sure to click at 900 s. **The Switch off was sent by a script through
the console** (`autoclick.sh`, `autoclick.py`), not clicked:

- The script runs in a detached container on the machine and needs no VPN.
- It connects to the console's websocket as the browser does and reads the same `state` messages the panel draws.
- At the first state with mission t ≥ 900 s where `ardupilot_iris_gimbal_15` was airborne, ok, radio on and on station
  within 1.5 of slot 6, it sent the message the Switch off button sends: `{"cmd": "fail_uav", "name": …}`.
- It never reads the runner's log. Its log is `flight2/autoclick.log`.

Flight 2's console ran a copy of `c120f9e` with only `web/app.js`, `web/scene/labels.js` and `web/scene/map2d.js` from
`main` `3fb3d48` (the label fix: display only). The runner did not use it.

Screenshots, 1920×1080, of the live `uavsim` console at mission T+29:44 (`screens/flight2/`, from `shoot.py`):
`f2_after_map_T2944.jpg` and `f2_after_3d_T2944.jpg`. They show gimbal_15 marked FAIL and landed out, the banner
"recovered in 591.8 s", and the log filtered to Disturbances with the switch-off entry. The planned shots at 885–975 s
were lost: the VPN dropped before 885 s, and the page reconnected to a twin console another session had started on the
same local port. Those frames showed the twin and were deleted. `shoot.py` now refuses a page that is not the `uavsim`
console.

### The chain (flight 2, runner `events.jsonl`)

| runner t (s) | event |
|---|---|
| 934.154 (mission 900.36) | `disturbance` uav_failure, mode switch_off, `ardupilot_iris_gimbal_15`, phase station, slot 6.0, search |
| 934.154 | `drone_lost_detected`, why switched_off, silence 0.2 s |
| 934.992 | `turn_handover` step 34 → `ardupilot_iris_gimbal_18` |
| 934.992 | `switch_off_route` entry 16, spot (−549.0, 50.0), t_land 998 |
| 1001.452 | `sortie_end` landed_out, spot error 0.02 m |
| 1001.654 | `conveyor_landed_out` (−549.0, 50.0) |

No spare was left to bridge (`bridge_none`), as in the twin. The console reports the 07 D121 recovery as 591.8 s; the
twin predicted 591.9 s.

## Results

| | Flight 1 (`uavsim`, off at 2729 s) | Flight 2 (`uavsim`, off at 900 s) | Twin, entry 16 off at 900 s | Flight A (`uavsim`, undisturbed) |
|---|---|---|---|---|
| Closest airborne pair (R_SAFE 20) | 24.93 m | 24.95 m | 25.0 m | 24.94 m |
| Longest sortie (T_MAX 1200 s) | 1161.6 s | 1161.6 s | 1174.6 s | 1161.5 s |
| Fence margin | 28.21 m | 28.18 m | 0 exits | 28.21 m |
| H4 (`uavsim_pad_check.py`, 1 m) | PASS: 18 on pads, 6 on planned spots | PASS: 19 on pads, 5 on planned spots | – | PASS: 19 + 5 |
| Runner errors; largest state gap | 0; 1.12 sim s | 0; 1.09 sim s | – | – |
| Sites reported | 7 | 7 | 7 | 8 |
| Inside 10 s | 5 | 5 | 5 | 6 |
| Route to the mast / connectivity | 82.7 % | 79.4 % | 0.7836 | 83.0 % |
| Victim landed on its spot | 0.06 m off | 0.02 m off | landed out 965.0 s | – |

**Both flights pass every hard-constraint check.** Flight 2 matches the twin's prediction for this switch-off: the same
7 sites, 5 inside 10 s, and recovery 591.8 s against 591.9 s.

The switch-off delays one report:

- Marker 1 was detected by gimbal_9 3.3 s after the switch-off.
- It reached the GCS 240 s later, by store-and-forward. Undisturbed (flight 1) it took 0.15 s.

Route to the mast drops 3.6 points against flight A.

Not done: a twin re-run with each flight's real `t_start` and click time. The twin rows use flight A's `t_start`.

**For B06:** the panel log says "search slot at 3 m" / "at 6 m", reading the slot index as metres.

## Commands

On the machine (organisers' container): `panel_flight.sh` (flight A's `b14_flight2.sh` with the code folder `cdawn_panel`
and `--panel-port 8790`), then `panel_chain.sh` for flight 2. The console with the auto-click, in our image:

```
docker run -d --name cdawn_autoclick --network host --entrypoint bash \
  -v <repo>:/workspace:ro -v <repo>/test/cdawn_autoclick:/out -w /workspace/test/cdawn_console_web \
  -e CONSOLE_CODE=/workspace/test/cdawn_console_web -e PYTHONPATH=/workspace/test/cdawn_console_web \
  -e CDAWN_UAVSIM_PANEL=8790 -e CDAWN_UAVSIM_FOREST=/workspace/uavsim/worlds/fragments \
  -e CDAWN_DESIGN_CACHE=/workspace/test/cdawn_runs/design_cache_b14 cdawn-twin:b03 /out/autoclick.sh
```

On the Mac (`source .venv/bin/activate`), for each archive:

```
python tools/uavsim_bag_check.py <archive> --r-safe 20 --t-max-s 1200 --r-comm 50 --gcs -615 0 10 --top 8
python eval_results/uavsim_b14_20261124/fence_margin.py <archive>
python eval_results/uavsim_b14_20261124/b14_checks.py flightN/events.jsonl.gz
```

Outputs: `bag_check_mac.txt`, `fence_margin.txt`, `checks.txt`. `pad_check.json`, `bag_check.json` and `tracks.png`
come from the flight script on the machine. The archives are kept outside the repository. The twin's raw logs
(`twin_logs_*`, 59 MB) are not committed; the `twin_panel_*.json` summaries are.

> **2026-12-02 (07 D273):** the console screenshots this file names were removed from the repository (an old design of the page); the logs and text records stay. To see one: `git show 42ac437:<its path>`.
