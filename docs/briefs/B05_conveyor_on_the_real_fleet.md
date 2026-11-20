# B05 · B04's fixes in the organisers' simulator, failures injected from outside, then the hand-in flights

Status: **in progress** (worker from 2026-11-19: steps 0 and 1 done, step 2 queued on the machine, step 3 prepared) · rewritten 2026-11-19 by the reviewer of B10 (07 D150; the sketch of 2026-11-16 is
in git history, `affc43e:docs/briefs/B05_conveyor_on_the_real_fleet.md`) · plan steps **W2.3, W2.4, W2.5 (second half),
W2.6, W9** in [05](../05_PLAN.md) · machine: **the simulator machine** (campus network or VPN; Docker only) · runs **now,
in parallel with B04**: do not wait for it · tier decision Fri 2026-11-27, archives by Sun 2026-11-29 (05 §2).

Read first: `CLAUDE.md` (§3.1, §3.6, §5), `docs/STATUS.md`, `docs/10_UAVSIM_BACKEND.md`, B10's `## Result` and `## Review`
([B10](B10_split_chain_flight_in_uavsim.md)), B04's Progress for 07 D142–D146 ([B04](B04_communication_under_disturbance.md)),
then this file. B08's machine rules and B10's flight script (`eval_results/uavsim_split_20261118/b10_flight.sh`) are the
pattern for every flight.

**Files this brief owns** (taken over from B10, which is closed): `cdawn/backends/uavsim/` (new: `inject.py`),
`tools/uavsim_*`, `tests/test_uavsim_*.py`, `scripts/`, the scenario's `uavsim:` block, `docs/10`,
`eval_results/uavsim_b05_<yyyymmdd>/`. **Do not edit** `cdawn/autonomy/`, `cdawn/comms/`, `cdawn/twin/`, `cdawn/eval/`
or their tests (B04 owns them and is working), or `web/` (B06). A fault a flight shows in the autonomy goes to B04 in a
form the twin can reproduce; never patch the autonomy for `uavsim` only.

---

## Why

Nothing B04 built since 07 D139 has flown in `uavsim`. That covers given-up drones landing on open ground (D142), the
spare bridging a hole (D144), "switch off" as a checked landing (D145) and loss judged by chain neighbours (D146).
Separation, take-off, landing and flight times are proven only in `uavsim` (CLAUDE.md §3.1). Fault recovery is 15 % of
the score and has never been flown there. B10 showed the split chain at `R_COMM` 50 with no hard-constraint event and
9 of 10 sites, so it is the hand-in design at 50 (07 D147, D148).

## What is already flown (2026-11-19, by the reviewer)

