# B04 · The conveyor under every disturbance the evaluators can inject

Status: **reviewed 2026-11-19: accepted with follow-ups** (07 D159; follow-ups to B05, files pass to B05, D160) · worker done 2026-11-19 · rewritten 2026-11-18 by B02's seventh reviewer against what B02 delivered (07 D138;
the sketch of 2026-11-16 is in git history, `9a769af:docs/briefs/B04_communication_under_disturbance.md`) · plan steps
**W4.1–W4.7** in [05](../05_PLAN.md), plus follow-ups F9, F10, F12, F13, F14 of brief B02's reviews · machine: **any**
(the twin; nothing here needs `uavsim`) · target end **Mon 2026-11-23**; the autonomy freezes **Wed 2026-11-25** (05 §2) ·
scores: fault recovery 15 %, communication resilience 25 %, relay and role management 20 % `[S48]`.

Read first: `CLAUDE.md`, `docs/STATUS.md`, 00 §4 and §8, then this file. B02's `## Result, seventh session` and
`## Review, seventh session` ([B02](B02_calibrated_twin_and_conveyor_line.md)) hold the evidence quoted here. Use the
project's virtualenv. Develop in a `git worktree` on a branch and fly batches from worktrees of fixed commits (a run imports
`cdawn` when it starts; memory of B02's sixth session).

**Files this brief owns** (taken over from B02, which is closed): everything under `cdawn/autonomy/`, `cdawn/comms/`,
`cdawn/twin/`, `cdawn/models/`, `cdawn/eval/`, `scenarios/eval_profiles.yaml`, the `policy`, `vehicle`, `sensors`,
`health`, `apron` blocks of `scenarios/*.yaml`, and `tests/` for those. **Do not edit** `cdawn/backends/uavsim/`,
`tools/uavsim_*` or the scenario's `uavsim:` block (brief B10, then B05), or `web/` (B06). Brief B10 flies `main` in
`uavsim` while you work. If you change how drones fly before B10's flight starts, name the commit in Progress and say
whether B10 should fly it instead (it should not, unless the change fixes a hard-constraint event).

---

## What B02 delivered (twin unless marked)

- **The conveyor line on clock slots** (07 D88, D92–D130): rotation from the GPS clock, the end rule, repair by
  handed-over launch turns (D99, D118), the late take-off (D127), one lander at a time over the apron (D128), the 36.5 s
  landing budget (D129), the unwind after a `T_MAX_BATTERY` drop with drones given up on purpose (D130).
- **At `R_COMM` 50 the split chain** (D135): 15 slots, fleet 19, 87.0 % of the area (analyser, estimate), sweep 4.8 m/s.
  At 75 and 100 the 14-slot line, fleet 18, full width at 100. After a battery drop the successor line may be split at
  any range.
