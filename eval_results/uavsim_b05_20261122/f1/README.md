# F1 in `uavsim` on `f6d5fe4`: fault recovery (07 D204, D205), 2026-11-22

The `uavsim` proof flight owed by the fault-recovery review (`../../fault_recovery_20261122/README.md`, `## Step 4` and
`## Review` F1; row 1 of `docs/FLIGHTS_PENDING.md`). Two drones switched off on their pads:
- at mission 500 s, the drone whose turn takes off next (step 18, take-off 539.3 s): 07 D204 hands its turns to the spare;
- at mission 900 s, likewise (step 24, take-off 956.1 s), while the spare is out on step 18: 07 D205 skips the turn and
  the line holds one slot nearer the mast.

Case: B05's switch-off case. Fleet 20, `R_COMM` 50, `R_SAFE` 20, `T_MAX_BATTERY` 20 min, `--seed 1734979148`, conveyor,
full mission. Baseline in the same world: B05's undisturbed flight on `9907dca`, route to the mast 93.3 %
(`../../uavsim_b05_20261119/`).

Container `meity_uav_challenge`, code folder `test/cdawn_f1` (the `f6d5fe4` tree, `COMMIT` file `f6d5fe4`). Script
[`f1_flight.sh`](f1_flight.sh): `../../uavsim_b05_20261121/flight1/b05flight1.sh` with only `CODE`, `OUT`, `--inject`
and a first comment line changed. Its schedule check passed: 15 slots, `fleet_needed` 19, split chain. Inject file
[`inject_f1.jsonl`](inject_f1.jsonl): `fail_uav` `ardupilot_iris_gimbal_17` at 500.0 s and `ardupilot_iris_gimbal_4`
at 900.0 s.

**Timing and archive:**
- Started 13:30:38 UTC on 2026-11-22; simulator up 13:32:24; schedule check 13:33:47; runner exit 19:59:09; `ALL_DONE`
  20:18:49 UTC. **6 h 48 min wall.**
- The runner ended on the schedule's own end (`all_home_after_line_end`, runner time 3060.6 s).
- Archive `uavsim_runs/cdawn_20261122T133038Z.tar.gz`, kept outside the repository.
- **SHA-256 `a02ffa1e28c7411393fff6f684ef6ad6709e30ac7ad3b37bc6e47e3306f263db`**, the same on the machine and on the Mac.

Times below are **mission** time (= runner time − 21.366 s, the runner's `t_start`) unless marked.

## How the drone names were chosen

The schedule's roster is the first `fleet_needed` sysids in order (`Schedule.build`, unchanged from Flight 1's
`2329628` to `f6d5fe4`), and step j belongs to roster[(j − 1) mod 19]. Step 18 → sysid 18, step 24 → sysid 5. The
manifest maps sysid to name (`gimbal_<n>` has sysid n + 1). Result: step 18 → `ardupilot_iris_gimbal_17`, step 24 →
`ardupilot_iris_gimbal_4`.
- Flight 1's schedule (same seed) lists the same: step 18 `gimbal_17` take-off 539.28 s, step 24 `gimbal_4` 956.11 s.
- This run's own schedule (`flight_f6d5fe4/f1flight_20261122T133038Z_schedule.txt`) lists the same, checked after the
  schedule check and before 500 s.
- The twin dry run's victims are the drones owning the same turns: `uav_17` (sysid 18) and `uav_4` (sysid 5).

## Files

- [`fly_twin_f1.py`](fly_twin_f1.py) → [`twin_f1.json`](twin_f1.json): the twin dry run of the same inject file (B05's
  `fly_twin_flight1.py` pattern; seed 1; `twin_logs/` not committed, made again in a few minutes).
- Folder [`flight_f6d5fe4/`](flight_f6d5fe4/):
  - **from the machine:** the flight log, manifest, schedule, `bag_check.json`, `pad_check.json`, `tracks.png`,
    `events.jsonl.gz`;
  - **B10's four tools, run on the Mac** from `main` with the commands of `../../uavsim_b05_20261119/README.md` step 0
    (`A` the archive, `EV=flight_f6d5fe4/events.jsonl.gz`, `M=flight_f6d5fe4/f1flight_20261122T133038Z_manifest.json`,
    `P=../../uavsim_conveyor2_20261118/b09_params_r50.yaml`): `bag_check_flight.*`, `conveyor_check_flight.*`,
    `split_check_flight.*`, `apron_gap_flight.*`;
  - `recovery.txt`: metrics.py's connectivity and 07 D121 measure, from
    `../../uavsim_b05_20261119/switchoff/flight_e65d962/recovery.py`.
- [`f1_checks.py`](f1_checks.py) `<events>` → [`f1_checks.txt`](f1_checks.txt): switch-offs, hand-overs, the spare's
  entries, the skip and who heard it, entries for steps 18/24/37, loss judgements, runner gaps, reports.
- [`skip_tracking.py`](skip_tracking.py) `A EV M P` → [`skip_tracking.txt`](skip_tracking.txt): distance from the
  schedule with the skip applied (see "Tracking after the skip").

## Results

