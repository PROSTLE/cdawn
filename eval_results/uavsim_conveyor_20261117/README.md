# B08 — the conveyor's first flight in the organisers' simulator (2026-11-17)

Brief [B08](../../docs/briefs/B08_first_conveyor_flight_in_uavsim.md), plan step W2.7, decision 07 D103.
**Not a result for the report until a reviewer has re-run the pose-level checks on the archive.**

**Flown:** commit `0a6c27f` (the runner hook) on the simulator machine (organisers' container, image digest
in docs/10 §2, Gazebo headless), 2026-11-17 03:32–04:51 UTC, nothing else running on the machine.
Scenario `b03_fleet8_headless.yaml` (the organisers' reference scenario with `name`, `fleet.count: 8`,
`gazebo.headless: true`, `backends.ardupilot.extra_out: []`); our scenario `uavsim_forest_500` with
`--policy-mode conveyor`; [`b08_params.yaml`](b08_params.yaml): `R_SAFE` 20, `R_COMM` 100,
`T_MAX_BATTERY` 10. Launches stop at mission time 1000 s; the run ends when every drone is home
(`all_home_after_launch_cutoff` at mission time 1529.8 s). Script: [`b08_flight.sh`](b08_flight.sh)
(up → `--schedule-only` start → flight → down → `uavsim review`, pad check, bag check), detached in the
container. Watchdog during the flight: [`b08_watch.py`](b08_watch.py) (runner telemetry, 1 Hz; it never
fired).

**Archive** (kept outside the repository, `../uavsim_runs/`): `cdawn_20261117T033206Z.tar.gz`,
SHA-256 `f828ba382b9c90ec281b6b41f28ec6a8d93011d1322d721c01f3c62381808cf6` (same on both machines).

| File | What |
|---|---|
| `twin_dry/` | Step 3: the twin's flight of this case re-flown on the Mac (`fly_small.py`, copied from `b02_review4_20261117/small_fleet/`): **identical** to the reference row `fleet8_r100_tmax10.json` |
| `b08_conveyor8_…_schedule.txt` | Step 3: the drone-free `--schedule-only` start on the machine: 5 slots (4 link, 1 search), period 86.0 s, fill period 69.86 s, take-off 19.0 s, roster of all 8 |
| `b08_manifest_20261117T033205Z.json` | The run's manifest (`/tmp/uavsim/rescue/manifest.json`, copied during the flight); needed to rebuild the schedule |
| `flight/events.jsonl.gz` | Our runner's event log (gzipped, as are the twin logs); `flight/tracks.png` (`uavsim review`), `pad_check.json`, `bag_check.json` (the bag check as it stood: it judged `--t-max-s` on a drone's total airborne time and so printed 5 false FAILs for drones that flew twice; fixed the same day, below) |
| `bag_check_b08.txt`, `.json` | `python tools/uavsim_bag_check.py <archive> --r-safe 20 --t-max-s 600 --r-comm 100 --gcs -365 0 10 --layers 20,45 --top 8` (the mast antenna: manifest GCS pose + `comms.gcs_antenna_m`) |
| `conveyor_check.txt`, `.json` | `python tools/uavsim_conveyor_check.py <archive> flight/events.jsonl.gz --manifest b08_manifest_….json --params b08_params.yaml` |
| `gate_encounter.txt` | The closest encounter traced every 0.5 s against the schedule, and every entrant's waiting-point overshoot |

## The table (brief B08 "What to measure")

Twin values: the reference flight (`b02_review4_20261117/small_fleet/fleet8_r100_tmax10.json`) and
`recompute.py` on the re-flown twin log (`CDAWN_PARAMS=b08_params.yaml`, so the schedule is the 10 min one).
The twin samples its 1 s state log; `uavsim` figures come from the judges' 10 Hz pose log (2 Hz for tracking).

