# B02 fifth session (worker), 2026-11-17

Brief [B02](../../docs/briefs/B02_calibrated_twin_and_conveyor_line.md), "Next task, fifth session".
All flights below are in the **twin** (calibrated, `uavsim_forest_500`, `policy.mode: conveyor`, macOS
arm64, `.venv`). Nothing here was flown in `uavsim`; the take-off change is judged there by brief B09.

## The take-off (B08 review F1, F5; 07 D106, D109)

**The twin's one new delay** (07 D106): `vehicle.takeoff: {handoff_m: 5.0, arm_to_air_s: 9.0}` in
`scenarios/uavsim_forest_500.yaml`. From the B08 flight's event log (`conveyor_entry` → `pilot_air`,
runner clock): 15.11 s on the run's first arming; 6.75–7.0 s on each other drone's first sortie; 9.0 s
on all five relaunches. One value, the relaunch figure, not tuned. `cdawn/twin/sim.py::_takeoff`: from
the launch the autopilot holds the drone over its pad and lifts it to 5 m in 9 s; our setpoints act
only after that (each 0.55 s late, as always).

**The overshoot reproduced in the twin first, then removed** (`takeoff_twin.py`, the B08 case: 8 drones,
`R_COMM` 100, `T_MAX_BATTERY` 10 min, seed 1, 1100 s; measured as `tools/uavsim_line_check.py` measures
`uavsim`: speed 5 m before the waiting point, distance past it towards the gate before the entry):

| | code | twin's arm-to-air | worst past the waiting point | worst speed 5 m before | closest airborne pair | file |
|---|---|---|---|---|---|---|
| B08 flight (`uavsim`) | `0a6c27f` | (real ArduCopter) | 7.51 m (towards the line) | 8.5 m/s | 23.56 m at the gate | `../b08_review_20261117/` |
| before | `7f08087` + the twin delay only | 9.0 s | **7.86 m** (entry 1), 4.94 m (entry 9) | **8.11 m/s** | **23.42 m at the gate** (an entrant 4.3 m from the waiting point, the slot-1 keeper at 27.1 m) | `takeoff_before_fleet8_r100_tmax10.json` |
| after | this change | 9.0 s | **1.24 m** | 5.17 m/s | 25.31 m (between layers, not at the gate) | `takeoff_after_fleet8_r100_tmax10.json` |
| after, slower autopilot | this change | 15.1 s on every take-off (the schedule still plans 9.0 s) | 0.94 m | 5.23 m/s | 25.31 m | `takeoff_after_arm15_fleet8_r100_tmax10.json` |

The "before" row is the old autonomy on today's twin: the twin change was made first and flown before
any autonomy change.