| Check | Twin dry run (seed 1, `f6d5fe4`) | `uavsim` (this flight) | File |
|---|---|---|---|
| Switch-offs | 500.0, 900.0 s | `gimbal_17` at **500.14 s**, `gimbal_4` at **900.00 s**, both `PAD_READY`; each judged `switched_off` at once | `f1_checks.txt` |
| `turn_handover` (D204) | steps 18 and 37 → spare at 500.8 s | **steps 18 and 37, `gimbal_17` → `gimbal_19` (the spare) at 500.97 s** | `f1_checks.txt` |
| Spare's `conveyor_entry` 18 | 539.4 s | **539.47 s**; entry 37 at 1859.34 s | `f1_checks.txt` |
| Spare's take-off in another drone's apron window | — | armed **10.47 s** after `gimbal_0` (entry 1) disarmed on the pad 18.97 m away (mission 529.0 s); no negative gap, no overlap | `apron_gap_flight.json` |
| `conveyor_skip` 24 (D205) | 955.0 s, step 983.44 s, leaver 9, line 14 | **954.04 s**, step 983.44 s (29.4 s before), leaver 9, line 14 | `f1_checks.txt` |
| `conveyor_skip_heard` | 18 drones, 955.0–969.4 s, `uav_7` last | **18 drones, 954.05–969.51 s, `gimbal_7` last.** All 16 airborne at the step heard it before; `gimbal_5`, `6` heard it on their pads | `f1_checks.txt` |
| `conveyor_entry` 24 | none | **none** | `f1_checks.txt` |
| Exit steps of entries 8–24 | — | unchanged by the skip (the leaver exits on the pause step), so no sortie longer and every landing window kept | `skip_tracking.txt` |
| **H1** closest airborne pair ≥ 20 m | 25.01 m | **25.02 m** (`gimbal_1` at 45 m over `gimbal_14` at 20 m, pose 573.0 s) | `bag_check_flight.txt` |
| **H2** sortie ≤ 1200 s | longest 1174.6 s | **longest 1161.77 s**, 36 sorties, none over | `conveyor_check_flight.json` |
| **H3** fence | 0 exits | **no exit**; W 23.96, E 26.35, S 23.43, N 23.54 m inside | `split_check_flight.json` |
| **H4** home | all home | **20 of 20 on their own pads within 0.09 m** (the two switched-off drones never left theirs) | `pad_check.json` |
| **H5** landings in their windows | — | **PASS**: 36 landings, descent start → disarm ≤ 27.94 s (tripwire 34.5 s), 0 negative gaps, 0 overlaps | `apron_gap_flight.txt` |
| Safety layer acting | — | 15 (station 11, home 4); 0 between drones scheduled under 25 m apart | `split_check_flight.json` |
| Loss judgements | — | 2, the switched-off drones; **0 false** | `f1_checks.txt` |
| Runner gaps | — | `state` every 1.0 s, largest gap 1.14 s; no `runner_slow_step` | `f1_checks.txt` |
| Sites, reports inside 10 s | 10 of 10; 10 | **10 of 10 reported, 10 inside 10 s** (latency ≤ 0.18 s) | `f1_checks.txt` |
| **Route to the mast** | connectivity 0.934 | **94.2 %** of airborne time (bag_check); metrics.py connectivity **0.9337**. Undisturbed on this layout (`9907dca`): 93.3 % | `bag_check_flight.txt`, `recovery.txt` |
| 07 D121 recovery | — | `never` for both: a drone lost on its pad leaves no line slot to refill; the measure does not apply | `recovery.txt` |

## Tracking after the skip

`uavsim_conveyor_check.py` and `uavsim_split_check.py` rebuild the schedule from the manifest and parameters only, so
they do not know the GCS's skip. After 954 s every drone on the line holds a slot one nearer the mast, and against the
unskipped schedule that reads as about one slot spacing off: station p95 **40.09 m** (`conveyor_check_flight.json`
`station` 40.06 m, `split_check_flight.json` `on_slot` 40.06 m; Flight 1: 0.83 m).

`skip_tracking.py` rebuilds the same schedule with the checker's own `flown_schedule` and applies
`Schedule.with_skip(24)`, as the drones do on the roster that carries the skip. Airborne pose samples at 2 Hz on station:

| Schedule | Before the skip (n 21825) | After the skip (n 41391) |
|---|---|---|
| without the skip | median 0.14, p95 0.42, max 18.97 m | median 0.25, **p95 40.09**, max 44.74 m |
| **with the skip** | the same | **median 0.14, p95 0.65, max 8.45 m** (`gimbal_8`, entry 28, 1701.8 s) |

The 18.97 m before is the first drone at the start (entry 1, 37.5 s), as in Flight 1 (19.12 m). The home legs after
the skip: p95 3.01 m, max 6.15 m with the skip (95.87 / 114.08 m without).

## What the flight shows

**Both fixes work in `uavsim` as in the twin.** The event times are within 1 s of the twin's (hand-over 500.97 against
500.8 s, spare's entry 539.47 against 539.4 s, skip 954.04 against 955.0 s, last hearer `gimbal_7` at 969.51 against
`uav_7` at 969.4 s). The two drones switched off on their pads cost nothing measurable:
- route to the mast 94.2 % against 93.3 % undisturbed on this layout (twin 0.934 against 0.933);
- 10 of 10 sites, all reported inside 10 s;
- H1–H5 pass with 0 events; closest pair 25.02 m (twin 25.01 m).

**New motion flown by ArduCopter** (the reason for this flight, `fault_recovery_20261122/README.md` step 4):
- the spare's take-off in step 18's apron window, 10.47 s after the neighbouring drone's disarm;
- the pause step at 983.44 s and the exits from an inner slot after it, tracked within 0.65 m (p95) of the skipped
  schedule, with no pair below 25 m.

## Not verified

- **No twin flight on this layout.** The twin's numbers are seed 1; the comparison is of mechanisms and times, as in
  Flight 1's README.
- **The 5 `bridge_none` for step 24** (runner 931.3–973.3 s, before the skip) are logged without a reason; the account
  that the spare was busy on step 18 comes from the twin.
- The misses of the fault-recovery review (gate drone switched off late at `R_COMM` 50, an on-station loss with no
  spare, a skip while the spare's bridge flies) were not flown here.