**The undisturbed flight on B04's latest gate commit**, started 2026-11-18 19:00:34 UTC (00:30 IST on 19 Nov), detached:
- code `affc43e` (`main`); its autonomy, comms, twin and eval code are byte-identical to `c98d04e`, B04's step 2 gate;
- B10's case: 19 drones, `R_COMM` 50, `T_MAX_BATTERY` 20 min, `R_SAFE` 20, `--policy-mode conveyor`, no `--launch-until`;
- a **new site layout**, `--seed 911854670` (drawn 2026-11-19);
- script `b04check_flight.sh` (B10's with only the code, seed and output name changed); records in
  `eval_results/uavsim_b05_20261119/README.md`.

Estimate, not measured: about 6 wall hours. **It counts as this brief's undisturbed flight** if no commit changes
`cdawn/autonomy/`, `cdawn/comms/` or the scenario's `policy` / `vehicle` blocks before your switch-off flight (step 2).
Otherwise fly the undisturbed case again on that commit.
**This has already happened:** B04's step 3 gate `ab18ca7` (07 D149; on `main` 2026-11-19) changes `cdawn/comms/` and
`cdawn/autonomy/` (fragmented packets, repeated reports, lean beacons, launches never following a lost beacon). So
step 2 flies `ab18ca7` or a later gate commit, and an undisturbed flight on that commit is owed too. Tonight's flight
stays useful as a check of D142–D146 and of B10's numbers on a new layout.

**The two-flights-at-once side step (07 D134)** was retried beside it and **failed**: fly one at a time (see "Two
flights at once" below; 07 D151).

## Order

0. **Check the 2026-11-19 flights** on the Mac with B10's tools, from a checkout of `affc43e`. Archive to
   `../uavsim_runs/`, checks into `eval_results/uavsim_b05_20261119/`. Fill the "Report back" table's first column with:
   - H1–H5;
   - S1–S3, S5–S7 as B10 defined them;
   - **loss alarms**: B10 had 6, all false, on the code before D146; D146 gave 0–1 per undisturbed twin flight;
   - **acting safety-layer interventions**: B10 had 40, 34 between neighbours on station;
   - **sites found against the plan's reach on this layout**: for each marker, whether a search slot of the split chain
     passes within a footprint of it at its row. `eval_results/b09_review_20261118/reach.py` is the pattern: its
     markers are typed for flight 3, so read them from this flight's `ground_truth.json` instead (after the run, S17).
     Say whether 9 of 10 on B10's layout looks typical.
1. **Failure injection from outside** (W2.3; `cdawn/backends/uavsim/inject.py`). The commands the twin's panel sends,
   over the same server interface, each logged as a `disturbance` event. **Switch off comes first and goes through B04's
   path** (07 D145):
   - the runner passes the command to `GCSBrain.switch_off` and `Agent.switch_off`;
   - the GCS hands the landing route over the panel's channel (`take_switch_routes`), and the drone flies it with
     ArduPilot and lands on open ground;
   - the drone never launches again and is radio silent from the command.

   We command our own aircraft only; never touch the world (S17). Then, in this order: radio off for one drone,
   bit-error rate, `R_COMM`, `T_MAX_BATTERY`, `R_SAFE`, an emergency region (cut from the end if behind). Each command
   gets a fake-fleet test in the pattern of `tests/test_uavsim_runner_safety_log.py` that fails without the change; the
   full suite passes. A `LANDING_OUT` drone (D142) lands at its spot through the same pilot path; say if it needs more.
2. **The switch-off flight** on the latest `main` commit that passed a B04 gate (name it, and the gate, in Progress).
   - Case: B10's, fleet `fleet_needed` + 1 = **20** (D144's spare).
   - Fresh layout (draw the seed and write it down).
   - Switch off **one drone on station in a link slot**, at a mission time inside 450–1050 s. Choose it before the flight
     and write it down.
   - Twin dry run of the same case and command first (B04's `fail` flies the same path, D145).

   This flight and step 0's are **checks of B04's fixes, not report numbers**. Report beside the twin, per B10's table plus:
   - the switched-off drone's route and landing spot against its plan;
   - its closest approach to every other drone while airborne (it counts, 03 S47, D145);
   - when the GCS judged it lost;
   - whether a spare bridged the hole (D144), and connectivity during the hole;
   - D121 recovery.

   **Any hard-constraint event is the result**: keep the archive and send it to B04 with a twin reproduction.
3. **Silent failure** (W2.4): stop one drone's SITL process from outside our code, while it is on station in a link
   slot. That process lives inside the organisers' container, so this is the evaluators' failure, not a change to their
   world. The chain must notice from silence alone (D146) and react as in step 2. Fleet 20, B10's case, the same gate commit.
   First find out what Gazebo does with a drone whose autopilot has stopped (it may fall through the line). Report its
   pairs as for a wreck (D145: it counts while airborne); it is not under our control. If its fall alone breaks
   `R_SAFE` against a drone on the line, write that down and send it to B04 (who keeps the line clear of a falling
   drone); do not re-fly it away.
4. **One command** (W2.5, second half): from a fresh clone of the organisers' repository plus ours,
   `scripts/install_in_container.sh` (B03) then one start script runs the mission headless and leaves the archive and our
   logs in one folder. A one-page runbook in `docs/10` §2. Changed ports, fleet size and `params.yaml` need zero edits
   (W9.2: check fleet 4 and 24, `R_COMM` 75 and 100 by `--schedule-only` and one short flight each).
5. **Hand-in flights** (W2.6, W9.4) on the **frozen commit**. The freeze is B04 accepted by its reviewer (05 §2 plans Wed
   2026-11-25). Fly:
   - three undisturbed full missions on fresh layouts, fleet 20, `R_COMM` 50;
   - one with a drone switched off (step 2's command);
   - one with a bit-error rate set (B04 step 3's curve picks the rate; say which and why).

   Each is kept with its SHA-256 in `eval_results/uavsim_b05_<yyyymmdd>/` and passes H1–H5. Also run the twin on the
   same commit and cases: the twin and `uavsim` must run the same autonomy commit for the hand-in.
6. **Clean rehearsal** (W9.1): a fresh container, the runbook only, one full mission.

Flights go one at a time (07 D151): about 6 wall hours each at fleet 20, so steps 2, 3 and 5 are at least seven
flights, about 42 machine hours (estimate). Steps 1–4 do not wait for B04. If B04 names a new gate commit while you are at step 2 or 3, fly the commit that was
latest when the flight started and write which in Progress.

**Dropped from the 2026-11-16 sketch:** the 4- and 8-drone steps. B08, B09 and B10 already flew full fleets.

## Two flights at once (07 D134): retried 2026-11-19, failed. Fly one at a time

**Result (07 D151): fly one flight at a time, back to back, for the rest of Stage 2. Do not come back to it.**

How it was run is in `eval_results/uavsim_b05_20261119/README.md`. In short:
- the second flight ran in a fresh container, `meity_par2`;
- Gazebo and ROS 2 discovery were kept inside that container (`GZ_PARTITION`, `GZ_IP=127.0.0.1`, `ROS_DOMAIN_ID`,
  `ROS_LOCALHOST_ONLY=1`);
- it started at 20:26:21 UTC, after the undisturbed flight's take-offs.

What happened:
- **The 2026-11-17 freeze is gone.** The 1-drone second flight took off, flew 238 s of simulated time, found and
  reported a marker, and its runner exited 0. So keeping the two simulations' discovery apart fixed the start-up freeze.
- **It still fails the pass rule, on two counts:**
  - one lockstep warning in the second flight (`ArduPilotPlugin.cc:1452 … Drained n packets: 1`);
  - the main flight slowed by **16.6 %** while it ran. Its rate went 0.205 alone (20:10–20:25 UTC) → 0.171 with the
    second flight (20:27–20:38) → 0.203 alone again (20:39–20:54), per-minute means from the watcher
    (`side_step_rate.txt`). The limit is 10 %.
- The chain stopped itself after the 1-drone step, as designed. The 4- and 19-drone steps never ran.
- The second flight itself ran at 0.30–0.32 of real time with one drone. `uavsim` runs one drone alone at about 1.0
  (B03), so it was slowed too.

The two simulators slow each other even though the machine had idle cores: load about 4.5 of 24. Why is not known.
The archive, `cdawnpar_20261118T202622Z.tar.gz` (SHA-256 `1d8bd9c4…274f3e`), stays on the machine and is not evidence
for the report.

## Gates

**Hard gates, every flight, from the pose log** (B10's H1–H5, with the run's own parameters and fleet). These are: closest
airborne pair ≥ `R_SAFE`; every sortie ≤ `T_MAX_BATTERY`; every pose inside the analyser's fence; every drone that was
not switched off or stopped on the ground within 1.0 m of its pad at the end; no landing over 34.5 s from its scheduled
descent start to ArduPilot's disarm. A switched-off drone counts in H1 while airborne (D145) and must end on the ground
at its planned spot. A hard-gate breach in steps 0–3 is a result for B04. **No archive that breaks one is handed in**,
whatever else it shows. If no breach-free full mission exists by Fri 2026-11-27, hand in tier A (00 §7, §8 row 1).

**Reported, with B10's triggers** (S1–S10; a trigger sends a twin-reproducible fault to B04): reports inside 10 s, sites
found, route to the mast against the twin, same-layer pairs under 25 m, tracking over 10 m, hops over `R_COMM` between
drones on station, acting interventions. A miss is written down, not re-flown.

**Checked against each other** (07 D90): the hard gates are B10's, re-run on B10's and B09's flights by their reviewers.
Step 2's gates add only reported figures. Fleet 20 at `R_COMM` 50 is the analyser's 19 plus D144's spare. B04's twin
gate (`gate_step2/`, 50 flights) flew it with 0 hard-constraint events; it has not flown in `uavsim`.

## Rules

- B08's machine rules: detached runs, `uavsim down` always, archives to `../uavsim_runs/` (never into the repository),
  touch only our containers and `~/pushpak`, never the organisers' files.
- One flight at a time on the machine (07 D151). Times in runner time (= pose time); mission time marked.
- Every flight script refuses to fly unless `--schedule-only` gives the analyser's slots, fleet and split flag.
- Record as you go: 06 §D, 07 (next free D#; the checkout is shared, check every hunk before staging), 05 (◐, never ☑),
  STATUS. Push after each step; ask the user before a push that carries another session's commit.

## Report back

`## Progress`, dated, as you go. Then `## Result`:
- per step: the commit, the commands, the archive and SHA-256;
- one table, a column per flight (twin and `uavsim` apart), a row per hard gate and figure;
- the runbook;
- the twin-against-`uavsim` differences, for the report's comparison table;
- the tier reached.

Status **done, awaiting review**.

## Progress

### 2026-11-19, worker (Mac driving the simulator machine), step 0

Status line: **in progress** (step 0 done; step 1 next). Evidence: [`eval_results/uavsim_b05_20261119/`](../../eval_results/uavsim_b05_20261119/README.md).

**B04's latest gate is now `770c7a0`** (S7, 07 D152), after `ab18ca7`. `main` is at `9907dca`, which differs from it in one
docstring. The simulator machine was idle once the 2026-11-19 flight ended, so **the owed undisturbed flight started at
01:22:40 UTC** on `9907dca`: **fleet 20** (B10's case plus D144's spare, the case step 2 flies) on a fresh layout,
`--seed 1734979148`, which step 2's switch-off flight will reuse so the two compare directly (07 D153). Its schedule
check passed (15 slots, `fleet_needed` 19, split). Estimate, not measured: about 6 wall hours.

**Step 0: the 2026-11-19 flight, checked** (`affc43e`, B04's step 2 gate code; 19 drones, `R_COMM` 50, 20 min,
`R_SAFE` 20, `--seed 911854670`). Archive `cdawn_20261118T190034Z.tar.gz`, SHA-256 `bc5f0462…3415ea6`, the same on both
machines. B10's tools from a worktree of `affc43e`; `uavsim` throughout. Times are runner time unless marked mission time
(runner time − `t_start` 22.108 s). Every hard gate passes.

| # | Gate or figure | B10 (`uavsim`, `68cbef1`, B10's layout) | **2026-11-19 flight (`uavsim`, `affc43e`, new layout)** |
|---|---|---|---|
| H1 | Closest airborne pair ≥ 20 m | 25.00 m | **PASS: 25.00 m**, drones 8 / 18 at 1738.3 s and 11 / 17 at 1242.2 s, both between layers (45.2 / 20.2 m); the next six 25.02–25.06 m, all between layers |
| H2 | Every sortie ≤ 1200 s | 1161.66 s, 37 | **PASS: 1161.47 s** (conveyor check), 37 sorties, 0 over |
| H3 | Inside the analyser's fence | 22.92 m inside | **PASS: 23.02 m inside** (north); W 24.88, E 26.01, S 23.32 m |
| H4 | 19 of 19 within 1.0 m of their pads | 0.01–0.08 m | **PASS: 19 of 19, 0.01–0.08 m** |
| H5 | Descent start → disarm ≤ 34.5 s | 26.27–27.01 s | **PASS: 26.32–26.88 s**, median 26.58 s, 37 of 37 with a disarm |
| S1 | Reports inside 10 s | 9 of 9, 0.014–0.205 s | **9 of 9**, logged `latency_s` −0.016…0.154 s (the three negatives are `t_detect` rounded to 0.1 s); images 103 of 105 inside the deadline |
| S2 | Sites found | 9 of 10 (marker 6 outside the plan's reach) | **9 of 10.** Marker 7 missed: 56.55 m from the closest search pose; the plan puts it 75.4 m from the nearest search slot at its row (south-east corner, the sweep's end). Appearance → report median 95.5 s, max 506.1 s; position error 0.09–1.19 m |
| S3 | Route to the mast | 93.3 % | **93.3 %** (35572.8 of 38125.0 airborne s) |
| S4 | Same-layer closest | 26.36 m | **26.36 m**: drone 0 taking off into slot 1 beside drone 18 on station (mission time 698.1 s); then 26.73, 26.76 m, each an entrant beside slot 1's keeper. Not triggered |
| S5 | Tracking, max on station / at the ends | 10.27 m (drone 9, mission time 520.8 s, sweep end) | **10.24 m, the same drone, slide and moment** (drone 9, q 7.62, mission time 520.8 s, sweep end); middle 9.22 m (drone 10, 526.3 s). Station median 0.16, p95 0.81 m. **On a different layout, so it is the schedule's geometry** (B04's 08 I34, velocity steps on the arm), not the layout or the traffic. Trigger: 0.24 m over 10.0 m |
| S6 | Longest hop on station; s over 50 m | 48.18 m; 0 s | **47.77 m** (9 → 8, mission time 521.3 s, the same slide); **0 s over 50 m**; mast → waiting entrant 59.0 m |
| S7 | Acting interventions | 49 / 40 | **54 / 48** (station 40, enter 5, home 3); 44 between chain neighbours, 32 with both on station; scheduled points 27.5–44.5 m apart, **0 under 25 m**; \|dv\| ≤ 3.10 m/s, mission time 515.7–1906.2 s. Trigger fires, as expected on code before 07 D152; the 2026-11-19 01:22 flight is the check of D152 |
| S8 | Apron | 9.76–79.46 s, 0 overlaps | **9.7–79.8 s** (median 10.3 s, 19 take-offs near a landing), **0 overlaps** |
| S9 | Loss alarms; chain whole; turns; rate | 6 alarms (all false); 354.3 s; 37 / 0 / 0; 0.149 | **0 loss alarms** (no `drone_lost_detected`: 07 D146 holds in `uavsim`); chain first whole 354.6 s; turns 37 / 0 missed / 0 early exits; real-time factor 0.148 (3039.2 mission s in 342.2 wall min) |
| S10 | `formation.design` on board | 1.267 s | **1.242 s** |

**Sites against the plan's reach** (S17: ground truth read after the run, on the Mac; `reach_gt.py`): 9 of 10 inside on
this layout and 9 of 10 on B10's. Each miss sits in a far corner at the sweep's end, where the split chain's line is
shortest (here x ≤ 120.1 m at the row of marker 7). **Is 9 of 10 typical? Yes, estimate:** over 2000 layouts drawn with
the organisers' own placement code (`reach_layouts.py`, which first reproduces both flown layouts exactly), the plan
reaches **8.71 of 10 on average**: all 10 in 25.1 %, 9 in 36.8 %, 8 in 25.1 %, 7 or fewer in 13.0 %. So G1 (≥ 9 of 10,
mean over ≥ 20 seeds) is out of reach at `R_COMM` 50 for the split chain by geometry alone, before timing. That is a
fact for B04 and the report, not for B05 to fix. It is also a twin-against-`uavsim` gap to explain: the twin's 9.80
(B02, seeds 1–5) came from the twin's own layouts.

**For B04** (no autonomy change from B05): (i) S5's 10.24 m repeats B10's to the drone and second on a new layout, so
08 I34's diagnosis (velocity steps in the arm) is confirmed in `uavsim`. Its hop stayed at 47.77 m < 50: I34's promotion
rule (a hop past `R_COMM`) is not met. (ii) The plan's reach estimate above.

### 2026-11-19, worker, step 1 (07 D156)

**`cdawn/backends/uavsim/inject.py` is built** (code and tests on the Mac; no `uavsim` flight yet). It takes the control
panel's own messages (`{"cmd": ...}`, as `cdawn/server/app.py::Controller.command`), from a schedule file
(`--inject FILE`, JSON lines with mission time `t`) or a local endpoint (`--panel-port N`, `POST /command`, 127.0.0.1
only), applies them on the runner's tick and logs each as the twin's `disturbance` event (`inject_refused` otherwise):
- **switch off (`fail_uav`) through B04's path** (07 D145): radio silent at once (no beacons in or out, no packets),
  `Agent.switch_off` and `GCSBrain.switch_off`, the GCS's route handed to `Agent.switch_route` by the runner each tick
  (`switch_route_handed`), the agent flies `LANDING_OUT` and the pilot lands it with ArduPilot at the route's spot
  (`sortie_end` `how: landed_out`, `spot_err_m`); never armed again, no battery swap off the pad, no RTL. A D142
  `LANDING_OUT` drone goes through the same pilot path: nothing more was needed;
- radio off / on; `set_param` for bit-error rate, `R_COMM`, `R_SAFE` and `T_MAX_BATTERY` (each battery rescaled with the
  twin's floor rule); emergency region (the GCS gets the region; no site is placed, S17).

Tests: `tests/test_uavsim_inject.py`, 14 on the fake fleet in the pattern of `test_uavsim_runner_safety_log.py`; 13 of
14 fail against the runner before this change. On the fake
fleet the switched-off drone (link slot, on station) landed 0.0 m from its spot, more than 25 m from its pad, and never
launched again. **`verify_all` on the rebased code (`3cd4cac` + step 1): 399 passed, 1 skipped, every audit passes**
([`verify_all_step1_rebased.txt`](../../eval_results/uavsim_b05_20261119/verify_all_step1_rebased.txt)).

**Step 2 is set up** (files in [`eval_results/uavsim_b05_20261119/switchoff/`](../../eval_results/uavsim_b05_20261119/switchoff/)):
- **Commit:** B04's latest gate is now step 5's, `3ba35c5` (`main` `3cd4cac` = the same code plus two doc commits).
  Step 2 flies `3cd4cac` + step 1, the commit this step pushes.
- **The pairing with the undisturbed flight still holds (07 D153).** That flight flies `9907dca` (B04's S7 gate). The twin
  flight of the same case (fleet 20, seed 1, `R_COMM` 50, 20 min) on `9907dca` and on `3cd4cac` + step 1 writes the same
  events line for line; only the provenance line differs (`twin_switchoff_undist_{9907dca,3cd4cac}.json`: 10 of 10
  sites, connectivity 93.41 %, closest pair 25.0 m, longest sortie 1174.6 s, 0 hard-constraint events, all home). B04's
  step 5 changes act on an emergency or a bridge, and this case has neither.
- **The drone, chosen from the schedule before the flight** (`pick_victim.py` on the flight's own manifest):
  `ardupilot_iris_gimbal_16`, turn (entry) 17, switched off at **mission time 700 s**, on station in **link slot 3**,
  12 slots from the outboard end, 840 s of its turn left. Slot 1 was avoided: an entrant arrives there at a step boundary.
  The command: `inject_switchoff.jsonl`; the flight script: `b05switch_flight.sh` (fleet 20, `--seed 1734979148`).
- **Twin dry run** (`fly_twin_switchoff.py --entry 17 --t 700`: the twin's holder of the same turn, `uav_16`, through
  `Simulation.fail_uav`, the same D145 path), on `3cd4cac` + step 1 and on the old code: **the same events on both**
  (`twin_switchoff_3cd4cac.json`, `twin_switchoff.json`). Judged lost at 700.0 s (the GCS issued it); route at 701.0 s to
  (−295.4, −74.3); taken at 701.2 s; landed out at 715.8 s at its spot; its sortie 245.4 s. 0 hard-constraint events,
  closest pair 25.0 m, 10 of 10 sites, all home, longest sortie 1174.6 s; connectivity **80.86 %** against 93.41 %
  undisturbed. Two loss alarms that cleared in the same second (`uav_17` at 593 s, also in the undisturbed twin flight;
  `uav_13` at 1631 s).

**For B04: no spare bridged the hole in the twin** (`bridge_none` 83 times, no bridge ordered, on both commits). The
spare (`uav_19`) was ready on its pad. `bridge_probe.py` calls the GCS's planner at 712 s: it does return a bridge, but
one that would start at 1252 s, 552 s after the loss, and land at 2116 s. Meanwhile the spare has been handed the lost
drone's next turn (turn 36, at 1789.8 s, D118), so the GCS drops the bridge. That is B04's design (D144, D155); B05
changes nothing in it. Whether it is the right trade (a bridge from 1252 s against the next turn) is B04's call.

**Queued 2026-11-19 05:10 UTC** on the simulator machine: `e65d962` copied to `test/cdawn_b05step2` (with its `COMMIT`
file), and a waiter in the container starts `b05switch_flight.sh` 60 s after the undisturbed flight's log prints `ALL_DONE`
(that script ends with `uavsim down`), so the flights stay one at a time (07 D151). The undisturbed flight was at
mission time 2048 s at 05:01 UTC. Next: check its archive with B10's tools while step 2 flies.

### 2026-11-19, worker, step 3 prepared (07 D157); not flown

**Found before flying it:** the runner simulates each drone's companion computer and radio in-process. When the
evaluators stop a drone's SITL process, the runner kept stepping that drone's agent on its frozen telemetry, and its
beacons kept going out with its last position. So its neighbours would never hear silence, and step 3 could not test what
the brief asks. **Fixed in `runner.py` (07 D157):** a drone whose own autopilot sends nothing for 3 s of simulation time
(`uavsim.autopilot_silent_s`; the 2026-11-19 flight's link clocks spread at most 0.248 s) has failed as an aircraft. Its
agent and radio stop, it is not waited for at the end, and the GCS learns of it only from silence. The runner's clock now
blocks on the first drone that still answers: before, a stopped first drone would have ended the whole run with
`LinkStalled` after 30 wall s. `tests/test_uavsim_silent.py`: 5 tests, the first 4 fail without the change. On the fake
fleet the GCS judged the drone lost **10.8 s** after its autopilot stopped (`chain_neighbours_lost_it`, 3.2 s for the
runner's rule plus 8 s of radio silence), with no other alarm.

**Ready on the Mac, not yet on the machine** ([`silent/`](../../eval_results/uavsim_b05_20261119/silent/)):
- `kill_sitl.py`: runs inside the container beside a flight. It reads mission time from our runner's own log, waits until
  the drone is airborne if asked, and SIGKILLs only that drone's `arducopter` (matched by `--sysid` from the manifest and
  checked against the process's working directory). It logs every step.
- `b05probe_flight.sh`: the brief's first question (what Gazebo does with a drone whose autopilot has stopped). 4 drones,
  frontier mode, `ardupilot_iris_gimbal_1` killed once airborne after runner time 150 s. It reads the dead drone's pose
  from the archive, whether the world kept stepping, and whether the runner flew the other three.

Plan: fly the probe after step 2, then step 3 on fleet 20 on the same layout (`--seed 1734979148`), same drone and moment
as step 2 (`ardupilot_iris_gimbal_16`, link slot 3, mission time 700 s), so switch off and silent failure compare directly.
Step 3 flies the step 3 commit: the autonomy is still B04's step 5 gate (`3ba35c5`); only the runner differs.

**Queue changed 2026-11-19 07:35 UTC:** the probe flies first, then step 2 (one waiter in the container runs them one
after the other once the undisturbed flight prints `ALL_DONE`; 07 D151). The probe takes about 30 wall minutes
(estimate), and its answer lets step 3 be designed while step 2 flies its 6 hours. The probe flies `2b382ac` (copied
to `test/cdawn_b05step3`). Its runner times out at 2400 wall s, so a frozen world cannot hold up step 2 for long. The
undisturbed flight was at mission time 2970 s with 10 of 10 sites found and one drone airborne at 07:26 UTC.

### 2026-11-19, worker: the owed undisturbed flight checked; the silent-failure probe; step 3 restated (07 D161)

**The undisturbed flight on `9907dca`** (B04's S7 gate; fleet 20, `R_COMM` 50, `--seed 1734979148`, the layout step 2
reuses). Archive `cdawn_20261119T012240Z.tar.gz`, SHA-256 `31d5635d…3c966`, the same on both machines; B10's tools from a
worktree of `9907dca` ([`flight_9907dca/`](../../eval_results/uavsim_b05_20261119/flight_9907dca/)). `uavsim` throughout;
mission time = runner time − 23.096 s. **Every hard gate passes.**

| # | Gate or figure | Step 0 (`uavsim`, `affc43e`, 19 drones) | **This flight (`uavsim`, `9907dca`, 20 drones)** |
|---|---|---|---|
| H1 | Closest airborne pair ≥ 20 m | 25.00 m | **PASS: 25.00 m** (11 / 17 at 1243.2 s, between layers); next 25.00–25.07 m, all between layers |
| H2 | Every sortie ≤ 1200 s | 1161.47 s, 37 | **PASS: 1161.5 s**, 37 sorties, 0 over |
| H3 | Inside the fence | 23.02 m | **PASS: 22.94 m** (north); W 24.86, E 26.23, S 23.31 m |
| H4 | All on their pads within 1.0 m | 19 of 19, ≤ 0.08 m | **PASS: 20 of 20, ≤ 0.08 m** (the spare never flew) |
| H5 | Descent start → disarm ≤ 34.5 s | 26.32–26.88 s | **PASS: 26.27–26.95 s**, 37 of 37 |
| S1 | Reports inside 10 s | 9 of 9 | **10 of 10**, logged latency −0.032…0.172 s; images 91 of 92 inside the deadline |
| S2 | Sites found | 9 of 10 | **10 of 10** |
| S3 | Route to the mast | 93.3 % | **93.3 %** (35578.4 of 38127.1 airborne s) |
| S4 | Same-layer closest | 26.36 m | 26.37 m (an entrant beside slot 1's keeper, mission time 698.3 s) |
| S5 | Tracking max on station | 10.24 m (drone 9, 520.8 s) | **10.03 m, the same drone and moment** (drone 9, q 7.62, 520.9 s, sweep end); median 0.18, p95 0.98 m. Trigger 10.0 m: 0.03 m over |
| S6 | Longest hop on station; s over 50 m | 47.77 m; 0 s | 47.82 m (9 → 8, 520.9 s); 0 s |
| S7 | Acting interventions | 54 / 48 (before D152) | **12 logged / 9 acting** (station 8, home 1), 0 between scheduled points under 25 m: **07 D152 cuts them in `uavsim` too** |
| S8 | Apron | 9.7–79.8 s, 0 overlaps | 9.95–79.75 s (19 take-offs near a landing), 0 overlaps |
| S9 | Loss alarms; turns; rate | 0; 37 / 0 / 0; 0.148 | **2 false alarms** (`chain_neighbours_lost_it`: drone 11 at 1511.8 s after 25 s, drone 12 at 1587.8 s after 28 s, each cleared within 2 ms); 37 / 0 missed / 0 early exits; rate 0.14 |
| S10 | `formation.design` on board | 1.242 s | 1.399 s |

**The silent-failure probe** (`silent/`, code `2b382ac`, 4 drones, frontier mode; archive
`cdawn_20261119T080133Z.tar.gz`, SHA-256 `ab64af45…f3287`). `kill_sitl.py` killed `ardupilot_iris_gimbal_1`'s
`arducopter` (airborne, 69.6 m, relay task) at runner time 150.006 s. **The whole `uavsim` world stopped**: every drone's
clock stopped by 150.256 s, the pose log ends at 150.4 s for all four, and 30 wall s later our runner stopped
(`LinkStalled` on drone 0). The organisers' ArduPilot backend runs in lockstep (`sim_time: lockstep`); their own teardown
notes the plugin's lock-step wait only breaks on a signal (03 S67). Nothing fell, and D157's rule rightly never fired,
because simulation time stopped for every drone. Separately, the probe shows 2 frontier-mode loss alarms before the kill
(`silent_while_route_expected`, drones 0 and 2): frontier mode only, not the conveyor.

**Step 3 restated (07 D161).** Stopping a SITL cannot be flown or scored in `uavsim`: it freezes every drone, for any
team (S67). What step 3 asks, the chain noticing a drone from silence alone, is covered three ways instead:
(a) the D157 rule on the fake fleet (judged lost 10.8 s after the autopilot stopped);
(b) the twin's `fail` (the same detection code, D146);
(c) in `uavsim`, the panel's `radio` off on a link drone on station: the drone goes silent to the others while
    ArduPilot keeps flying it, so the chain's detection is measured in the scored world without freezing it.
(c) flies in a later `uavsim` flight. The wreck question (a drone falling through the line) does not arise in `uavsim`.

### 2026-11-19, worker: B04 review F1 fixed (07 D164), before the combined flight

The user (relaying B04) moved F1 to before the combined flight. **A sweep turn is no longer heard late.** The cause was
three things, found by tracing the twin:
1. Plans were re-sent only every 10 s, because the turns were not in the plan's signature.
2. Telemetry arriving late made a cut-off drone look heard.
3. The line outboard of a lost link drone has no route.

The GCS now:
- sends a new turn to every drone that same cycle;
- sends it only if every airborne drone not judged lost has telemetry *sent* within 6 s, and a route to the mast by the
  schedule (lost drones taken out) at some second before the turn;
- otherwise holds the mark, retries it each cycle, and drops it once a turn would no longer bring the region under a
  footprint sooner.

**Gate PASS** ([`eval_results/b05_f1_20261119/`](../../eval_results/b05_f1_20261119/README.md)): 30 twin flights, late
hearings 86 → 0, 0 hard-constraint events, all home; check set identical; verify_all 410 passed. Cost: emergency response
+8.0 s in two flights and +4.8 s in one.

The reviewer's three cases are in 07 D164:
- (a) a long silence: turns wait or are dropped, never later than the sweep itself;
- (b) drones on their pads, taking off or entering are never waited for; an entrant out of the mast's range rightly is;
- (c) a GCS-only restart: not possible in either simulator, explained, not fixed.

Next: the combined `uavsim` flight in the hard order (radio off on a link drone about 450 s, emergency about 600 s, the
bit-error window, the `T_MAX_BATTERY` drop last), dry-run in the twin first.

### 2026-11-19, worker: B06's logging request (U13) built, 07 D166; the simulator machine's flight plan

**B06's U13 request (a)–(g), landed in `runner.py::_log_state`, logging only (07 D166):**
- `topology.links`: `[a, b, delivery ratio of a 256 B packet, on the route tree]`, as the twin's console lists them;
- `topology.network`: `net.summary()`;
- `topology.queued`: the store-and-forward count;
- `topology.params`: `live.snapshot()`, plus `gcs_up` (always true: the runner has no GCS outage);
- `state.drones[n].slot`: `slot_of(n)`;
- `topology.feasibility`: the line the GCS flies;
- `state.drones[n].yaw`: the autopilot's heading, ENU rad.

Feasibility comes from `relay.feasibility_of` on the line already designed (`gcs.turns.s`), recomputed only when that
line changes. Running the analyser again would stall the runner 1.2–1.4 s while ArduPilot flies on.

`tests/test_uavsim_console_log.py` (3 tests): the same fake-fleet flight with and without these fields writes the same
events, in the same order, with the same values, apart from the fields. It reaches `uavsim` with the next code copied
to the machine (the combined flight).

**Step 2 in `uavsim`, first read (the flight is still running):** `ardupilot_iris_gimbal_16` was switched off at mission
time 700.2 s in link slot 3. The GCS judged it lost at once (`switched_off`), and the route was handed over 1.1 s later.
ArduPilot landed it on open ground 0.01 m from the route's spot at mission time 738.2 s (sortie 267.8 s, 110.3 m from
its pad). The full check follows when the flight ends.

**Flight plan on the simulator machine** (one flight at a time, 07 D151; a fleet-20 flight takes about 6.5 wall h with
start-up and checks, estimate). The user starts runs from the campus network; a waiter in the container chains them.

| When (2026) | Flight | Code |
|---|---|---|
| Thu 19 Nov, to about 14:00 UTC | Step 2, switch off (flying) | `e65d962` |
| Fri 20 Nov | The combined flight (B04's order: radio off on a link drone about 450 s, emergency about 600 s, then the bit-error window, `T_MAX_BATTERY` drop last), after its twin dry run | `main` with F1 (D164) and U13 (D166) |
| Sat 21 – Sun 22 Nov | Step 4: `--schedule-only` at fleet 4 and 24, `R_COMM` 75 and 100, one short flight each (W9.2); the one-command start | the same |
| **Mon 23 – Tue 24 Nov** | **B06's proof flight, booked**: started by B05 with `--panel-port`. B06 sends the one command it names here first (e.g. radio off for one drone); no other command goes into a B05 flight | the latest `main` |
| Wed 25 – Fri 27 Nov | Step 5, hand-in on the frozen commit: three undisturbed at fleet 20, `R_COMM` 50, fresh layouts; one switch off (step 2's command); one bit-error flight. Twin on the same commit | the frozen commit |
| Sat 28 Nov | Step 6, clean rehearsal: a fresh container, the runbook only | the frozen commit |

### 2026-11-19, worker: HAND-OFF (session closed for context; committed with the next section)

**Uncommitted in this worktree** (`cdawn_b05`, branch `b05`, on top of `7c9d580` = origin/main at hand-off):
`cdawn/autonomy/bridge.py`, `agent.py`, `gcs.py` (the apron fix) and `eval_results/uavsim_b05_20261119/combined/`
(the combined flight's schedule, its twin driver and dry runs). Do not commit `combined/twin_logs*` (they hold local
paths) or `switchoff/twin_logs*`.

**The combined `uavsim` flight (user chose option A, 2026-11-19).** The schedule is
`combined/inject_combined.jsonl`. It follows B04's hard order on `--seed 1734979148`, fleet 20, `R_COMM` 50:

| Mission time | Command |
|---|---|
| 460 s | radio off, `ardupilot_iris_gimbal_13` (link slot q 2.5) |
| 630 s | emergency at (0, 200); straight on reaches it in 167.5 s, a turn in 31.0 s |
| 700 s | radio on |
| 850–1000 s | bit-error rate 1e-3 |
| 1250 s | `T_MAX_BATTERY` 20 → 15 min |

Twin dry run: `combined/fly_twin_combined.py`, with `--tmax-t`, `--tmax-min` and `--only-drop` to vary the drop.

**Bug found by the dry run, fixed, not yet gated.** A `T_MAX_BATTERY` drop re-plans the apron landings (`with_tmax`),
but a bridge (D144) in flight kept its route, checked only against the old schedule. Two landings then shared
neighbouring pads: 19.9 m < `R_SAFE` 20 in the variant 17 min at 1150 s (spare `uav_19` against `uav_14`).

The fix (07 D175, to write): `bridge.recall(s_new, r, t_c, owner)`, computed identically by the spare
(`agent._conveyor_tmax`) and by the GCS (`gcs._conveyor_tmax`):
- not launched: the order is dropped;
- out to the hole or over it: it leaves now at the cruise layer;
- descending: unchanged;
- otherwise: it descends at the first apron gap the new schedule leaves, before its battery limit.

`plan`'s clearance check is moved into `bridge._Check`, logic unchanged (`tests/test_bridge.py` 10 of 10 pass).
Re-flown variants (base 15 min at 1250 s; at 1150, 900 and 1200 s; 17 min at 1250 and at 1150 s): 0 hard-constraint
events, closest pair 25.0 m (1200 s: 23.38 m, a different pair, the same before the fix), no late turn.

**Restated gate for battery-drop flights (user, option A):** every drone home or landed at its D142 spot, none flat,
none overtime, 0 hard-constraint events. It holds in all six variants: the 2–4 drones not home are exactly the D142
land-outs, 0.0 m from their spots. The drop alone (`--only-drop`) lands the same drones out, so the land-outs are the
drop's own.

**Open before committing:**
1. With the drop at 900 s, `recall` found no clear descent (`clear: False`) and fell back to the earliest
   descent (945 s). The flight still kept 25.0 m. Cause: 573 of about 650 candidate descents fail at their first
   sample against a take-off or landing column on a pad within 25 m (pads 6 m apart; the unwind lands one drone about
   every 40 s with a 36.5 s budget, so the apron is almost never clear by the column rule). Decide: a better fallback
   (the candidate with the fewest or latest conflicts), or waiting longer at the cruise layer.
2. Unit tests for `recall`: dropped order, leave over the hole, unchanged descent, a clear gap found, agent and GCS
   agree.
3. B04's twin gate on the fix: the final batch's bridge and drop profiles (`fail1`, `relay_loss`, `drop_rot900`,
   `drop_rot1200`, `combined` at 50 and 100, varied seeds 1–5) against `7c9d580`; then the check set (should be
   identical: no flight in it has a bridge in flight at a drop?) and verify_all.
4. Write 07 D175 (the recall, the restated gate) and 06 rows. Commit, fetch and push (another session may push: take
   the next free D# at commit time).
5. Then copy the code to the machine and fly the combined flight after step 2 (07 D151).

**Simulator machine at hand-off:** step 2 (switch-off, `e65d962`) was flying, ending about 14:00 UTC 2026-11-19.
Collect its archive to `../uavsim_runs/`, check SHA-256, run B10's four tools from a worktree of `e65d962` (as for
`flight_9907dca/`), and fill step 2's report: the drone's route and spot against plan, its closest approach while
airborne, when it was judged lost, whether a spare bridged, connectivity in the hole, D121 recovery; beside the twin.
**Flight plan and B06's booked proof flight (Mon–Tue 23–24 Nov):** the table above.


### 2026-11-19, worker: the recall fix gated (07 D175), step 2 checked, the combined flight flying

**The fix (07 D175, `9c1bffc`).** `bridge.recall` as the hand-off describes, and when no apron gap is clear the spare
lands on a free D142 open-ground spot on a checked route (the option that cannot break a hard constraint); the earliest
pad descent, logged `clear: false`, only if no spot works. With the drop at 900 s it now finds spot (-299, -150), clear.
**Found on the way, on the code before:** `land_out.plan` sent two given-up drones to one spot (in the 900 s dry run
`uav_14` landed at (-299, -225) at 950.2 s and `uav_9` on it at 970.2 s); the twin's checks skip drones on the ground, so
it showed no event. A spot within `R_SAFE` + buffer of one already taken is now refused, also for switch-off routes.
10 new tests (`tests/test_bridge_recall.py` 5, `test_land_out.py` 4, `test_switch_off.py` 1), each failing on the code
before; the open-ground test also fails with a pad-only fallback.

**Twin gate** (`eval_results/b05_recall_20261119/`, B04's final batch's five profiles × `R_COMM` 50, 100 × seeds 1–5,
fleet `fleet_needed` + 1, 50 flights on the fix and 50 on `7c9d580`, read from the flights' logs by `analyse_gate.py`):

| | fix | `7c9d580` |
|---|---|---|
| hard-constraint events | 0 | 0 |
| drones not home and not within 1 m of their own D142 spot | 0 | 0 |
| land-outs within `R_SAFE` of another land-out | **0** | **5** (4 at 0.0 m: two drones on one spot; 1 at 19.1 m) |
| late sweep turns | 0 | 0 |
| gate | **PASS** | FAIL |

No flight of the batch has a bridge in flight at the drop (0 recalls); the recall is exercised by the combined flight's
dry runs (below) and the unit tests.

**Step 2 in `uavsim` (`e65d962`), checked** (`eval_results/uavsim_b05_20261119/README.md`, `switchoff/flight_e65d962/`;
archive SHA-256 `a8eb51df…0fd26f94`): H1 24.38 m, H2 1162.01 s, H3 ≥ 23.54 m inside the fence, H4 19 of 19 on their pads
within 0.07 m and `gimbal_16` 0.03 m from its spot, 10 of 10 sites, 9 of 10 reports inside 10 s. The switched-off drone
was judged lost at once, routed 0.9 s later and on the ground 15.1 s after the switch-off (mission time 715.3 s, sortie
240.5 s; twin 715.6 s, 245.4 s); closest airborne neighbour after the switch-off 35.46 m. No spare bridged (as the twin
said); route to the mast 74.2 % of airborne time (93.3 % undisturbed); 07 D121 recovery never. **Correction:** the first
read above ("mission time 738.2 s, sortie 267.8 s") was the runner's clock.
**Found: the runner stalled 10–21 s four times after the switch-off**, each ending at or near a bridge search
(`bridge_none`). In the twin one `bridge.plan` call for this case takes 176–218 s of wall time on the loaded Mac and returns a route the GCS refuses (`switchoff/bridge_time.txt`): the search is the likely cause. ArduPilot flew on: false loss alarms for four drones on their pads,
`gimbal_1`'s entry 21 missed, the safety layer acting 304 times (9 undisturbed), two landings of 56.87 and 66.27 s, and one
take-off climbing 10.96 m from a neighbour landing 12 m away (never both more than 1 m up). No hard-constraint event, but
the margin was the stall's. The combined flight runs the same search (radio off at 460 s). **Proposed fix (not built):**
search for a bridge once per loss and off the runner's loop, or bound its time; a `uavsim` runner must never block.

**The combined flight is flying**: code `9c1bffc` (origin/main `ab3992f` plus the fix; pushed as `03cb9af` on B06's later commits, which touch only the console, with the decision renumbered D170 → D175 in 13 comment lines: the same autonomy) copied to the machine as
`test/cdawn_b05comb` with a `COMMIT` file, `combined/b05comb_flight.sh` (copy of the switch-off script with `--inject
inject_combined.jsonl`), started 16:23:35 UTC 2026-11-19, schedule check passed (15 slots, `fleet_needed` 19, split).
It does not log B06's link distance (07 D169's request): that goes into the next code copied to the machine.

| When (2026) | Flight | Code |
|---|---|---|
| Thu 19 Nov 08:07–15:00 UTC | Step 2, switch off: **done, checked** | `e65d962` |
| Thu 19 Nov 16:23 – Fri 20 Nov 00:52 UTC | The combined flight: **done, checked** (2026-11-20 below) | `9c1bffc` |
| Fri 20 Nov 00:53–07:37 UTC | The switch-off re-flight with 07 D178: **done, checked** (below) | `8815fa2` |
| Sat 21 – Sun 22 Nov | Step 4: `--schedule-only` at fleet 4 and 24, `R_COMM` 75 and 100, one short flight each | the latest `main` |
| **Mon 23 – Tue 24 Nov** | **B06's proof flight, booked**: started by B05 with `--panel-port`, B06's one command (radio off for one search-slot drone) | the latest `main` |
| Wed 25 – Fri 27 Nov | Step 5, hand-in flights on the frozen commit | the frozen commit |
| Sat 28 Nov | Step 6, clean rehearsal | the frozen commit |

### 2026-11-20, worker: the runner stall fixed in the twin (07 D178); the switch-off re-flight next

**Cause, measured** (`eval_results/b05_stall_20261120/`, twin, step 2's case: fleet 20, `R_COMM` 50, entry 17's drone
switched off at 700 s, on `c5acba9`): every 10 s GCS step after the switch-off took 44.6–91.9 s wall, all of it in
`bridge.plan` called from `gcs._conveyor_bridges` (one search 180 s); 99 % of its samples were the landing loop, which
re-checked the whole wait over the pad for each of 68,138 descent times. At `uavsim`'s 0.14 real time, about 140 s wall
is about 20 s of simulation: the 10–21 s gaps of step 2.

**Fix (07 D178), exact.** The landing loop (and `recall`'s pad descent) checks each waiting sample once, in order, and each
descent column once; a scheduled drone back on its pad is taken as on its pad without `where`; `where` and the
relay-layer conflict check are memoised per sample within one search. Not moved off the runner's loop or time-bounded:
those would change when or whether a bridge is found. The runner logs `runner_slow_step` (`part`, `wall_s`, `sim_s`)
for any GCS or agent step over `SLOW_STEP_S` = 1.0 s wall (logging only).

| Check (twin, macOS arm64) | Result |
|---|---|
| `xcheck.py`: new `plan` / `recall` against `c5acba9`'s | **53 of 53 identical** (35 `plan`, 18 `recall`); slowest new search 2.34 s, old 134.8 s |
| `time_steps.py`: GCS steps after the switch-off | **1.3–2.0 s** wall (were 44.6–91.9 s); 0.6 s later (were 2.6 s) |
| `tests/test_bridge_search_cost.py` (new, 4 tests) | passes; fails on `c5acba9` (717,854 / 488,605 / 242,164 separation checks against a bound of 20,000; now 9,063 / 5,473 / 3,244) |
| B04's gate flights (`fly_b05gate.sh`, 50) on `c5acba9` and on the fix | **all 100 logs event-identical** apart from provenance and wall-time fields; 19 bridges flown, 2,011 searches with none (`gate_diff.txt`) |
| B02's check set (17 flights) on both | **tables identical**, all 34 logs event-identical (`checkset_diff.txt`) |
| `python tools/verify_all.py` | PASS, 470 passed, 1 skipped |

Not yet shown in `uavsim`. Done there means the switch-off re-flight logs no `runner_slow_step` over a few seconds and
no state gap over 3 s after the loss.

**Next, in this order:** check the combined flight (`9c1bffc`) when it ends; copy the pushed `main` to the machine and
fly the switch-off again with the fix; then, before the freeze (Wed 25 Nov), B06's request in `460ba36` (packet loss and
cutting a link as commands, the fixed-role baseline, file-name provenance) and 07 D169's link-distance logging; step 4
on Sat 21 – Sun 22 Nov. B06's proof flight on Mon 23 – Tue 24 Nov stays booked.

### 2026-11-20, worker: the combined flight checked; the switch-off re-flight flying

**The combined flight** (`9c1bffc`, `eval_results/uavsim_b05_20261119/combined/flight_9c1bffc/`, archive SHA-256
`aa27dbc8…9224de2`, the same on the machine and the Mac; the README section "The combined flight on `9c1bffc`" has every
file and command). Fleet 20, `R_COMM` 50, `--seed 1734979148`; radio off for link drone `gimbal_13` 460–700 s, emergency
630 s, bit-error rate 1e-3 850–1000 s, `T_MAX_BATTERY` 15 min at 1250 s (mission times).

| Check | Twin dry run (`_r9c`, seed 1) | `uavsim` |
|---|---|---|
| H1 closest airborne pair | 25.0 m | **24.94 m** (`gimbal_11` returning / the spare descending, 11 s after the drop) |
| H2 sorties | longest 1082.4 s; 5 tolerated over the dropped limit | longest 1070.5 s; none over 1200 s; **5 over the dropped 900 s, the same five drones** (airborne 845–985 s at the drop) |
| H3 fence | — | **9.29 m inside** (west; `gimbal_11`); ≥ 22.9 m elsewhere |
| H4 home | all home or on their spots | 16 of 16 within 0.04 m; 4 land-outs on their own spots within 0.019 m |
| H5 landings | — | 28 conveyor landings pass; **the spare's recalled landing 41.9 s** from scheduled descent to disarm, over the 34.5 s tripwire, inside its own 49 s (from 70 m) |
| Bridge (D144) | ordered, launched | ordered and taken at mission 469.4 s, launched at 766.0 s |
| Recall at the drop (D175) | pad descent, clear; spare = GCS | **pad descent, clear; spare = GCS**; on its pad 0.01 m off |
| Land-outs | 4 at (−299, −100 … −175), 25.0 m apart | **the same 4 spots, 25.0 m apart** |
| Runner gaps | — | 2.0 s and 2.64 s at the drop; none over 3 s |
| Connectivity; sites | 0.8284; 9 of 10 | 0.8264; **5 of 10** |

**H5, for review.** The gate as written ("no landing over 34.5 s from its scheduled descent start to ArduPilot's disarm")
is broken by the spare's landing. The 34.5 s tripwire was set for the conveyor's descents from 45 m. The spare descends from
its bridge layer, 70 m, on a route with 35.9 s of descent and a 49 s landing budget that `bridge.recall` checked clear.
B10's tools skip the spare (it is not in the schedule). I have not restated the gate. A height-scaled tripwire, or a lower
bridge layer, is the reviewer's or B04's call. No archive with this landing is a hand-in candidate, and this flight's code is not the
hand-in code.

**Found, not fixed:**
1. **The drop stalls the runner.** Every drone replans the unwind, its land-outs and the recall in one runner step: 14 s
   wall in the twin on the same case, the same on `8815fa2` (`eval_results/b05_stall_20261120/time_drop*.txt`). In
   `uavsim` that was 2.0 + 2.64 s with no command. `gimbal_11`, flying home at about 10 m/s on a velocity setpoint,
   passed its pad by 29.6 m. That one pass set both H1 (24.94 m) and H3 (9.29 m). D178's `runner_slow_step` will log it from now on.
2. **After the drop no line flies** (`conveyor_tmax`: `n_line` 0, in the twin too). Five of this layout's ten markers
   appear 133–550 s after the drop and were never searched; the twin's sites all appear earlier.
3. Markers 0, 4 and 8 were reported 100–187 s after detection, all at radio-on: likely held behind the silent link
   drone.
4. `battery_fault_detected` for 12 drones within 9 s of the drop, with no fault injected; no command changed.

**The switch-off re-flight is flying**: `main` at `8815fa2` copied to the machine as `test/cdawn_b05stall` with a
`COMMIT` file, `eval_results/uavsim_b05_20261120/switchoff_8815fa2/b05switchfix_flight.sh` (step 2's script with that
code and output name; the same `--seed 1734979148`, `inject_switchoff.jsonl`), started 00:53:20 UTC 2026-11-20. Done
means no `runner_slow_step` over a few seconds and no state gap over 3 s after the loss.

**Next:** check the re-flight; then, before the freeze (Wed 25 Nov), B06's request in `460ba36` (packet loss and cutting a
link as commands, the fixed-role baseline, file-name provenance) and 07 D169's link-distance logging, not started; the
three findings above go to review with this note; step 4 on Sat 21 – Sun 22 Nov; B06's proof flight Mon 23 – Tue 24 Nov
stays booked.

### 2026-11-20, worker: the switch-off re-flight checked, the stall gone in `uavsim` (07 D178)

`8815fa2`, step 2's case (`eval_results/uavsim_b05_20261120/switchoff_8815fa2/`, archive SHA-256 `89b0af82…a34ca9bb`, the same
on the machine and the Mac). **Done criterion met:** after the loss the largest runner gap is 1.37 s (step 2: 10.2–21.1 s),
none over 3 s; 26 `runner_slow_step`, all the GCS's bridge searches, 1.01–3.41 s wall, none costing simulation time.

| Check (`uavsim`) | Step 2, `e65d962` | Re-flight, `8815fa2` |
|---|---|---|
| H1 / H2 / H3 | 24.38 m / 1162.01 s / ≥ 23.54 m | **25.01 m / 1162.01 s / ≥ 23.42 m** |
| H4 / H5 | all home, spot 0.03 m / two landings 57 and 66 s | **all home, spot 0.05 m / ≤ 27.94 s** |
| False loss alarms, missed turns, safety acting | 4, 1, 304 | **0, 0, 14** |
| Route to the mast; sites inside 10 s | 74.2 %; 9 of 10 | **81.3 %; 10 of 10** |

W2.3 stays ◐ (the reviewer marks it). **Next:** the combined flight's three findings go to review (H5's tripwire for the
spare's 70 m landing; the drop's 14 s replanning step with a drone overshooting its pad; no line after the drop). Then,
before the freeze (Wed 25 Nov), B06's request in `460ba36` and 07 D169's link-distance logging, not started; step 4 on
Sat 21 – Sun 22 Nov; B06's proof flight Mon 23 – Tue 24 Nov stays booked. The simulator machine is free.