**What moved drone 7** (B08 review finding (b); `slot_keeper.py`): the safety layer, reacting to the
overshooting entrant. In the twin with the old code emulated (`--emulate-before`: schedule without the
arm-to-air time, no stop cap), the slot-1 keeper was pushed up to **13.01 m** off its slot (entry 12;
6.76 m at entry 9, B08's encounter), by safety-layer velocity changes of up to **13.58 m/s**; after the
change at most **3.01 m**, changes of at most 2.5 m/s (`slot_keeper_before_emulated.json`,
`slot_keeper_after.json`). The keeper's remaining interventions (up to 46 per entry) are step 6's.

**The analyser with the delay** (`sizing.py` → `sizing.txt`; estimates, 24 pads, `R_SAFE` 20):

| | `R_COMM` 50 | 75 | 100 | 16 drones, 20 min, 100 (B09 flight 2) | 8 drones, 10 min, 100 (B08, B09 flight 1) |
|---|---|---|---|---|---|
| no delay (old take-off, step-time floor on) | 15 slots, 67.5 % | 15, 100 % | 14, 100 % | 13, 96.2 % | 5, 11.5 % |
| arm-to-air 9 s (this change) | 15 slots, 67.5 % | 14, 96.2 % | 13, 96.2 % | 12, 85.7 % | 5, 11.5 % |
| the review's "26 s in `takeoff_s`" (`../b08_review_20261117/apron_sizing.txt`) | 14, 59.5 % | 13, 85.7 % | 13, 96.2 % | | |

The take-off is now 26.7 s from the launch command to the waiting point at `R_COMM` 100 (27.3 s at 50)
and holds the apron 22.2–23.6 s (until the drone is `R_SAFE + buffer` clear of every pad). Its vertical
part (9 s + the climb from 5 m) may overlap the previous entrant's slide and entry, so the fill period
does not grow; the extra time is paid in battery (`lead` in `formation._sizing`), not in apron period.

## Check set after the take-off change (`check_set.sh` → `check_takeoff/table.md`)

Eleven flights, seed 1, fleet from the analyser. Beside it: the same three flights on the old code
(`check_head/`, flown from a temporary worktree at `7f08087` with the old twin; their logs were not kept: the runs replay from seed and commit, 07 D39) and the fourth review's
`../b02_review4_20261117/flights.md`.

## Gate item 2 after the take-off change

`python tools/conveyor_gate.py --fleet cdawn.eval.conveyor_harness:clock_fleet --rcomm <r>` →
`gate2_takeoff_rcomm{50,75,100}.md`, `.jsonl`.

## Gate item 3 and the tests that moved

`frontier_hash.py` → `frontier_hash.txt`: with the twin's take-off delay off, frontier mode's state hash
for seeds 7 (900 steps), 1 and 4 (3000 steps) is identical to the fourth session's
(`../b02_worker4_20261117/frontier_hash_after.txt`): the autonomy's frontier mode is untouched. With the
delay on the hashes differ (the twin changed, 07 D106); they are recorded as the new reference.

`tests/test_sortie_cap.py::test_limit_below_time_flown_is_flagged_and_drone_returns_at_once` (frontier
mode, 4 drones, the limit cut to 2 min at 200 s) failed with the delay on: uav_3 was home 124.8 s after the
cut against a 120 s bound. The delay moves the take-off stagger (uav_3 launches at 83 s, not 61 s), and
uav_3 becomes the fourth of four landers queued on one apron. Without the delay it is home at 82.8 s
after the cut. The test now runs on the twin it was written for (delay off), and a new test flies the
same case with the delay and asserts every hard constraint (no flat battery, collision, separation
violation or fence exit; no untolerated overtime; every sortie after the cut within 2 min). The 124.8 s
is a frontier-mode figure; frontier mode is not this brief's.

`tests/test_uavsim_conveyor_hook.py` pinned the B08 schedule (period 86.0 s, fill 69.9 s); the same case
is now 85.66 s and 69.17 s with a 25.64 s take-off.

## Step 1: live changes (07 D111–D113)

- `step1_gate.py` → `step1_gate.md`, `.jsonl`: the step-1 cases in the harness (`T_MAX_BATTERY` to 75 %
  during the fill and during rotation, `R_COMM` 100 → 75, `R_SAFE` 20 → 25), four loss rates, three ranges:
  160 of 160 pass.
- `fly.py`: the fourth session's flight driver, also counting `conveyor_tmax` and `conveyor_battery_short`.
- `check_step1/`: the eleven-flight check set after step 1 (logs gzipped); `check_set.sh` now uses `fly.py`.
- `gate2_step1_rcomm{50,75,100}.md`: gate item 2 after step 1, all passing.
- `verify_all_step1.txt`.

## Step 2: the end rule (07 D114)

- `step2_end/`: the four gate flights (`baseline`, `fail1` at 100 and 50) with attempt 1 (inner leavers
  climbing on a fixed column); no event in the twin, but the harness found 15.85 m (attempt 2 fixes it).
- `step12_gate.md`, `.jsonl`: steps 1 and 2 in the harness after attempt 2, 208 of 208
  (`step1_gate.md` is the step-1 run before it).
- `check_step2/`: the check set after step 2, every flight run until all drones are home
  (`fly.py` extends `mission.duration_s` to the schedule's last landing); `sortie_duration.txt`: exit 0 on
  all eleven.
- `gate2_step2_rcomm{50,75,100}.md`; `verify_all_step2.txt`.

## Step 3: the link to the mast at `R_COMM` 50 (07 D115)

- `mast_gap.py`: the schedule alone, every drone where `Schedule.where` puts it, links ≤ `R_COMM` in 3D
  (the mast at `comms.gcs_antenna_m`): per-instant detail for one step, or `--steps N` for the mean over N
  rotation steps. `mast_gap_after_r{50,75,100}.txt` (this change), `mast_gap_before.txt` (entry after the
  slide, the same 14 steps).
- `bridge_point.py`: option B, a waiting point in range of both the mast and the gate drone through its
  slide; none at 50 or 75.
- `step3_a/`: the first twin flight (`baseline`, 50, seed 1) with the change.
- `check_step3/`: the check set after step 3 (`table.md`, `sortie_duration.txt`, logs gzipped).
- `step123_gate.md`, `.jsonl`: steps 1 and 2 in the harness on this schedule, 208 of 208.
- `gate2_step3_rcomm{50,75,100}.md`; `verify_all_step3.txt`.

## Step 4: a faster fill (07 D116) and the drop it exposed (07 D117)

- `step4_a/`: attempt 1, `baseline` at `R_COMM` 100, seed 1 (the fast fill; drops as in step 1).
- `step4_b/`: attempt 2, `endurance_drop` at 100 and 50 (the full unwind, leavers still waiting over their exit point: 23.67 / 23.29 m).
- Attempt 1's check set was overwritten by the final one before any commit, so its logs are not kept. Its `endurance_drop` rows (`R_COMM` 100: 5 flat, 5 `conveyor_battery_short`, closest pair 25.0 m; 50: 3 flat, 4 battery short, 25.01 m) are quoted from the run's table in the brief's attempt table. The flights replay from seed and commit (07 D39): the fast fill without D117.
- `check_step4/`: the check set on the final code (`table.md`, `sortie_duration.txt`, logs gzipped).
- `step4_gate/`: `baseline` at 100, seeds 2 and 3 (seed 1 is `check_step4/`); `step4_gate.py` → `step4_gate.md`, the gate from the raw logs.
- `step1234_gate.md`, `.jsonl`: steps 1 and 2 in the harness on this schedule, 208 of 208.
- `gate2_step4_rcomm{50,75,100}.md`; `verify_all_step4.txt`.

## Step 5: launch turns handed over by the GCS (07 D118)

- `step5_gate.py` → `step5_gate.md`, `.jsonl`: step 5's harness gate on the final code: nine hand-over cases
  (`conveyor_harness.HANDOVER_CASES`) at loss 0/30/60/100 % and `R_COMM` 50/75/100, and `R_COMM` 100 → 75 and
  `R_SAFE` 20 → 25 announced in the GCS's rosters with one pad drone deaf to the GCS (0-60 %).
  `--no-gcs` → `step5_gate_nogcs.md`: the same cases with no hand-over (0 and 30 %), the floor.
- `step5_gate_a1.*`: the first matrix (432 runs, before the schedule-aware loss judgement and before the
  geometry cases were added). `step5_gate_a2.*`: the matrix on attempt 3, which found 9 failing runs in the
  GCS-announced geometry cases at 30 and 60 % loss. A harness pilot (`ClockPilot`) remembered the step it had
  launched on by number only. On the new line it flew the step with its old number, which had been handed
  to a spare: two drones at the apron at once (6.0-24.2 m). It is fixed: the launch is keyed by (schedule tag,
  step). The agent has no such memory.
- `step5_teff/`: the `T_eff` sweep. `run.sh` holds the harness tables at 120, 200, 360 s
  (`harness_teff*.md`) and the twin's `fail1`, `fail3`, `gcs_outage` at `R_COMM` 100 with `T_eff` 120 and 200
  (`twin_teff*/`; 360 s is `check_step5/`).
- `check_step5/`: the check set after step 5 (`table.md`, `sortie_duration.txt`: exit 0 on all eleven, logs
  gzipped). `check_table.py` gained a column: hand-overs / withheld turns / steps launched twice.
- `gate2_step5_rcomm{50,75,100}.md`: gate item 2 with the harness GCS. `step12345_gate.md`: steps 1-2 in the
  harness on this code. `verify_all_step5.txt`; `frontier_hash_step5.txt`: frontier mode's state hashes against
  the take-off change's reference.
- `step5_evidence.sh`: the runs above, one after the other. `fly.py` gained `--t-eff` and counts hand-overs,
  withheld turns and double launches.

## Step 6: the safety layer and the sweep's turns (07 D119, D120)

- `track_turns.py`: the distance of drones on station from their scheduled points within 20 s of each turn of
  the sweep, and how close any airborne drone came to the analyser's geofence, from a run's state log.
  `track_turns_step5.txt` holds step 5's `baseline` logs, measured with step 5's code (`git archive 08fad24`).
  `track_turns_step6.txt` holds this step's.
- `step6_a1/`: attempt 1 (ramp and exemption), `baseline` at 100 and 50. `step6_ramp_only/` is the ramp alone,
  with the exemption switched off in a scratch copy.
- `check_step6/`: the check set. It was flown from a copy of the working tree whose `cdawn/`, `scenarios/`,
  `tools/` and `tests/` are byte-identical to the step's commit (provenance says `nogit`); `sortie_duration.txt`
  is exit 0 on all eleven.
- `step6_evidence.sh`: step 5's hand-over matrix on the new schedule (`step6_gate.*`), gate item 2
  (`gate2_step6_*`), steps 1-2 (`step123456_gate.*`), `verify_all_step6.txt`, `frontier_hash_step6.txt`.
- `fly.py` takes the phase of each safety-layer intervention from the agent's tag (`SafetyLayer.filter(tag=)`).

## Step 7: the owed items (07 D121)

- `check_step7/`: the check set on the committed tree (`step7_evidence.sh`), with `sortie_duration.txt` (exit 0 on
  all eleven); `gate2_step7_rcomm*.md`, `verify_all_step7.txt`, `frontier_hash_step7.txt`. The new metrics
  (`conveyor_recovery_s`, `conveyor_steps`, `emergency_response_s`) are in each flight's JSON under `metrics`.

## Step 8: one holder per confirm task (07 D122)

- `step8/fly_frontier.py`: one frontier-mode flight (`uavsim_forest_500`, the scenario's fleet, `R_COMM` 100, as the
  second review flew it), logs kept. `step8/before/` is step 7's code, `attempt1/` and `attempt2/` were flown from
  scratch copies, and `after/` is the committed tree (identical to attempt 2). Each run has a
  `.breach_pairs.txt` from `../b02_review2_20261116/breach_pairs.py`.
- `check_step8/`: the conveyor check set, identical to step 7's (`sortie_duration.txt` exit 0 on all eleven);
  `gate2_step8_rcomm*.md`, `verify_all_step8.txt`, `frontier_hash_step8.txt` (frontier hashes change for
  seeds 1 and 4, on purpose); `step8_evidence.sh`.
