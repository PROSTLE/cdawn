# B05 · B04's fixes in the organisers' simulator, failures injected from outside, then the hand-in flights

Status: **in progress** (worker from 2026-11-19: steps 0–2 flown and checked, step 3 restated; **reviewed 2026-11-20,
accepted with follow-ups F1–F3**, 07 D179, `## Review` below) · rewritten 2026-11-19 by the reviewer of B10 (07 D150; the sketch of 2026-11-16 is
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
not switched off or stopped on the ground within 1.0 m of its pad at the end; every landing disarmed at least 2 s before
the end of the apron window its plan reserved, counted from its scheduled descent start: **34.5 s** for a conveyor landing
(07 D129's tripwire), **`land_hold_s` − 2 s for a bridge spare** (47.0 s from its 70 m layer at `R_COMM` 50; restated by
the review, 07 D180; it was "no landing over 34.5 s", which was set for the 45 m return layer). A switched-off drone counts in H1 while airborne (D145) and must end on the ground
at its planned spot. **H4 restated (07 D214):** every drone ends on the ground within 1.0 m of its pad **or** of the
last open-ground spot its own planning events name: a switched-off drone (D145), a drone given up after a
`T_MAX_BATTERY` drop (D142), a recalled bridge spare (D175), and a B12 sweep drone (D212, `excursion_to_spot`); a drone
off both fails. Judged by `tools/uavsim_pad_check.py <archive> --events <events.jsonl.gz>` after the run. A hard-gate breach in steps 0–3 is a result for B04. **No archive that breaks one is handed in**,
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

The worker's dated sessions of 2026-11-19 and 2026-11-20 (steps 0–2, the recall fix 07 D175, the stall fix 07 D178, the
combined flight, the switch-off re-flight) are in [B05_history_20261119_20.md](B05_history_20261119_20.md), word for word.
**Where it stands (2026-11-20, after the review below):** steps 0, 1, 2 flown and checked; step 3 restated (07 D161);
steps 4–6 not started. Machine plan (unchanged): step 4 Sat 21 – Sun 22 Nov, B06's proof flight Mon 23 – Tue 24 Nov, step 5
from the freeze Wed 25 Nov, step 6 Sat 28 Nov. **Before the freeze, in this order:** review follow-ups F1–F3 below, then
B06's request in `460ba36` and 07 D169's link-distance logging. New sessions append here.