- **Gate batch** (`eval_results/w33f6_20261118/`, 180 runs, `9a769af`'s code): 0 hard-constraint events, every drone
  home, closest pair 25.00 m. At 100 `baseline` 98.0 %, 10 of 10 inside 10 s; at 50 93.4 %, 9.7.
- **In `uavsim`** (B09 flight 3, the 16-slot line at 50, 20 drones, reviewed, 07 D137): 0 hard-constraint events,
  24.94 m, every landing ≤ 27.99 s. The split chain flies there in brief B10.

**What does not work yet, measured** (paths under `eval_results/`):

| Gap | Evidence | Step |
|---|---|---|
| **A seed moves only the markers**: every batch group is one flight | `b02_review6_20261118/recompute_gate4.txt`; `b02_review7_20261118/recompute_tables.txt` | 0 |
| **The recovery figures published so far are not 07 D121's measure.** `gate4.md`'s column is the flight driver's `recovery_whole_again_s`. By D121's `conveyor_recovery_s`, no single or triple loss in the gate batch is recovered before the line ends, at any range | `b02_review7_20261118/recompute_tables.txt` §3 | 0 |
| **A lost drone cuts every drone outboard of it off the mast until its hole leaves the far end**, one slot per step (rule 3, D97): 695–1320 s at 50. Connectivity under one loss at 50: 75.0–85.0 % (93.4 % without). A spare on the pads changes nothing at 50 (no later launch turn to take over) | `b02_review7_20261118/failtimes_table.md`, `spares_table.md`, `conn_windows_batch.txt` | 2 |
| **A failed drone falls through the search layer**: one failed on the return layer, which runs over the line's track, passed a drone on its slot at 20.67 m (`R_SAFE` 20). In `uavsim` B05 plans "switch off" as a landing in place | `b02_review7_20261118/spare_r100_pair.txt` | 2 |
| **False loss alarms**: the GCS judges a drone lost 2–7 times in every undisturbed twin run, 4 in B09's `uavsim` flight 3 | `w33f6_20261118/runs.jsonl` (`drone_lost_alarms`), B09 Result (b) | 2 |
| **Bit errors tested only at 1e-4**, where every packet still arrives after retries | sixth review | 3 |
| **Never batch-tested on the conveyor**: `fail2`, `relay_loss`, `interference`, `emergency`; `gcs_outage` once (check set, 100) | `scenarios/eval_profiles.yaml` | 1 |
| **After a `T_MAX_BATTERY` drop during rotation 3–4 drones run flat on their slots** (given up on purpose, D130; 1 overtime). `all_home` counts only drones still alive | `b02_worker7_20261118/check_f6/table.md`; sixth review finding 4 | 4 |
| **The sweep does not turn toward an emergency**; `emergency_response_s` is empty in every `combined` run | D121 (3); `w33f6_20261118/runs.jsonl` | 5 |
| **The waiting entrant at 50 is out of radio range** of the mast (58.1 m) and the gate (53.9 m): 0.7–0.8 % of airborne time with no route | B09 Result (d); `b02_review7_20261118/waiting_point.txt`, `unrouted_by_state.txt` | 6 |

## Task

Same way of working as B02's fifth to seventh sessions (07 D102): no review between steps, a commit per step with its tests
passing, `## Progress` kept current at the bottom of this file and pushed after every step (ask the user before any push
that carries another session's commit). **The check set** is B02's seventeen flights at seed 1
(`eval_results/b02_worker7_20261118/check_set.sh`), plus `fail1` at 50 with the loss at 450, 675 and 900 s
(`eval_results/b02_review7_20261118/fly_failtimes.py`), and gate item 2 at 50, 75 and 100 as the seventh session flew it
(`gate2_f6_rcomm*.md`). Fly it after every step. A hard-constraint event that B02's check set did not have is fixed
before the next step. F2's drops already run 3–4 drones flat on purpose: only more than that counts.

**Order.** Steps 0 and 1 first. Then 2 to 6 in the order step 1's table shows, hard-constraint events first. Where
nothing breaks, use this order (weight × gap).

0. **Measures first** (half a day; every later table depends on them).
   (a) **Recovery** in every table you write is D121's `conveyor_recovery_s`, per loss, with the loss's slot position
   (link or search, slot number) and "never" written as never. The driver's `recovery_whole_again_s` may stand beside it,
   labelled. (b) **Seeds that vary the flight (F9):** a seed also draws the loss time and the lost drone (inside the
   profile's window), the take-off delays from B03's measured spread (first launch 17.50–20.25 s, later 6.95–7.30 s,
   `eval_results/b03_review_20261117/`) and a response jitter. Whether this is a new key or new profile names is yours.
   `policy.mode: frontier` must still replay bit for bit. (c) **`all_home`** counts every drone not lost to an injected
   failure (F10). (d) Optional: the suite takes 8.7–20 min since the split search. Move the random analyser cases under
   a marker that `tools/verify_all.py` still runs, dropping none.
   **Gate:** a seed replays bit for bit. In a 10-seed group of `fail1` at 50, the loss time differs across seeds, and
   connectivity takes more than one value. `pytest` and `verify_all` pass.
1. **Every profile once** (half a day). All eleven profiles of `scenarios/eval_profiles.yaml` plus F2's two drops during
   rotation (`b02_review5_20261118/fly_extra.py`: `drop_rot900`, `drop_rot1200`), 3 seeds, `R_COMM` 50 and 100, logs
   kept. Write the table into `eval_results/w4_first_<yyyymmdd>/README.md`: per run, the hard-constraint counts, closest
   pair, connectivity, reports inside 10 s, sites found, D121 recovery per loss, loss alarms. Re-order steps 2–6 by it.
2. **Losses: the hole, the wreck, the false alarm** (W4.4; fault recovery 15 %, relay 20 %).
   (a) **The hole (F12).** First `cdawn-ideate`: two or three ways to shorten the time a lost drone cuts the chain at
   50 and 100, each with its estimate and how it keeps rule 3 (a move on a silence is safe even if the silent drone is
   still there). Known: a spare at the pads does not help at 50; hops at 50 are 40 m, so two hops across a hole are 80 m
   and no one can stretch across it. Nobody has run any option. Fly up to three; build one, or none. **Adopt an option
   only if**, over B02's eight loss times at 50 and the same at 100, connectivity under a loss rises, `baseline` does not
   fall at any range, and no hard-constraint event appears. **Time-box: end of 2026-11-21.** If nothing meets the rule,
   keep today's behaviour and write the measured recovery as a missed target.
   (b) **The wreck and "switch off" (F13).** First read 03 for whether a switched-off drone counts in the separation
   check. If 03 does not say, take the stricter reading: it counts. Then make the twin's `fail` fly whatever brief B05's
   "switch off" will command in `uavsim` (today: land in place, radio silent; agree it with B05's brief and write a D#),
   and make that path stay clear of the line. One of the drones at most is under your control (the one switched off);
   say how you keep the others clear.
   (c) **False loss alarms** (B09 Result (b)): a drone is judged lost only when its chain neighbours stop hearing it
   (the conveyor's expected route is the chain), not when the GCS's predicted route fails. A cut link between two live
   neighbours must not launch a spare.
   **Gate.** Asserted: 0 collisions, separation violations among drones not switched off, fence exits, flat batteries and
   non-tolerated overtime sorties in the check set and in `fail1`, `fail2`, `fail3`, `relay_loss` at 50 and 100 over 5
   seeds of step 0's varied flights; loss alarms in undisturbed runs no more than today (2–7 per run). Pairs with a
   switched-off drone: reported until (b) is built (the twin's falling wreck is not under anyone's control), then
   asserted as well under the reading (b) records. **Reported, not asserted** (nothing has been shown to reach them):
   recovery ≤ 30 s at 50 and ≤ 15 s at 100 (00 §2, W4.4; today 695–1320 s or never at 50), loss alarms against a target
   of 0.
3. **Bit errors** (W4.1, W4.2; communication 25 %). The report's text first in its own small packet, the image after.
   Packet size and repetition follow the delivery ratio the link itself measures; no MAC model (00 §8 row 14). Fly the
   curve for bit-error rates 1e-5, 1e-4, 1e-3, 1e-2 and 1e-1 at 50 and 100 (3 seeds), into `eval_results/w4_ber_<date>/`:
   reports and images delivered, latency, reports inside 10 s, connectivity. Say plainly above which rate nothing passes.
   **Gate.** Asserted: 0 hard-constraint events at every rate. Drones hold their slots on the clock when beacons fail, and
   no spare launches into a turn whose owner is alive. Reported, not asserted: the curve, and W4.1's target of at least
   95 % of text reports at 1e-3. That target has not been shown reachable: a report crosses up to 15 hops at 50, so a
   per-hop delivery of 0.997 is needed (arithmetic: 0.997^15 ≈ 0.955). Give that per-hop figure for your packet size and
   repetition in the Result.
4. **No GCS, interference, late battery drops** (W4.3, W4.5, F10). `gcs_outage`: rotation goes on from the clock, launches
   by the pad rule, finds made during the outage are delivered after it in priority order. `interference`: report what
   it does to the chain. Put `drop_rot900` and `drop_rot1200` (or step 0's seeded form of them) into the batch. The drones
   given up after a drop (I22, landing off the apron) need a rule reading in 03 first; build only if the rules allow it.
   **Gate.** Asserted: 0 hard-constraint events in `gcs_outage` and `interference`; in the late drops 0 separation
   violations and no more flat batteries or overtime sorties per flight than today (`check_f6/`: 4 / 4 / 3 / 3 flat,
   1 overtime). Reported: against the bound (`b02_worker6_20261118/f2_bound.txt`: at least 2 drones cannot land in time at
   1200 s / 100 in any order), every tolerated overtime apart.
5. **Emergency region and the end of the allotted time** (W4.6). Today the sweep does not turn. Build the turn toward a
   marked region, keeping `sweep_w` a pure function of time and the shared offset (`formation.sweep_w`'s `offset_m`
   hook). The metric's code (`metrics.py`, "to the GCS's report of the survivor there") and its definition in 02 §4
   ("marked → first drone's sensor footprint over it") differ: make the code follow 02 (the GCS's report time may stand
   beside it). **Gate.** Asserted: `emergency_response_s` (02's definition) logged in every `emergency` and `combined` run
   whose region lies inside the line's reach; 0 hard-constraint events; every drone on its pad at the end. Reported: the
   response time against the ≤ 60 s target. Arithmetic: a pass
   from edge to edge takes 97.7 s at 50 and 78.9 s at 100, so a region at the far edge is not reachable in 60 s by the
   sweep alone. At 50 the split chain does not reach 13 % of the area at all.
6. **Small and reported** (cut first if behind). (a) **The waiting point at 50 (F14).** Report airborne time with no
   route by state (`b02_review7_20261118/unrouted_by_state.py`). Change it only if a waiting rule within radio range of
   the mast or the gate keeps every check of `formation._entry_point` against slot 2's fan; it changes the entry, so it
   would need its own `uavsim` flight. (b) **W4.7**: a packet-loss fraction and a per-link cut as scenario commands the
   panel can call (B06).

**Final batch of this brief** (step 7): step 0's varied seeds, 5 seeds × the eleven profiles + the late drops ×
`R_COMM` 50 and 100, logs kept, into `eval_results/w4_<yyyymmdd>/`, plus `tools/sortie_duration.py` on its logs.
**Gate.** Asserted: in every run 0 collisions, separation violations among drones not switched off, fence exits, flat
batteries and non-tolerated overtime sorties, every drone not lost on its own pad at the end. The late drops are held to
step 4's gate instead. At 100, `baseline` and `ber_1e-4` keep connectivity ≥ 90 % and reports inside 10 s ≥ 9 of 10 in
every seed. Reported: every other figure per profile and range, with D121 recovery by slot position, against
`w33f6_20261118/`.

**Then stop**, turn Progress into `## Result` and set Status to **done, awaiting review**.

## How it reaches `uavsim`

Nothing here is proven until `uavsim` flies it (CLAUDE.md §3 rule 1). Brief B10 flies the split chain undisturbed.
Failures, "switch off", bit errors and live parameter changes fly in brief B05 with its injection (`inject.py`). Write in
the Result which of your changes change how drones fly. Each one needs a B05 flight that shows it, and the Result table
has separate twin and `uavsim` columns (the `uavsim` column says "not flown" until B05).

## Rules for this brief

- Hard constraints are zero-tolerance (CLAUDE.md §3.6). Never trade one for delivery: a drone does not leave its slot to
  carry a report home while the chain can still deliver it late.
- Rule 3 of B02 stands: a message, or a silence, moves a drone off its schedule only if the move is safe when the
  message is wrong or the silent drone is still there.
- Do not weaken a gate, a test or an audit. If you think a gate is wrong, say so with evidence and go on where this brief
  lets you (07 D90, D102).
- No contention or MAC model, no ns-3 `[S63]`. A bit-error rate the evaluators set applies to our mission data on every
  link (00 §5 Q5). The swarm must stay safe with no data at all.
- Nothing typed that belongs in the manifest, `params.yaml` or the scenario (04). The autonomy never imports `cdawn.twin`
  or reads truth.
- Record as you go: 06 §D, 07 (a D# for every choice made alone; take the next free number when you commit, the checkout
  is shared), 05 status marks (◐, never ☑), `docs/STATUS.md`. Before staging a shared doc, check every hunk is yours.

**You decide alone:** the order after step 1, the design of each step inside its gate, which options to fly, the seeded
form of the profiles. **Never, whatever else:** edit the files of B10, B05 or B06; change `R_SAFE + buffer` or the
landing budget to pass a gate; mark ☑. **Attempts:** a gate that fails twice with different fixes → `cdawn-ideate`,
then at most two more attempts, then write it down as a miss and go on. **Stop** and write the Result early if a
hard-constraint event appears that no change in your files can remove, or if Mon 2026-11-23 arrives. Then cut in 00 §8
row 14's order: W4.7, then block coding, then step 6.

## Report back

`## Result`: per step what changed (files, commits), the design chosen and why, its gate with the evidence path; step 1's
table; the bit-error curve; the recovery table by slot position and range (D121); the final batch against
`w33f6_20261118/`; what you could not verify; what changes how drones fly, for B05. Status **done, awaiting review**.

## Progress

Worker, first session, 2026-11-18 (macOS arm64, twin only; evidence `eval_results/b04_worker1_20261118/`, its
`README.md`). Developed on branch `b04` in a worktree; batches flown from worktrees of fixed commits.

**Step 0, measures first: done** (07 D139).
- (a) **Recovery per loss.** A `uav_failure` record now carries where the drone was on the line (`phase`, and on
  station `slot` and `slot_kind` link / search, as the agent labels its task). `metrics.conveyor_losses` gives every
  loss with its slot and 07 D121's recovery (`recovery_s`, or `never`, or `after_line_end`); `conveyor_recovery_s` is
  unchanged. `check_table.py` writes "never" as never and puts the driver's `recovery_whole_again_s` beside it,
  labelled.
- (b) **Seeds that vary the flight (F9).** `python -m cdawn.eval.batch --vary` (job key `vary`; `fly_vary.py` for B02's
  driver): a step's `vary_t` window in `scenarios/eval_profiles.yaml` moves it (steps with the same window share one
  draw, so `fail3` stays simultaneous and `gcs_outage` keeps its 90 s), `pick: random` draws the lost drone among the
  candidates; the twin draws each launch's arm-to-air time (first launch 17.50–20.25 s, later 6.95–7.30 s) and each
  airframe's dead time (0.55–0.80 s) from `vehicle.vary`. Separate random streams: without `--vary` nothing is drawn.
  `fail1`'s window is 450–1050 s (B02's eight loss times). `drop_rot900` and `drop_rot1200` are batch profiles now
  (±60 s when varied).
- (c) **`all_home` (F10)** counts every drone not lost to an injected failure: a drone run flat or crashed is not home.
- (d) Not done (optional): the suite's speed.
- **Gate: PASS.** Frontier `baseline` / `fail1` and conveyor `baseline` / `fail1` without `--vary` hash identically on
  the step 0 code and on `0f7dc33` (`step0/replay_hash.jsonl`); a varied seed replays bit for bit
  (`step0/replay_vary.jsonl`); ten varied seeds of `fail1` at 50: ten loss times 506.8–1047.0 s, connectivity
  54.0–82.2 %, 0 hard-constraint events, closest pair 25.00 m, every drone home; D121 recovery 555.8–764.2 s in 3,
  never in 7; loss alarms 7–14 a run (`step0/vary_fail1_r50.md`). `verify_all`: 355 tests pass, 1 skipped, audits pass (`verify_all_step0.txt`).
- Changes how drones fly: **no** (logging, metrics and the twin's physics under `--vary` only). B10 keeps `7cf2bf5`.

**Check set on step 0 (`770950e`): PASS** (`eval_results/b04_worker1_20261118/check_step0/table_b04.md`). Every
flight of B02's seventeen is identical to its `check_f6/` row (connectivity, finds, closest pair 25.00–25.02 m), F2's
drops 4 / 4 / 3 / 3 flat and 1 overtime as before (`all_home` now False in those four: F10 counts drones run flat);
`fail1` at 50 at 450 / 675 / 900 s: 75.2 / 75.9 / 80.7 %, D121 1319.9 s / never / 833.7 s (the review's split
column); gate item 2 every run passed at 50 / 75 / 100, closest pair 25.00 / 25.01 / 25.00 m. No hard-constraint
event that B02's check set did not have. Two of the losses fell on drones on the return layer (`home`), the wreck of
step 2 (b). The fail-time flights were missing from the first pass of the script (a quoting bug) and were flown
again on the same commit.

**Step 1, every profile once: done** (07 D140; `eval_results/w4_first_20261118/README.md`). Thirteen profiles × varied
seeds 1–3 × `R_COMM` 50 and 100 on `770950e`, 78 flights, none failed, logs kept locally.
- Hard-constraint events only in the late drops: flat 3–4 a flight as before, and **one non-tolerated overtime sortie
  in eight of the twelve drop flights** (B02's check set: one, in `drop_rot900` at 100). *(Corrected 2026-11-18: first written as seven; 46 flat in all.)* The 66 other flights: none.
- **Closest pair at 100: 23.69–24.50 m in every varied flight** (25.01 m unvaried; 25.00 m at 50 always), between two
  drones of consecutive launch turns. Above `R_SAFE` 20: reported, not a violation.
- 54 losses: D121 recovery never in 40, 445–903 s in 14. Connectivity under losses at 50: 56.3–84.0 % (93.3 % without).
- Loss alarms 2–7 undisturbed, **89–263 under `interference`**, 9–15 under `gcs_outage`.
- `emergency_response_s` empty everywhere; `ber_1e-4` flies as `baseline`; `endurance_drop` finds 5.33 at 50.
- **Order from here:** step 4's late drops first (with `gcs_outage`, `interference`), then step 2, 3, 5, 6.
- Changes how drones fly: no (nothing changed). B10 keeps `7cf2bf5`.

**Step 4, late drops: diagnosed, nothing built yet.** In all three traced flights (`drop_rot1200` / 100, `drop_rot900`
/ 50 and / 100, seed 1, `w4_first_20261118`) the non-tolerated overtime sortie is **one of the drones the unwind gives
up on purpose** (07 D130), not an extra one: at the drop its battery still covers its own trip home (uav_16 at
1252.2 s: 147.5 s left, 138.6 s needed) but not the apron's turn the unwind gives it, so it holds its slot
(`conveyor_battery_short`), flies past 900 s and runs flat (sortie 907.6 s, `out_of_charge`). The twin's judge does
not tolerate it because the drone alone could have got home (`sortie_limit_drop` `tolerated: false`). So "flat 3–4"
and "1 overtime" overlap: the overtime drone is one of the flat ones. Rule reading for I22 (land a given-up drone off
the apron): 03 neither allows nor forbids a landing away from the pad (S6 says only how to return: fly to the spawn
pose and land; S47 judges airborne pairs; no hard constraint names the landing place). "Every drone on its pad at
the end" is our W4.6 target, not an organiser rule. Open: whether to read that silence as allowing I22, which the
brief asks for before building.

**Step 4, attempt 1, a given-up drone lands straight down: not adopted** (07 D141;
`eval_results/b04_worker1_20261118/step4_try1/README.md`). With the user's go-ahead: the drones 07 D130 gives up land
where they are from the first pause step after the drop. Over the twelve late-drop flights: flat 46 → 0,
non-tolerated overtime 8 → 0 *(corrected 2026-11-18: first written 34 and 7)*, separation violations 0 → 0, but **collisions 0 → 8, all drone–tree** (8 of 46
descents, every one over the forest). CLAUDE.md §3.6 rejects a change that raises any hard-constraint count, so the
code is kept as a patch, not on `main`. Organiser wording checked for the reading: the problem statement says no UAV
should be without charge; Q8 says the endurance may change from 20 to 15 minutes; nothing says where a drone must land.

**Step 4, attempt 2, a given-up drone lands on open ground: adopted** (07 D142, **commit `41a94e3`**;
`eval_results/b04_worker1_20261118/step4_try2/README.md`). `cdawn/autonomy/land_out.py`: at the drop every drone plans,
from the shared schedule alone, a route for each given-up drone (oldest first): climb on its own scheduled point to
the return layer, fly straight to a spot inside the fence at least one separation outside the search area (and two from
the pads, GCS, gate and waiting point), descend; or straight down if it already stands over that ground. A route is
taken only if every 0.5 s sample is at least `R_SAFE + buffer` (25 m) from every other airborne drone's scheduled point
and from the routes already planned; starts tried: the drop, then the next three pause steps; landing inside the new
limit preferred. No clear route: the drone keeps its schedule (07 D130), so no plan is worse for separation than
before. The twin lands it off its pad (`LANDING_OUT`, sortie end `landed_out`, no battery swap).
- **Twelve late-drop flights** (same seeds as step 1, the committed code): **0 collisions, 0 separation violations,
  0 fence exits, 0 flat batteries, 0 non-tolerated overtime sorties** (step 1: 0 / 0 / 0 / 46 / 8); 46 drones given up,
  46 routes, 46 landed on open ground; closest pair unchanged (23.86–25.01 m); tolerated overtime 40 → 31 (drones
  past the new limit at the drop); finds 93 → 92, inside 10 s 93 → 92.
- Tests: `tests/test_land_out.py` (spots on open ground in the fence; every route clear of every drone at 0.25 s at
  50 and 100, drops at 900 and 1200 s, 3–4 routes each; the same plan on every drone; no open ground, no plan).
- **For B10:** this fixes a hard-constraint event (flat batteries and overtime after a late `T_MAX_BATTERY` drop), at
  commit `41a94e3`. B10's flight has no battery drop, so the new code never runs there and the check set shows every
  undisturbed flight unchanged: **B10 should keep flying `7cf2bf5`**.
- **For B05 (changes how drones fly, after a drop only):** a given-up drone's setpoints now take it off its schedule to
  a spot outside the search area and down to the ground there. The `uavsim` runner hands a landing to ArduCopter only
  near the drone's own pad; B05 must land a drone in state `LANDING_OUT` at its spot (the same "land in place" B05
  plans for "switch off"), and fly one late drop to show it. `uavsim` column: not flown.

- **Check set on `41a94e3`: PASS** (`eval_results/b04_worker1_20261118/check_step4/table_b04.md`): every flight but
  the four drops identical to step 0's; the drops 0 flat and 0 overtime (were 4 / 4 / 3 / 3 flat, 1 overtime), 0
  separation violations, closest pair 23.38 m in `drop_rot1200` at 50 (uav_14 on its route's climb, 1.6 m behind its
  scheduled point; above `R_SAFE` 20); gate item 2 every run passed at 50 / 75 / 100. `verify_all`: 361 tests pass,
  1 skipped, audits pass; upstream drift skipped (no network to github.com) (`verify_all_step4.txt`).

**Step 4, the rest: `gcs_outage` and `interference`** (`eval_results/b04_worker1_20261118/step4_rest/README.md`; 07 D143).
- `gcs_outage`: **0 hard-constraint events** in 24 outage flights (step 1's six and 18 at 300 / 400 / 500 s); every
  launch identical to the baseline flight (rotation from the clock, launches by the pad rule), 0 turns missed; 28 of 28
  finds made during an outage delivered after it (0.2 s after the GCS returns in 25). They arrive oldest first: the swarm
  sees marker ids, not site types (S13), so it cannot order by type priority (by true type 4 of 18 backlogs were not in
  that order); an emergency region is the one priority it knows (step 5).
- `interference`: **0 hard-constraint events**; routes stand and every report arrives, but images through the zone
  take up to 43.8 s (1–3 finds a flight late) and the GCS raises 89–263 loss alarms a flight. Fixed, if at all, by steps
  3 and 2 (c).
- **Step 4's gate: PASS** (0 hard-constraint events in `gcs_outage` and `interference`; in the late drops 0 separation
  violations and fewer flat batteries and overtime sorties than B02's check set: none).

Worker, second session, 2026-11-18 (macOS arm64, twin only; evidence `eval_results/b04_worker2_20261118/`, its
`README.md`). Developed on local branch `b04s2`; batches flown from worktrees of fixed commits.

**Step 2 (a), the hole: adopted** (07 D144; 08 I28, options I29-I31; `cdawn/autonomy/bridge.py`, `gcs._conveyor_bridges`,
`agent._conv_bridge`, tests `tests/test_bridge.py`).
- Design: a **spare flies the lost drone's own scheduled point one separation (25 m) above the search layer**. A silent
  drone still there is straight below it (rule 3 holds: nothing on the line moves); both neighbours stay in range
  (47.2 m at 50). Relay layer 45 m at 50, 70 m at 100; cruise at 70 m above every returning drone. Route checked every
  0.5 s against every scheduled drone, bridge and switched-off drone, scheduled take-offs and landings as columns over
  their pads for their whole apron time. Ordered by the GCS for a drone judged lost on station and for a lost drone's
  turns too close to hand over (`T_eff`). **Fleet: the analyser's `fleet_needed` plus one spare** (QA Q10: fleet size is
  the team's decision; FAQ Q5: the outage after a failure is scored as downtime and recovery).
- Why this one: close-up (I29) breaks rule 3 and cascades; a denser chain (I30) is a new geometry past the time box;
  with every hop at 0.8 R_COMM nobody on the line can reach across a hole, so only an added drone shortens it.
- **Flown, seed 1, B02's eight loss times, before (`d4395e5`) and after with the same fleet** (`try3_s1/table.md`):
  connectivity under a loss at 50 higher in 7 of 8, unchanged in 1, lower in none, mean **77.7 → 80.2 %** (+2.0 to
  +6.3 points); at 100 higher in 6 of 8, mean **96.2 → 97.5 %** (one 0.01 points lower: a search-line loss at 100 needs
  no bridge). `baseline` 93.4 / 96.6 / 98.0 % at 50 / 75 / 100, not lower. **No new hard-constraint event**; one pair at
  19.18 m in `fail1_t450` at 100 before and after alike (the falling wreck, step 2 (b)). Finds and reports inside
  10 s unchanged. **Adoption rule met.**
- The limit at 50 is the apron: the bridge is over the hole 275-875 s after a loss at 50 (67-366 s at 100), waiting for
  a clear launch gap on a sequential apron. A second spare adds one flight's gain (`try3_s2/`). 07 D121's recovery is
  unchanged (the slot stays empty): the reported targets (30 s at 50, 15 s at 100) are missed.
- A first try (`try1_s1/`) passed a lander still over its pad at **12.0 m** (it took a lander as gone once its planned
  descent ended) and launched a bridge on a false alarm. Fixed before adoption; not on `main`.
- **Check set on the step 2 (a) commit: PASS**, every row identical to step 4's (`check_step2a/table_b04.md`; with the
  analyser's fleet there is no spare, so no bridge flies); gate item 2 passed at 50 / 75 / 100.
- **For B10:** fixes no hard-constraint event; B10 has no loss. **B10 keeps flying `7cf2bf5`.**
- **For B05 (changes how drones fly, after a loss, with a spare):** the spare's setpoints take it to 45-70 m over the
  hole. The `uavsim` runner must fly a spare's take-off outside the roster's turns and its landing on its own pad; one
  `fail1` flight with a spare shows it. `uavsim` column: not flown.

**Step 2 (b), the wreck and "switch off": done** (07 D145; `land_out.plan_switch_off`, `gcs.switch_off`,
`agent.switch_off`, `sim.fail_uav`; tests `tests/test_switch_off.py`).
- Rule reading: 03 S47 is not silent: the organisers' review counts every pair of drones more than 1 m above their
  lowest point, so a switched-off drone counts until it is down. Asserted.
- Design: the panel's switch off (S25, QA Q32: an evaluator "can be selected and switched off") makes the drone radio
  silent at once; the GCS, which issued the command and knows every bridge, plans its landing on open ground outside
  the forest on a route checked clear of every drone (step 4's planner) and hands it over the panel's channel. On its
  way home it keeps its schedule and lands on its pad; with no clear route it keeps its schedule silently. It never
  launches again. Landing in place over the forest hit trees (07 D141), so B05's "land in place" should become this
  route. The old fall stays as `mode: crash`. The other drones are kept clear because they keep their schedules and the
  one drone under control picks a route clear of them.
- A draw that could pick an already switched-off drone again (it is still airborne) put two losses on one drone in a
  `fail3` flight; fixed (`batch._apply`), every multi-loss flight re-flown.

**Step 2 (c), false loss alarms: done** (07 D146; `gcs._chain_says_lost`, telemetry field `heard`). A drone on station is
judged lost only when a chain neighbour heard by the GCS and in range of its scheduled point reports not hearing it (the
mast for the gate). Off station, silence alone judges nothing. Undisturbed: **0-1 alarms a flight** (step 1: 2-7);
`interference` at 100: 42 (183-263), and every hand-over it caused was moved back before its launch: no spare launched
into a live drone's turn.

**Step 2's gate: PASS** (`eval_results/b04_worker2_20261118/gate_step2/table.md`): `fail1`, `fail2`, `fail3`,
`relay_loss` and `baseline` at 50 and 100, varied seeds 1-5, fleet `fleet_needed` + 1, 50 flights: **0 collisions,
separation violations, fence exits, flat batteries and non-tolerated overtime; 0 separation violations with a
switched-off drone**; closest pair 23.89-25.02 m; loss alarms in undisturbed flights 0-1. Reported, missed: D121
recovery ≤ 30 s at 50 and ≤ 15 s at 100 (never in every `fail2` and `fail3` loss; 222-903 s in single losses); alarms
not 0. **Check set on the step's code: PASS** (`check_step2bc/table_b04.md`): every hard-constraint count, connectivity,
find, recovery and closest pair identical to step 2 (a)'s; only the loss alarms changed, all lower (e.g. `baseline` at 50
7 → 1, `fail1` at 50 14 → 2); gate item 2 passed at 50 / 75 / 100. `verify_all`: `verify_all_step2bc.txt`. Frontier
flights replay identically before and after (the same hash on `d4395e5` and this code; step 0's recorded hash cannot be
reproduced even on step 0's own commit today, so it depends on where the flight ran, not on the code).
- **For B10:** fixes a hard-constraint event only when a drone fails (the wreck); B10 has no failure. **B10 keeps
  flying `7cf2bf5`.**
- **For B05:** switch off flies a route to open ground (state `LANDING_OUT`, as step 4's given-up drones); the GCS
  hands the route to the drone over the panel's channel (`gcs.take_switch_routes`). One switched-off drone in a B05
  flight shows it. `uavsim` column: not flown.

**Step 3, bit errors: done** (07 D149; `comms/link.py`, `comms/network.py`, `twin/sim.py`, `agent.py`, `gcs.py`; tests
`tests/test_fragment.py`; curve `eval_results/w4_ber_20261119/`).
- Today's code (`162b85a`): up to 1e-4 everything passes; at 1e-3 every report arrives but **no image ever does** (0 of 758);
  from 1e-2 nothing arrives. **One separation violation in every flight at 1e-3 and above, and one at 1e-4** (14.2-18.6 m):
  the launch hold (07 D127) looked only at this step's beacons, so one lost beacon let a drone launch beside a neighbour
  still climbing late.
- Design, and why it is the best option: every radio decision follows the delivery the radio itself measures. A node counts
  its own acknowledged and failed attempts on each link, as a real radio does (SiK's RADIO_STATUS, 802.11 rate control), and
  sizes fragments for the most payload a second at that rate (12 B header and 2 ms of processing an attempt paid by every
  fragment); fragments through stay through. The report is its 40 B text alone with priority, repeated per fragment to 0.997 a
  hop; the image follows. Beacons go lean (28 B) and repeated when the sender's links are poor. The launch hold remembers a
  neighbour for the heartbeat window, and when beacons are too poor to see a late take-off a drone launches only after every
  earlier nearby take-off was heard clear: silence never clears (rule 3). Loss judgements (D146, `silent_on_pad`) count a
  silence only when the measured delivery says a live drone would have been heard. Fixed packet sizes lose the images at 1e-3
  and the reports at 1e-2; a bound from the clock cannot cover a late lift-off (arming is the vehicle's: up to 19 s here).
- Fair play (03 S17): only the drone's own radio counts, its own beacons and the GCS's own telemetry receipts; never the
  true rate. Not hardcoding (04): every number is a graded scenario key (`comms.header_bytes`, `report_hop_target`,
  `max_attempts_per_tick`, `packet_bytes.report` / `beacon_lean`, `beacon_step_target`, `beacon_max_repeats`,
  `health.beacon_measure_s`, `beacon_measure_min`, `hear_miss_p`); nothing depends on the map. On an unseen map: nothing
  here reads the map; poor links cost latency, then launches (missed turns), never separation.
- The curve (`after/table.md`, `340991c`, 3 varied seeds each, fleet + 1), **0 hard-constraint events and 0 launches into
  a live drone's turn at every rate**:

  | bit-error rate | sites reported (50 / 100) | report latency s | images inside 10 s (50 / 100) | connectivity % | turns missed |
  |---|---|---|---|---|---|
  | 1e-5, 1e-4 | all | 0.2 | all | 93.3 / 98.0 | 0 |
  | 1e-3 | 30/30 / 30/30 | 0.2 | 30/30 / 30/30 | 93.3 / 98.0 | 0 |
  | 3e-3 | 29/29 / 30/30 | 0.2-0.3 | 4/29 / 16/30 | 93.3 / 98.0 | 0 |
  | 1e-2 | 30/30 / 30/30 | 0.4-0.6 | 0 (images in 192-219 s) | 90.6 / 98.0 | 0 |
  | 3e-2 | 29/29 / 30/30 | 347 / 8.3 | 0 | 27.0 / 78.9 | 8-17 a flight |
  | 1e-1 | nothing | – | – | 0 / 22.6 | every launch |

  **Above which rate nothing passes:** images inside 10 s fail above 1e-3 (some at 3e-3, none at 1e-2); text reports pass up
  to 3e-2; at 1e-1 nothing passes at all (a 12 B header alone gets through 1 time in 25 000).
- Drones hold their slots when beacons fail: airborne drones fly the clock at every rate. Launches are the cost: none missed up
  to 1e-2; 8-17 a flight at 3e-2; at 1e-1 no drone launches (it cannot hear a late take-off, so it stays on its pad).
- W4.1 (reported): **100 % of text reports at 1e-3** (60 of 60 sites; report delivery ratio 1.000 in all six flights), target
  95 %. Per hop: at 1e-3 the 40 B report fails 27.4 % of attempts, so 5 attempts give **0.9985 a hop each step** (0.977 over
  15 hops in one step; a report not through waits at the drone it reached and goes on next step). At 1e-2 a report is three
  25 B fragments repeated to 0.997 a hop by construction; above about 2e-2 the 64-attempt cap binds.
- Loss alarms: at 3e-2 the measured silence limit cut them from 16-47 a flight (first build) to 0-4.
- **Check set on `340991c`: identical to step 2's in every figure** (`check_step3/table_b04.md`); gate item 2 passed at
  50 / 75 / 100. `verify_all`: `verify_all_step3.txt`.
- **For B10:** fixes a hard-constraint event (the separation violation after a lost beacon) that appears only when beacons
  are lost: in the twin at 1e-4 and above. B10 flies with no operator bit-error rate, where beacon loss on the apron is
  about 0, so **B10 keeps flying `7cf2bf5`**; fly `340991c` only if B10 flies a bit-error profile.
- **For B05 / B09:** the `uavsim` runner (B09's file) still draws one 64 B beacon a step (08 I33): at 1e-2 and above its
  drones fall back to the positive-clearance hold and miss turns. The fragmenting radio and the agent and GCS rules apply
  there unchanged.

- **Commit and gate (for B05, which flies the latest `main` commit that passed a B04 gate): `ab18ca7` passed step 3's
  gate.** The flights ran on `340991c`, the same code before it was rebased onto B10's `affc43e`: the two differ only in the
  decision number in comments and B10's runner files, which the twin does not run.

Worker, third session, 2026-11-19 (macOS arm64, twin and offline analysis of B10's `uavsim` archive; evidence
`eval_results/b04_worker3_20261119/`, its `README.md`). Developed on branch `b04s4`; flights from worktrees of fixed commits.

**S7, the safety layer acting where there is no conflict: done** (07 D152; `agent._conv_traffic`, `_sched_path`,
`_path_of`, `_sched_clear`; tests `tests/test_conveyor_safety_traffic.py`).
- Cause, measured: in B10's `uavsim` flight, tracking on station is offset median 0.18 m, p95 0.81 m, and the offset's rate
  median 0.02, p95 0.42 m/s (`s7_replay.txt`): velocity noise is small. The false conflicts come from predicting two
  neighbours on a straight line over 6 s while their scheduled paths curve (slides round the sweep's end), once one of
  them is past D119's 1.25 m band.
- Design, and why it is the best option: a pair both within the buffer (5 m) of their scheduled points is predicted along
  the schedule (each point at t + tau, plus its offset now, plus the offset's measured rate for at most 1 / CONV_GAIN =
  1.25 s, the tracking loop's time constant); traffic only if that comes within R_SAFE + buffer inside the horizon or they
  are inside it now. A filtered velocity alone would still extrapolate a curve as a line; scheduled velocities alone
  would miss a real drift (S5's 10 m). D119's band and the full check for anyone further off stay. Rule 3: the position
  comes from the beacon as before; a wrong velocity moves the prediction at most 1.25 times its error (6 before); a drone
  not tracking leaves the buffer and gets the full check. Fair play (03 S17): own telemetry, beacons, the shared schedule.
  Not hardcoding (04): buffer, horizon and gain as before, nothing new. Unseen map: nothing here reads the map.
- Reproduced in the twin (07 D148 asked for it): `vehicle.beacon_track_error` (off by default) adds a uavsim-sized
  random tracking offset to every beacon (sigma 0.33 m, rate 0.17 m/s: uavsim's p95). B10's case (19 drones, `R_COMM` 50,
  `T_MAX_BATTERY` 20 min), seeds 1-3: **acting interventions 3 / 15 / 7 before (`5d96b44`), 0 / 0 / 0 after
  (`a6e25fe`)**, all between chain neighbours with one entering, dodges up to 3.5 m/s, some vertical, as in `uavsim`;
  undisturbed 0 / 0; connectivity 93.41 %, finds, closest pair 25.00 m and 0 hard-constraint events identical
  (`s7/table.md`). Offline on B10's `uavsim` poses the trigger fires 94 ticks today and 18 under the new rule, the rest
  drone 10 beside drone 9's real 10 m drift (`s7_replay.txt`).
- **Gate: PASS.** Check set on `a6e25fe` identical to step 3's in every row (`check_s7/table_b04.md`), gate item 2 passed
  at 50 / 75 / 100; `verify_all`: 381 passed, 1 skipped, audits pass, no upstream drift (`verify_all_s7.txt`).
- **Commit and gate (for B05): `770c7a0` (= `a6e25fe` rebased onto `9193347`) passed S7's gate.**
- **For B10:** fixes no hard-constraint event: **B10 keeps `7cf2bf5`**. **For B05:** changes how drones fly (fewer
  dodges between neighbours on schedule); one undisturbed flight counts acting interventions by pair. `uavsim` column:
  not flown.

**S5, the 10.27 m tracking excess: diagnosed, not built** (08 I34; `s5_accel.txt`, `s5_twin_track.txt`).
- The scheduled station point has **velocity steps**, not a sharp but flyable turn: on drone 9's slide from slot 7 to 8
  the scheduled speed goes 2.5 -> 8.5 m/s in about 1 s (peak 49 m/s^2, 732 deg/s), on drone 10's 2.8 -> 8.1 m/s; every
  station entry has a peak of 13-70 m/s^2 against `vehicle.a_max_mps2` 2.25 per axis. ArduCopter accelerated at about
  2.4-2.9 m/s^2 (flown), fell 10.3 m behind and caught up at 10 m/s; the twin's airframe (per-axis limit, 3.18 m/s^2 on a
  diagonal) falls 4.4 m behind on the same slide.
- Cause: the split chain's arm (`formation._arm_world`, `_points`): the arm length `max(arm_min_m, reach x (1 + slack))`
  switches, and a sliding slot passes the arm-line corner. It breaks 07 D120's own rule (no slot faster than a_max /
  SLIDE_MARGIN).
- Not built: its measured cost is about nothing (route to the mast 93.31 % in `uavsim` against 93.41 % in the twin; the
  stretched hop 48.1 m of 50), and a geometry change this close to the freeze needs gate items 1 and 2, the check set and
  its own `uavsim` flight. The fix and its promotion rule are in 08 I34 (promote if B05 sees a hop past `R_COMM`).

**Step 5, emergency region: done** (07 D154; `eval_results/b04_worker3_20261119/step5/`).
- Metric as 02 section 4 defines it: marked -> the first drone's RGB footprint over the region (twin judge
  `emergency_covered`); the GCS's report time stays beside it (`emergency_report_s`).
- The turn, and why it is the best option: the GCS computes from the schedule alone when a footprint is first over the
  region with and without a turn 10 s after the mark, and turns only if sooner. The turn is the sweep's own reversal
  (`sweep_accel`), inside the limits the planner checked, so no new geometry; every roster repeats it. Fair play (03
  S17): the operator's mark at the GCS and the shared schedule only. Not hardcoding (04): `policy.sweep_turn_lead_s` (A);
  everything else from the chain. Unseen map: the reach test uses the chain's own slots and footprint, so a region out of
  the line's reach gets no turn and is reported as not covered.
- Twin, `emergency` and `combined` at 50 and 100, varied seeds 1-3, fleet + 1, turn off / on (`f88a86a`): **response
  logged in 24 of 24, 0 hard-constraint events**; `emergency` at 100 77.6 -> 69.6 s, at 50 82.8 s both (the line had just
  reversed toward the region, so the GCS did not turn); `combined` 29.0-29.6 s (one 1 s gain at 100). **Missed: 60 s in
  `emergency`** (a pass takes 82 s at 50). Connectivity at 100 0.1 points lower with the turn, finds in 10 s 10 -> 9 in one
  flight.
- **`all_home` False in `combined` seed 2** (50 and 100, before and after the turn alike): the spare's second bridge,
  ordered late in the line, planned to land at 3089 s, after the line's last drone (the flight ended at 3069 s). Fixed by
  07 D155 (`770c7a2`): no bridge that would still be landing after the line's last landing. The 12 flights re-flown on
  `770c7a2`: `all_home` True in all 12, everything else unchanged (`step5/table_770c7a2.md`).
- **Gate: PASS** (asserted: response logged in every `emergency` and `combined` flight, 0 hard-constraint events, every
  drone on its pad). Check set on `f88a86a` identical to S7's in every row (`check_step5/table_b04.md`; the bridge rule
  does not act there: the analyser's fleet has no spare); `verify_all` on `822c8d0` (`verify_all_step5.txt`). The old
  metric test now checks `emergency_report_s`, and a new one 02's definition.
- **Commit and gate (for B05): `822c8d0` passed step 5's gate; on `main` it is `51128a1`, and `2812ae0` (decision numbers in comments only) is the same code.**
- For B05: changes how drones fly after an emergency mark (the sweep reverses early); `uavsim` column: not flown.

**Step 6: cut** (07 D158; the brief: "cut first if behind"). Nothing changed: (a) the waiting entrant at 50 stays out of
radio range 0.7-0.8 % of airborne time; (b) W4.7's packet-loss and link-cut commands are not built (B06).

**Step 7, the final batch: PASS** (`eval_results/w4_20261119/`, its `README.md`; 130 flights on `50744d4`, autonomy of
`e65d962`). Every flight: 0 collisions, separation violations, fence exits, flat batteries, non-tolerated overtime; every
drone not lost on its pad; the late drops 0 / 0 (step 4's gate); `baseline` and `ber_1e-4` at 100 98.0 % and 10 of 10 in
every seed; `tools/sortie_duration.py`: 0 sorties over the limit once a drone on open ground counts as down (the tool as it
is does not know `LANDED_OUT` and reports 113 false overtimes; a follow-up for its owner). Per profile (`table.md`):
closest pair 23.83-25.00 m; connectivity at 50 `baseline` 93.3 %, `fail1` 85.4-91.8, `fail2` 65.7-76.9, `fail3`
52.7-78.1, `combined` 59.8-68.4; at 100 `fail3` 89.1-94.5, `combined` 87.2-94.4; D121 recovery: single losses 222-903 s
or never (5 of the 20 `fail1` and `relay_loss` losses never), `combined` 445-903 s or never (12 of 20), every `fail2` and
`fail3` loss never; loss alarms 0-1 undisturbed;
emergency response (02) 82.8 s at 50 and 69.6 s at 100 in `emergency`, 28.6-29.6 s in `combined`.

## Result

Worker sessions 1-3, 2026-11-18 to 19, macOS arm64, twin only (no `uavsim` flight here). Per step what changed, the design
and the gate are in the Progress entries above, with their evidence paths; this is the summary.

| Step | Done | Decision | Gate | Commit B05 may fly |
|---|---|---|---|---|
| 0 measures | yes | D139 | PASS | `770950e` (no flight change) |
| 1 every profile once | yes | D140 | table `w4_first_20261118/` | – |
| 2 (a) hole bridge, (b) switch off, (c) false alarms | yes | D144-D146 | PASS, 50 flights | `c98d04e` |
| 3 bit errors | yes | D149 | PASS, 84 flights; curve below | `ab18ca7` |
| 4 no GCS, interference, late drops | yes | D141-D143 | PASS | `41a94e3` |
| S7 safety layer on schedule | yes | D152 | PASS | `770c7a0` |
| S5 sweep-end lag | diagnosed, not built | 08 I34 | – | – |
| 5 emergency region | yes | D154, D155 | PASS | `51128a1` (= `2812ae0` code) |
| 6 waiting point, W4.7 | cut | D158 | – | – |
| 7 final batch | yes | – | PASS, 130 flights | `e65d962` autonomy |

- **The bit-error curve** is in step 3's entry (`w4_ber_20261119/`): text reports through to 3e-2, images inside 10 s to
  1e-3, nothing at 1e-1; per hop 0.9985 at 1e-3 for the 40 B report. W4.1 (95 % at 1e-3): met, 100 %.
- **Recovery by slot position and range (D121):** single losses on the line 222-903 s, the rest never before the line
  ends; every multiple loss never. Targets (30 s at 50, 15 s at 100): **missed**. The bridge (D144) shortens the cut, not
  D121's measure.
- **Missed targets:** recovery as above; emergency response 60 s (69.6-82.8 s in `emergency`: one pass takes 82 s at 50);
  loss alarms 0 (0-1 undisturbed, up to 53 in a late drop at 100).
- **Not verified:** nothing here flew in `uavsim`. The twin's beacons carry `uavsim`-sized tracking error only in S7's
  check. Agreement on a turn rides the roster alone (no beacon gossip), argued, not proven (D154).
- **What changes how drones fly, for B05** (each needs a `uavsim` flight; `uavsim` column: not flown): the late-drop
  landing on open ground (D142); the bridge spare and its take-off outside the roster (D144); switch off as a landing
  route (D145); fragments, repeated reports, lean beacons and the positive-clearance launch hold (D149, the runner's
  beacons are B09's, 08 I33); fewer safety-layer dodges between neighbours on schedule (D152); the sweep reversing early
  after an emergency mark, sent in the roster (D154); no bridge landing after the line's end (D155).
- **Follow-ups:** 08 I34 (station points the airframe can follow); `tools/sortie_duration.py` should count `LANDED_OUT`
  as on the ground; beacon gossip of a turn; step 6.

## Review

Reviewer, 2026-11-19 (macOS arm64, twin; evidence `eval_results/b04_review_20261119/`, its `README.md`; a fresh session,
not the worker's). Branch `b04review` from `origin/main` `54d4350` (autonomy, comms, eval and twin identical to `e65d962`).

**Verdict: accepted with follow-ups.** Every asserted gate reproduces from the raw logs, every decision matches its code and
keeps fair play and no hardcoding, and every missed target is written as missed. Two things the Result does not say cost
score and go to B05 below: the sweep turn reaching most of the line 20 s late when the chain is cut, and the safety layer
acting hundreds of times a flight at `R_COMM` 100. Nothing here has flown in `uavsim`: every behaviour change is a twin
claim until B05 flies it (CLAUDE.md §3.1).

**Gates recomputed from the raw logs, with no project code** (`recompute_final.py` → `recompute_final.txt`). The final
batch's logs (`../b04_fly_50744d4/runs/w4_final/logs/`, 130 flights, all `code_version` `50744d4`): collisions, separation
violations, fence exits and flat batteries counted from `judge.jsonl`; non-tolerated overtime from its `sortie_overtime`
records and, separately, from every `sortie` record against its own `t_max_s`; home from `mission_end`; connectivity
integrated from the `topology` records; images inside 10 s per marker; emergency response from the mark to the judge's
`emergency_covered`. **Gate: PASS**, every per-profile figure of `table.md` the same (0 hard-constraint events in 130
flights; the late drops 0 / 0; `baseline` and `ber_1e-4` at 100: 98.0 %, 10 of 10 in every seed; no lost drone listed as
home; longest sortie 1174.6 s of 1200). Twin logs keep no poses, so the closest pair (23.83–25.00 m) is the twin's own
figure, not recomputed; separation is proven only in `uavsim` anyway.
- One small difference: emergency response is 0.2 s longer from the mark (`disturbance` at 900.0 s) than the metric's
  (it starts at the site's spawn tick, 900.2 s): 69.8 / 83.0 / 28.8–29.8 s, not 69.6 / 82.8 / 28.6–29.6. No verdict
  changes; the 60 s target is missed either way.
- `tools/sortie_duration.py`: the 113 "over the limit" are all drones set down on open ground. **Fixed by the reviewer**
  (one line: `LANDED_OUT` is a ground state; the tool has no other owner). On the batch logs: 0 over the limit, longest
  19.59 min, 46 tolerated, the same as the worker's wrapper (`sortie_duration_fixed.txt`).
- **Re-flown** (raw logs of S7, step 5 and the bit-error curve were not kept), each from a detached worktree of its commit
  (`refly.sh`, `compare_refly.py` → `refly_compare.txt`): S7 noise seed 2 before (`5d96b44`) and after (`a6e25fe`), acting
  interventions 15 → 0; bit-error 1e-3 at 50 and 3e-2 at 100 (`340991c`); `emergency` at 100 seed 1 (`770c7a2`, 69.6 s);
  `fail2` at 50 seed 3 of the final batch (`50744d4`). **All six identical** to the worker's json on every compared field
  (connectivity, finds, inside 10 s, closest pair, every hard-constraint count, longest sortie, acting interventions,
  `all_home`, turns missed, loss alarms, losses with D121 recovery, emergency response).
- Audits: `python tools/verify_all.py` on the review branch with the fix: **PASS**: 404 tests passed, 1 skipped; hardcode, fair-play and ledger audits pass; no upstream drift (`verify_all.txt`).

**Decisions against the code and the rules.**

| D# | Judgement |
|---|---|
| D139 | Accepted. `vary_t` windows and `pick: random` in `eval_profiles.yaml`; separate streams. The `emergency` steps have no window (finding 3) |
| D140, D141 | Accepted. D141 rejected by §3.6 as it should be (8 drone–tree collisions) |
| D142 | Accepted. Fair play holds: spots come from the manifest's fence and search area, not the twin's trees. In the organisers' world all 726 trunks lie inside ±250 m (`upstream/.../worlds/fragments/roi_forest.yaml`, `roi_forest.sdf`), so ground one separation outside the search area is open there too; B05's flight still has to show the landing |
| D143 | Accepted. A marker's type is not in the manifest (S13) and truth is off limits (S17): oldest first is the only order the swarm can see |
| D144 | Accepted. Fleet `fleet_needed` + 1 is the team's call (QA Q10). In the final batch a bridge was ordered for 10 of 18 link-slot losses at 50 and 9 of 18 at 100, 2–3 of 21 search-slot losses; the one traced joined 394 s after the loss. D121 recovery unchanged, as the Result says |
| D145, D146 | Accepted. Switch off and loss judgement use only the panel's own command, the drone's own `heard` list and the GCS's telemetry |
| D149 | Accepted. Decisions use each node's own count of acknowledged attempts (`network._count`, `ber_estimate`); the true rate draws the channel only. One overstatement: "every number is a graded scenario key" — `MEAS_KEEP` 0.995, `MEAS_PRIOR` 4.0 and `REPEAT_KINDS` are module constants in `comms/network.py`. They are the estimator's own settings, not world, fleet or evaluator values, so 04 allows them, but the sentence is wrong |
| D152 | Accepted. Reproduced (below). The prediction keeps each drone's current offset, so two drones each up to 5 m off toward each other are still caught; beyond 5 m the full check stays |
| D154 | Accepted with findings 1 and 3. The turn is the sweep's own reversal and a pure function of time; the metric follows 02 |
| D155 | Accepted |
| D158 | Accepted: the brief allows step 6 to be cut first. F14 stays reported (0.7–0.8 % of airborne time with no route); W4.7 goes to B06 |

**Findings, by weight × gap.**

1. **The sweep turn reaches most of the line late when the chain is cut** (communication 25 %, relay 20 %; D154). `combined`
   at 100, seeds 2 and 3: a link-slot drone was lost at 872 / 898 s, the route from the mast reached 4 of 15 airborne drones,
   the GCS turned the line at 910 s anyway, and **11 drones (10 on station, 1 returning) applied the turn 20.0 s late** (`conveyor_turn_heard`,
   `late_s` 20.004–20.015, all at 930.0 s when the route came back; `late_turns.txt`). For those 20 s the line flew on two
   schedules. Nothing broke (closest pair 24.13–24.32 m, 0 events), and each late drone saw its neighbours as off schedule
   and kept the full safety check (D152 (3)). But D154's premise, "every roster repeats it, so every drone holds it by then",
   does not hold with a hole in the chain, which is exactly when `combined` marks its region. "Agreement rides the roster
   only" is now measured, not argued: 2 of the 10 flights that turned (both `combined`, with a link slot lost before the
   mark; in seed 1 the route reached 5 of 15 and every drone still had the turn in time).
2. **The safety layer acts hundreds of times a flight at `R_COMM` 100** (safety 10 %). Undisturbed `baseline` at 100, varied
   seeds: 211 / 269 / 330 / 534 / 636 commands changed (128–464 on station, 30–110 waiting, 39–68 taking off); at 50: 0.
   Every profile at 100 shows the same (157–636). Step 1 already had 333–819; S7 was measured only on B10's case at 50.
   Neither the Result nor any B04 table reports the count at 100. In `uavsim` each of these is a dodge (B10: 40 at 50).
   Closest pair at 100 23.83–24.34 m (above `R_SAFE` 20). The hand-in is sized for 50, but the evaluators set `R_COMM`.
3. **The emergency response rests on one region per range** (W4.6). `emergency` (fx 0.8, fy 0.8 at 900 s) and `combined`
   (0.7, 0.3 at 900 s) have no `vary_t` and no varied region: the five seeds give the same 82.8 s (50) and 69.6 s (100). At
   50 the turn never fired in any flight. The 60 s target is missed and the gain is one case (100: 77.6 → 69.6 s).
4. **Recovery** (fault recovery 15 %): D121 targets missed as the Result says (single losses 222–903 s or never; every
   multiple loss never); the bridge shortens the cut for about half the link-slot losses, hundreds of seconds late (apron).
5. Raw logs of S7, step 5 and the bit-error curve were deleted with the scratch folders; the re-flown sample above stands
   in for them. Keep logs of evidence flights in a kept folder (as the final batch did).
6. 07 change-log row "Brief B05 step 1 (07 D158)" cites the wrong decision: B05 step 1 is 07 D156 (D158 is B04's step 6
   cut). Corrected by a new change-log row (append-only).

**Follow-ups** (B04 is closed; its files — `cdawn/autonomy/`, `cdawn/comms/`, `cdawn/twin/`, `cdawn/models/`,
`cdawn/eval/`, `scenarios/eval_profiles.yaml` and their tests — pass to **B05** with this review, 07 D160; the autonomy
freezes Wed 2026-11-25, 05 §2).

| # | To | What | Gate (on the scored quantity) |
|---|---|---|---|
| F1 | B05 (twin, before its emergency flight) | Finding 1: the GCS orders a turn only when it would take effect before every on-station drone can have it (e.g. the lead covers the time since the GCS last heard every on-station drone, or no turn while a link slot is lost and unbridged); not designed or flown | `combined` at 100, varied seeds 1–5: `conveyor_turn_heard` `late_s` 0 for every airborne drone, 0 hard-constraint events, emergency response not longer in any seed |
| F2 | B05 | Finding 2: diagnose the acting interventions at 100 by pair and state (as S7 did at 50), then fix or explain; before any `uavsim` flight at 100 | Twin `baseline` at 100, varied seeds 1–5: acting interventions on station reported by pair; each one either a pair predicted within `R_SAFE` + buffer or removed. Reported, not asserted, until diagnosed |
| F3 | B05 | Every B04 behaviour change in `uavsim`, as B05 already plans: given-up landing (D142), bridge (D144), switch off (D145), radio (D149), D152's dodges, the turn (D154). Count acting interventions by pair in each | Each flight: H1–H5 from the pose log; one late drop, one loss with a spare, one switch off, one `emergency` |
| F4 | B05 or B06 | Finding 3: `vary_t` and a varied region for `emergency` and `combined`, then the response over ≥ 5 regions per range | Reported: response per region against 60 s |
| F5 | B06 | W4.7 (packet-loss and link-cut commands) and F14 (waiting point at 50), cut by D158 | As in 05 W4.7 |
| F6 | B05 | 08 I34 (station points the airframe can follow): promote only if a `uavsim` hop exceeds `R_COMM` | As in 08 I34 |