| Quantity | Twin | `uavsim` (this flight) |
|---|---|---|
| Closest airborne pair, where | 25.02 m, between layers (one drone home on 45 m over one on station at 20 m) | **23.56 m** at mission 643.1 s, **at the gate**: drone 0 waiting to enter (turn 9) against drone 7 in slot 1. Next: 25.05 m between layers (home over station), then 25.23, 25.49 m at the gate. **None below `R_SAFE` 20** |
| Longest sortie; sorties over 600 s | 565.4 s; 0 (19 sorties in 1500 s) | **553.25 s; 0** (13 sorties, judges' airborne definition; 480.5–553.3 s) |
| Distance from the scheduled point, median / 95 % / max (m) | station 0.65 / 3.85 / 27.03; take-off 1.39 / 3.76 / 6.46; wait 0.00 / 0.39 / 2.67; enter 0.89 / 1.92 / 2.11; climb 1.54 / 8.13 / 13.14; home 0.01 / 2.11 / 2.61; descend 1.02 / 1.02 / 1.28 | station 0.14 / 5.61 / 31.09; **take-off 13.32 / 20.77 / 53.3**; wait 0.01 / 2.10 / 48.7 (the first take-off); enter 0.20 / 0.93 / 1.75; climb 1.51 / 7.25 / 20.57; home 0.02 / 1.68 / 7.32; descend 0.34 / 0.40 / 1.03 |
| Worst at a turn of the sweep | up to 29 m (14 slots, the brief); 27.03 m station worst here | 721 turn samples: median 0.36, 95 % 15.34, **max 24.78 m**; station worst 31.09 m (drone 7, mission 854.7 s, at a turn) |
| Lag behind the schedule (along-track error ÷ scheduled speed) | about 0.5 s planned | station mean 0.28 s (median 0.05, 95 % 2.25, max 5.01); slide mean 0.23 s (median 0.03, 95 % 1.35, max 8.16) |
| Over the pad → disarm | 45 s budget; B03 scripted 34.25–37.0 s | **scheduled descent start → disarm 27.36 s median, max 27.86 s** (13 landings); descent start → on the ground 23.04–23.31 s; on the ground 0.08–0.35 s **before** the planned touchdown. The drones reach the pad on the return layer 46.7–59.4 s before their descent start and wait there, as the schedule says (arrival → disarm 74.1–86.8 s) |
| Take-off command → at the waiting point | `takeoff_s` 19.0 s from the turn | turn → arming 0.08–0.22 s late; **arming → in velocity control (`pilot_air`, 5 m) 7.0–9.0 s, 15.1 s the first time**; take-off command → within 2 m of the waiting point 14.8–20.8 s; at the waiting point 2.75 s early to 4.37 s late against the step time |
| Height held on each layer (level samples) | not modelled | 20 m: median 20.01, 5–95 % 19.97–20.02, min 17.82, max 21.30 m. 45 m: median 45.01, 45.00–45.10, min 44.85, max 47.34 m |
| Share of airborne time with a route to the mast at `R_COMM` 100 | 99.7 % (launches through 1500 s) | **94.3 %** from poses (94.4 % in our runner's network log). By time (runner log): 100 % to 564 s, **99.7 % from 564 to 1000 s** (the launch cut-off), 100 % to 1100 s, **69.7 % after 1100 s**: the chain unwinds from the mast end once launches stop |
| Real-time factor | 0.67 expected (all 8 airborne) | **0.34** (1530 mission s in 76.5 wall min; 2–3 drones on their pads most of the time) |
| Every drone on its pad at the end | home 1 of 8 (the twin run has no end) | **8 of 8 on their own pads, 0.00–0.02 m** (`uavsim review`, pad check) |

Also: the runner's clock is the latest SITL time over the eight links; the drones' clocks differ by
0.20 s (median) to 0.24 s (max) over the flight; the pose log runs 0.12 s behind the runner's clock
(median fit 0.07 m). 13 turns flown, 0 missed, 0 early exits, 7 withheld after the cut-off, no runner
error. 5 `drone_lost_detected` alarms at 1210.8–1352.8 s, all recovered: false (the chain unwinding).
3 markers found (twin: 2).

## The closest encounter (`gate_encounter.txt`)

Drone 0's turn 9: the clock gave take-off at mission 623.45 s; it armed at 623.56 s, but ArduCopter's
arming, `NAV_TAKEOFF` and the 5 m hand-off put it under velocity control only at 632.56 s (9.0 s), so it
climbed 17.5 m behind its scheduled point and chased it at full speed. It reached the waiting point
1.3 s before the step and **overshot it by up to 7.5 m towards the line**. The waiting point is
**26.0 m** from slot 1 by design; drone 7 sat in slot 1. The pair closed to 23.56 m; the safety layer
pushed drone 7 up to 10.3 m off its slot. Every other entrant stayed within 3.1 m of the waiting point
(the first sortie overshot 6.8 m with no drone in slot 1).