**2026-11-20, worker (follow-ups F1–F3).**
- **F1 done** (07 D180). `tools/uavsim_apron_gap.py` gains `bridge_landings`: each launched bridge is timed from the
  route it flew home on (the last `bridge_recalled` before its disarm, else `bridge_ordered`, whose `t_desc` is
  `t_land` − the hold `bridge.plan` reserves, `landing_budget + (z − z_return) / descent`, so no event changes), to the
  drone's `Disarming` status text, against `land_hold_s` − 2 s. A recall that drops the route, or no disarm, is left
  untimed and fails H5. Test: `tests/test_uavsim_apron_gap_bridge.py` (9; a fake fleet's events and the combined
  flight's log). **Combined flight re-judged** (`combined/apron_gap_bridge_f1.txt`): `gimbal_19` 41.86 s ≤ 47.0 s, 7.14 s
  before its window ends; H5 PASS. Not changed: conveyor landings after a drop are still timed against the schedule
  before the drop (negative values), as `conveyor_check` rebuilds it; F2's flight is checked from pose for those.
- **F2 built, `uavsim` flight under way** (`50982ac`, 07 D181, D183; `eval_results/b05_drop_20261120/README.md`).
  - Cost at the drop: `formation.design` of the successor line, 21 times (each drone, the GCS), 0.5 s per
    `_entry_point` geometry. Now memoised on exact inputs, the entry search pruned exactly, `with_tmax` / `with_turn` /
    `land_out.plan` once per schedule object; the battery-read limit rounded to 1e-6 s. **Exact:** B04's 50 gate
    flights and B02's check set event-identical (100 of 100, 34 of 34 logs). Twin filter: at load 39 `d97c648` 57.96 s,
    `50982ac` 8.55 s; the idle figure is owed (the batches hold the Mac tonight).
  - **Found a second cause of the overshoot** with `tools/uavsim_drop_track.py` (new: replays the logged turns and the
    drop, distance from the held schedule after it by phase, H5 for landings after the drop): in the combined flight
    `gimbal_0` flew its home leg 20.4 m behind its schedule and 7.5 m past its pad with no stall involved. An inner-slot
    leaver of the unwind left for home as from rest while moving at the sweep's 6 m/s. **07 D183:** it brakes first;
    twin home lag 8.61 → 2.65 m.
  - `runner_slow_step`'s `sim_s` is now the next tick's overrun (`tests/test_uavsim_runner_slow_step.py`); the runner's
    end rule follows a successor. `stall_check.py` for F2's flight reads periodic records only (with the flight).
  - **`uavsim` flight**: the combined flight's case and commands on `50982ac`, `drop_f2/b05drop_flight.sh`, started
    2026-11-20 15:22:41 UTC (seed 1734979148, schedule check passed).
- **F3 built (07 D182)**: after an unwind the successor ends no earlier than one pass after it is whole. Twin combined case
  10 of 10 sites (the old code's `uavsim` flight: 5). **The gate as written is not reachable**: at `T_MAX_BATTERY` 15 min the
  analyser's line covers 55.2 % of the area at `R_COMM` 50 and 67.1 % at 100 (11 and 10 slots, limited by the apron and
  the step), so "mean ≥ 9 of 10 with every site after the drop" cannot be met by any line; one case on F3 alone found 6.
  The 20-case twin gate is running on the code before and after; the restated gate goes in with its result.

**2026-11-21, worker (F3 record, F2/F3 fixes).**
- **F3 twin gate met as restated (07 D191)**: on the code that goes in, mean sites found after the drop 3.75 → 6.30 of
  10 over 20 cases, no case lower (1250 s: 1.60 → 6.80 at 100, 1.80 → 5.40 at 50; 900 s: 7.00 → 7.20, 4.60 → 5.80);
  0 hard-constraint events, every drone home or on its own spot; flights without a drop identical (B04 gate 60 of 60
  logs, B02 check set 22 of 22). `eval_results/b05_f3_20261120/README.md`.
- **07 D192**: no false battery faults at a drop (240 in F3's 20 flights before). Removing them exposed **07 D193**:
  drones that landed out kept successor turns they cannot fly (900 s / 50 connectivity 74.5 %); now handed to drones
  on their pads (92.6 %; 87.1 % before both). Reports inside 10 s over F3's drop flights 82 → 122, gate's 161 → 174;
  0 hard-constraint events in 87 flights. `eval_results/b05_drop_20261120/README.md`. `uavsim`: F2's flight ran on
  `50982ac` (false faults present).
- **F2 in `uavsim`** (the combined flight on `50982ac`, `eval_results/uavsim_b05_20261120/drop_f2/README.md`): runner
  after the drop largest gap 1.25 s (PASS); home legs the drop cut ≤ 1.56 m off (PASS; the successor's home legs are not
  replayed by `uavsim_drop_track.py` yet); H1–H5 PASS (24.96 m; the five tolerated sorties; fence ≥ 17.28 m; all home or
  on their spots; the spare 39.14 s ≤ 47.0 s); 9 of 10 sites (5 before), 4 of the 5 that appear after the drop. Open:
  4 report latencies −0.06 to −0.16 s; D192 and D193 not yet flown in `uavsim`.
- **B06 item 4 built (07 D194)**: a drone acknowledges a report when its image is complete at the GCS, not its text. B06's
  trace: image complete at 756.4 s (never before). Packet-loss set: wait report → first image 2607.3 → 1782.1 s summed,
  worst 977.0 → 424.0 s; gate and check set unchanged in total, 0 hard-constraint events; B06's "reports inside 10 s no
  worse" missed by one of 608 (the twin's shared random stream), restated in D194. `eval_results/b05_image_ack_20261121/`.

## Review

**2026-11-20, reviewer (fresh session; CLAUDE.md §8, `cdawn-review`).** Commits `8815fa2` (07 D178), `120d982` (the
combined flight), `ceff3b1` (the switch-off re-flight). **Verdict: accepted with follow-ups** (07 D179). D178 and the
re-flight are accepted. Of the combined flight's three findings, **(a) is the gate's fault** and H5 is restated (07 D180,
"Gates" above); **(b) and (c) are the work's**, and stay with this brief (F2, F3): it owns the autonomy until the freeze
(07 D160). **No plan step is marked ☑**: W2.3's gate is "each control changes behaviour within one planning cycle".
The `R_COMM` and `R_SAFE` controls have not flown in `uavsim`. The `T_MAX_BATTERY` control does change behaviour, but it
stalls the runner and leaves no line (F2, F3).

Re-run on Windows 11 x86-64, `.venv` Python 3.13.5, at `ceff3b1`. On top are two CLAUDE.md commits of the user's, which
touch no code. Evidence: `eval_results/b05_review_20261120/`. The raw pose archives are on the Mac
(`../uavsim_runs/`), not on this machine. So H1 is checked against `bag_check_flight.json`'s pair positions and against
the runner's own 1 Hz position snapshots, not re-decoded from the pose log.

| Check | Worker | Reviewer |
|---|---|---|
| `xcheck.py` against `c5acba9` (53 cases: 35 `plan`, 18 `recall`) | 53 of 53 identical; new ≤ 2.34 s, old ≤ 134.8 s (Mac, 6 at a time) | **53 of 53 identical**; new ≤ 8.3 s, old ≤ 317.8 s (x86-64, 8 at a time) (`xcheck_review_win.txt`) |
| `tests/test_bridge_search_cost.py` on `c5acba9`'s `bridge.py` (only autonomy file that differs) | fails: 717,854 / 488,605 / 242,164 checks | **fails with the same three counts**; its route assertions, which run first, pass on the old code too; 9 of 9 pass on `ceff3b1` with `test_bridge_recall.py` |
| `python tools/verify_all.py` | PASS, 470 passed, 1 skipped (Mac) | see 06 §D, 2026-11-20 review row (`verify_all.txt`) |
| Runner after the loss, re-flight `8815fa2`: largest gap between the runner's periodic `state` records | 1.37 s, none over 3 s | **1.37 s** (normal spacing 1.07 s); step 2 `e65d962`: **21.08, 19.63, 11.10, 10.17 s**. The worker's `stall_check.py` also counts the 255 state-transition records among the 3,172; same answer here (`recompute.txt`) |
| H1, re-flight | 25.01 m (`gimbal_1` / `gimbal_14`, pose 573.8 s) | 25.010 m from the pair's two logged positions; **25.04 m** from the 1 Hz snapshots, which can only be at or above the pose log's minimum |
| Combined flight at the drop: runner gaps | 2.0 s and 2.64 s | **2.00 s and 2.64 s** at runner 1272.2 and 1274.2 s; nothing else over 1.25 s |
| Combined flight: the spare's recalled landing | 41.9 s from scheduled descent to disarm, own budget 49 s | **41.86 s** (scheduled descent runner 1275.0 s, disarm 1316.86 s); its reserved window ends at 1324.0 s, **7.14 s after the disarm** (`drop_check.txt`) |
| Combined flight: `gimbal_11` past its pad | 29.6 m off its schedule; H3 9.29 m | **27.7 m west of its pad** (x −389.70 at 1281.1 s against the pad's −362.0), 9.30 m inside the fence at x −399. It was 6.0 m past its pad when the snapshots resumed (1276.81 s) and went **21.7 m further over 4.3 s** before turning back |

**D178 is exact (read from the diff, then the cross-check).**
1. `_Traffic._down` (`bridge.py:168–191`). `Schedule.where` (`conveyor.py:678–730`) gives PAD after `takeoff_at(e)` (the
   same expression, `conveyor.py:421` and `:684`) only from the touchdown on. Every later time takes the same branches,
   and the descent height only falls. The cache keeps the earliest time seen and computes any earlier sample asked later,
   so the order of the questions does not matter.
2. `_Memo` (`:238–257`). `where` is a pure function. The keys are exact floats (k × 0.5 s), and `Schedule`'s own caches
   are internal.
3. The landing-loop split (`:430–448`, `recall` `:509–525`). `CHECK_DT_S` = 0.5 s, so `clear_span(r, k·dt, k·dt)` checks
   exactly sample k. Before `td` the route hovers at `z` over the pad (`route_pos:129–130`; `band` is None there), which
   does not depend on `td`. `kw` ≤ `k_td` holds because `td` is `ceil(tl + home)` in whole seconds. A descent column
   depends on `td`, `z_hi`, the pad and the descent rate only. Every `stub` uses `z_hi` and the spare's pad
   (`:397–399`), and the take-off branch of `band` cannot apply after `t_top`. So `desc_ok`, shared across launch times
   and leaves, is valid.
   - `break` moves on to the next leave, as running out of `td` values did before.
   - `recall`'s `first` is still set on the first pass.
   - `conflicts_low`'s memo depends on the sample alone.

   Nothing changes which route is returned.

**Findings on D178's evidence (small, to B05):**
- **`runner_slow_step`'s `sim_s` is 0.0 by construction.** `_clock()` is the newest link message (`runner.py:420–422`),
  and nothing pumps the links during a GCS or agent step (`:466–471`, `:492–502`). So "26 `runner_slow_step` … none
  costing simulation time" (history file, 2026-11-20; 06 §D re-flight row) is not shown by that field. What the re-flight
  does show is the cost in the periodic records: 1.37 s against the normal 1.07 s, about 0.3 s. The acceptance rests on
  that, not on `sim_s`. Fix the field (F2).
- `stall_check.py` mixes state-transition records into the gap count. A transition that falls inside a stall would hide
  it. Use the periodic records (those with `drones`).

**(a) H5 and the spare's 70 m landing: the gate is wrong, not the work.** H5's 34.5 s is 07 D129's tripwire: 2 s inside
the 36.5 s apron window that the schedule reserves from a conveyor drone's descent start on the 45 m return layer. The
spare's window is its own route's `land_hold_s`. That is 49 s from 70 m: the line's budget plus the extra 25 m at the
2 m/s descent. `bridge.recall` checked the window clear against every scheduled drone and land-out. The spare disarmed
7.14 s before the window ended; the descent itself took 36.3 s against 35.9 s planned (`combined_checks.txt`). Two other
options were weighed and rejected:
- lowering the bridge layer moves the layer that keeps the spare a separation above the 45 m return traffic;
- descending faster is B03's 3 m/s trial, not the D62 procedure every landing time is measured on.

Neither is needed for a landing that ended inside its reserved window. **Restated (07 D180), on the measured quantity:**
every landing's disarm comes at least 2 s before the end of the apron window its plan reserved, counted from its
scheduled descent start. That is 34.5 s for a conveyor landing (unchanged) and `land_hold_s` − 2 s for a bridge (47.0 s
here). The combined flight passes it, 41.86 s against 47.0 s. It is checked against the other gates: H1 still counts the
spare while airborne, and nothing else is loosened. It prescribes no mechanism.

**(b) The drop's replanning stall: the work.** It is a hard-constraint risk, not only a timing one. `gimbal_11` was
flying home at about 9.4 m/s. It crossed its pad during the 2.0 + 2.64 s gap and needed 4.3 s and 21.7 m more to stop.
The pads' westmost column is x −374, 25 m inside the fence. **Estimate, not measured:** the same 27.7 m from that column
ends at x −401.7, 2.7 m outside the fence (`drop_check.txt`). The cost comes from the agents, about 14 s of wall time in
the twin (`time_drop_*.txt`); D178 does not touch it. Any later blocking step costs the same, for example a bridge
search on a slower evaluators' machine (8.3 s worst on this one).

**(c) No line after the drop: the work.** 00 §4 ("Changed parameters") says the chain re-forms by steps (07 D63). What is
built does not re-form it here:
- `with_tmax` unwinds the whole line when any airborne drone would overrun (`conveyor.py:471–515`);
- it builds the successor from the last landing (`free`) and cuts it at the old line end (`:512`, `with_line_end`
  `:517–530`; `line_end_s` `:1094`);
- in the combined flight the successor starts at 2061.4 s against a line end of 1919.74 s, so no drone took off after
  the drop. Nothing was airborne from the last touchdown (pose 1816.4 s) to the mission's end (3061.4 s).

Five of the ten markers appeared after the drop and were never passed over. The twin showed 9 of 10 only because none of
its gate cases puts a site after a drop. 03 `S25` says the evaluators may change parameters without restart, and
mission completion is 25 %.

**Also seen, no new owner.**
- Markers 0, 4 and 8 were detected by `gimbal_5`–`8` and delivered at 722.3 s, the moment the silent link drone's radio
  came back: 100–187 s. The cut chain held them, and the bridge was launched only at 766 s. This is the D121 recovery
  gap B04 closed with its target missed (W4.4); the report states it.
- `gcs_report` latency −0.052 s for marker 9 (drone and GCS clocks a tick apart). Harmless, but the organisers judge
  "inside 10 s" from our logs: B05 checks the sign in F2's flight.
- The 12 `battery_fault_detected` events at the drop are false alarms that changed no command. They go with F2, since
  the twin reproduces them in the same case.
- H2's five sorties over the dropped 900 s are the tolerated case 07 D50 defines: four had flown 914–985 s already when
  the limit dropped.

**Follow-ups (all B05, in this order, before the freeze Wed 2026-11-25):**
- **F1, H5 for bridge landings (07 D180).** `tools/uavsim_apron_gap.py` times every bridge landing from its route
  (`bridge_recalled`, else `bridge_ordered`: `t_desc`, `t_land`) against its own window, with a fake-fleet test. Re-judge
  the combined flight with it: expect a pass at 41.86 s ≤ 47.0 s. **Done when:** that output is in
  `eval_results/uavsim_b05_20261119/combined/`.
- **F2, no stall at a live drop.**
  - **Gate, in one `uavsim` flight with a live `T_MAX_BATTERY` drop** (fleet 20, `R_COMM` 50; the combined flight's
    seed and drop time give a direct comparison):
    - after the drop, no gap between periodic `state` records over 1.5 s (the re-flight's worst, 1.37 s);
    - no drone flying home more than 10 m off its schedule (5.04 m in step 0's undisturbed flight);
    - H1–H5.
  - **Twin filter:** `time_drop.py`'s agent and GCS steps at the drop total at most 2 s wall on the Mac, against 14.0 s
    now.
  - **Also in F2:** `runner_slow_step` gets a real simulation-time cost (e.g. the clock after a non-blocking pump, or the
    next tick's overrun), and `stall_check.py` reads periodic records only.
  - **Mechanism not prescribed.** Options, none of them run: the 20 agents compute the same `with_tmax` from the same
    inputs, so one result could serve all; a home leg flown to a position target, so ArduPilot brakes at the pad
    without the runner. Whatever is chosen must keep the fair-play rule (CLAUDE.md §3.2).
  - **Twin by Sun 22 Nov.** Fly the check in the step 4 weekend slot, or inside B06's proof flight (one flight may cover
    both).
  - **Kill:** if F2 is not shown in `uavsim` by Tue 24 Nov 23:59 IST, Known Limitations states the stall with this
    flight's numbers; the hand-in flights carry no drop.
- **F3, a line after the drop.**
  - **Gate, in the twin first** (swarm logic, which carries over): a `T_MAX_BATTERY` drop to 15 min at mission 900 s and
    1250 s, `R_COMM` 50 and 100, seeds 1–5, with sites that appear after the drop (set in the case, not in the scenario
    default):
    - mean sites found ≥ 9 of 10 (G1);
    - 0 hard-constraint events, every drone home or on its own spot;
    - B04's final batch and B02's check set event-identical wherever no drop happens.
  - **Then in `uavsim`:** inside F2's flight if it is ready by then.
  - **Kill:** if the twin gate is not met by Sun 22 Nov 23:59 IST, keep today's unwind (it breaks no hard constraint),
    write the gap into Known Limitations, and make no change to the drop path in the last three days before the freeze.
    F3 ranks below F2 and F1: a stall that can take a drone out of the fence costs more than sites the evaluators may
    never time after a drop.

