# B10 · The split chain's first flight in the organisers' simulator: `R_COMM` 50, the analyser's fleet

Status: **reviewed 2026-11-19, accepted with follow-ups** (07 D148; `## Review` at the bottom; worker's `## Result` above it) · written 2026-11-18 by the reviewer of B09 (07 D137) · plan step **W2.9** in
[05](../05_PLAN.md) · machine: **the simulator machine** (campus network or VPN; Docker only; one flight at a time).

**Commit to fly: `7cf2bf5`** (B02's seventh review, which accepts the split chain at `R_COMM` 50 and closes B02; 07 D138;
`## Review, seventh session` in [B02](B02_calibrated_twin_and_conveyor_line.md)). Its code is `9a769af`'s: the split chain
`7110f51` and item (a) `8b051ae`. The commits after it up to this brief's update change docs only. **Do not fly a later
`main`.** Brief B04 changes how drones fly while you work, and it names any commit that B10 should fly instead. It
should only do so for a change that fixes a hard-constraint event. If B04 names one, fly that commit and write why in
Progress.

Read first: `CLAUDE.md` (§3.1, §3.6 and §5), `docs/STATUS.md`, `docs/10_UAVSIM_BACKEND.md`, B09's Result and Review
([B09](B09_second_conveyor_flight_in_uavsim.md)), B02's `## Result, seventh session` and its review, then this file. B08's
working rules for the machine and its "Rules" section apply unchanged.

**Files this brief owns** (taken over from B09, which is closed): `cdawn/backends/uavsim/runner.py`, `tools/uavsim_*`,
`tests/test_uavsim_runner_*.py`, `eval_results/uavsim_split_<yyyymmdd>/`, a paragraph in `docs/10`. **Do not edit**
`cdawn/autonomy/`, `cdawn/twin/`, `cdawn/eval/` or their tests (brief B02, then B04).

---

## Why

At the organisers' default range (`R_COMM` 50) the 16-slot line covers 75.5 % of the width. B09's flight 3 found 6 of 10
sites in `uavsim`, and all four misses lay beyond the line's reach (x 154–221 m; the line reached x 96.6 m). B02's split
chain (07 D133, D135) lets the relays the arm does not need extend the line. In the twin it raises sites found at 50 from
7.88 to 9.80 and reports inside 10 s from 6.92 to 8.36 (seeds 1–5, five profiles; `b02_worker7_20261118/pair50.txt`).
Mission completion and communication are 50 % of the score between them.

The split chain moves drones in ways no `uavsim` flight has shown. The line slides east–west along itself as the sweep
goes. The arm straightens towards the sweep's ends. Which slots relay and which search changes with the sweep.
Separation, take-off, landing and flight times are proven only in `uavsim` (CLAUDE.md §3.1, 07 D72). This flight is the
first evidence there, and the hand-in at 50 relies on it.

## What the analyser plans (estimate, not a flight)

Reviewer's arithmetic on `3c9499f`, whose code is the same as `7cf2bf5`'s (B02's split chain `7110f51`, item (a) `8b051ae`), from flight 3's `uavsim`
manifest cut to 19 drones: `eval_results/b09_review_20261118/gate_check_b10.py` → `gate_check_b10_3c9499f.txt`. Flight
3's commit, the same way, for comparison: `gate_check_b10_487ddea.txt`.

| | Flight 3 (`487ddea`, 16-slot line) | **Split chain (`3c9499f`)** |
|---|---|---|
| Slots (link at the sweep's ends); `fleet_needed` | 16 (7); 20 | **15 (7); 19** (a 20-drone manifest gives the same roster of 19) |
| Covered | 75.5 % of the width | **87.0 % of the area** |
| Sweep speed; one pass; rotation period | 6.0 m/s; 78.9 s; 65.57 s | **4.8 m/s; 97.7 s; 69.47 s** |
| Closest two slots at rest / during a step | 27.34 / 26.78 m | **32.62 / 32.57 m** |
| Longest hop; closest slot to a pad; fastest slot | 40.0 m; 31.14 m; 6.95 m/s | 40.0 m; 31.14 m; 6.61 m/s |
| Planned sortie (take-off command → on the ground) | 1180.0 s | 1180.0 s |
| Slots over a whole sweep | x −325.0 … 96.5, y ±226.6 | **x −325.0 … 223.5**, y ±226.6 |
| Last scheduled landing (after `t_start`) | 2977.1 s | **3039.2 s** |

**First thing to do:** run `gate_check_b10.py` on the commit you will fly. If any figure differs from the right-hand
column, write the new figures in Progress and check every gate below against them before flying (07 D90).

## What to do

1. **The runner logs the safety layer's interventions** (B09 Result, follow-up a; B09 Review, finding 3). The `uavsim`
   runner's `mission_end` event gets what the twin's has (`safety_interventions`, `safety_interventions_acting`, with
   the twin's rule for "acting": some `dv` component over 0.01 m/s). It also gets the list itself, each record with
   its drone, `t` on the runner's clock, `min_cpa_m`, `dv` and `tag`. Every agent's own layer is counted. Add a fake-fleet
   test in the pattern of `tests/test_uavsim_runner_gcs_schedule.py`. It must fail on the runner without the change, and
   the full suite must pass (the suite takes 9–20 min since the split chain). The gate: the test, and the field in
   `mission_end`.
2. **The analysis tools on the split chain.** Run `tools/uavsim_conveyor_check.py`, `uavsim_line_check.py` and
   `uavsim_apron_gap.py` on flight 3's archive from the commit you will fly. Their output must match B09's files, as B09
   showed for its own tool changes. Then read where they assume a fixed set of link slots. In the split chain the label
   follows the sweep (`formation.is_link(ch, w, q)`). Where a check orders or labels drones by slot, it must use that.
   Also add one check of your own: each sample's closest pair of airborne drones on the same layer (both within 2 m
   of the 20 m or of the 45 m layer above their pads).
3. **Twin dry run on the same commit**, the case below, seed 1, `baseline`, 3600 s (B09's `fly_twin.py` is the
   pattern). Keep its `mission_end` with the safety layer's interventions.
4. **The flight.** Case: **19 drones** (the analyser's fleet, as in the twin's gate batch; a copy of
   `b03_fleet20_headless.yaml` with `count: 19`), `R_COMM` 50, `T_MAX_BATTERY` 20 min, `R_SAFE` 20 (B09's
   `b09_params_r50.yaml`), `--policy-mode conveyor`, no `--launch-until`. The run ends on the schedule's own end
   (`all_home_after_line_end`).
   - Use **flight 3's site layout**: `uavsim up … --seed 836204161`. After the run (S17), compare `ground_truth.json` with
     flight 3's (`../uavsim_runs/cdawn_20261118T041357Z.tar.gz`). If 19 pads give another layout, say so; do not fly
     again for that.
   - B09's `b09_flight3.sh` is the pattern. The script refuses to fly unless `--schedule-only` gives the analyser's
     figures (15 slots, `fleet_needed` 19, and the split chain: add `split` to `schedule_summary` if it is not
     printed).
   - Estimate, not measured: about 3060 runner seconds at B09's 0.14 of real time, so about 6 wall hours. Start it
     detached.
5. **Check it** on the Mac with the tools of step 2 and the bag check, from a checkout of the commit flown. Fill the
   table under "Report back".

If the flight breaches a hard gate, that is the result: keep the archive, report, and send the fault to B02 in a form
that can be reproduced in the twin. One more attempt is allowed only after a fix in the files this brief owns (a runner
or tool fault), as in B09. A fault in the autonomy is B02's, not yours.

**Clocks.** Write every time as **runner time**, which in `uavsim` is the pose log's time. Where you give mission time
(runner time − `t_start`), say so beside the number. B09's Result mixed the two (B09 Review, finding 4).
**Disarm** means ArduPilot's own `Disarming motors` status text. The runner's `sortie_end` comes 0.17–1.36 s later
(flight 3).

## Gates

### Hard gates: zero tolerance, from the pose log, the judges' definitions (S47)

A breach of any of these is the flight's result. It is not restated and not re-flown away (CLAUDE.md §3.6).

| # | Gate (`uavsim`, pose log) | How | Reach: plan; flight 3 (`uavsim`) |
|---|---|---|---|
| H1 | **Closest airborne pair ≥ 20.0 m** (`R_SAFE`), every sample. Airborne = more than 1 m above the drone's own lowest logged point; the distance is 3D | `tools/uavsim_bag_check.py --r-safe 20` | slots ≥ 32.57 m apart, layers 25 m apart; flight 3 24.94 m (the layer crossing over the apron) |
| H2 | **Every sortie ≤ 1200.0 s** (`T_MAX_BATTERY`): one continuous airborne stretch, first airborne sample → first sample back down | bag check `--t-max-s 1200` | plan 1180.0 s; flight 3 1161.53 s on the same 1180.0 s plan (38.47 s to spare) |
| H3 | **Every pose inside x −399.0 … 250.0 m, y −250.0 … 250.0 m**: the analyser's fence (`ChainInputs.fence`) recomputed from the run's manifest. Say if it differs | the reviewer's `recompute.py` (last line), or a line in the bag check | slots x ≤ 223.5 m (26.5 m from the east edge), \|y\| ≤ 226.6 m; flight 3: 23.2 m inside at the closest |
| H4 | **19 of 19 drones on the ground at the end, each within 1.0 m of its first logged position** (its own pad; pads are 6 m apart) | bag check, `uavsim_pad_check.py` | flight 3: 20 of 20, 0.01–0.07 m |
| H5 | **No landing over 34.5 s from its scheduled descent start to the disarm** (07 D129's tripwire, inside the 36.5 s budget) | `uavsim_apron_gap.py`, with the disarm as defined above | flight 3: 26.29–26.98 s (27.99 s to `sortie_end`); a landing over 34.5 s triggers B02's F8 (07 D136) |

Collisions are inside H1. A flat battery is inside H2: SITL's battery is not what limits a sortie here, `T_MAX_BATTERY`
is.

### Scored figures: reported beside the twin dry run and flight 3, with their targets

A miss here is written down as missed, with a guess at its cause. It is not a re-fly. Lines marked **→ B02** go to brief
B02 as a fault that can be reproduced in the twin.

| # | Figure (`uavsim`) | Target or trigger | Twin / flight 3 |
|---|---|---|---|
| S1 | Each site reported to the GCS: detection → `gcs_report`, in seconds | G2: ≥ 95 % inside 10.0 s (with ten sites or fewer, every one) | twin baseline at 50 on the split chain: 9.7 found, 9.7 inside (10 seeds); flight 3: 6 of 6 in 0.03–0.17 s |
| S2 | Sites found, on flight 3's layout; appearance → report for each; which of markers 0, 1, 6, 9 (missed in flight 3) the line's search poses came within a footprint of | G1 (≥ 9 of 10) is over ≥ 20 seeds, not one flight. Plan: markers 0, 1, 9 inside the line's reach at their rows; marker 6 is not (`reach_3c9499f.txt`); marker 0 appears 97.7 s before the line end. So at most 9 of 10 (estimate) | flight 3: 6 of 10 |
| S3 | Route to the mast, share of airborne time (radio graph, every vehicle relays) | **→ B02** if more than 3.0 points under the twin dry run | flight 3 92.5 % against the twin's 92.54 % |
| S4 | Closest pair **on the same layer** (step 2's check), with where it happened (sweep position, phase) | **→ B02** if under 25.0 m (`R_SAFE` + buffer): the plan holds 32.57 m | not measured in flight 3 |
| S5 | Distance from the schedule (`Schedule.where`): median / 95 % / max on station, at the sweep's ends (the outer 25 m of the sweep, where the arm straightens), and during a slide | **→ B02** if the max on station or at the ends is over 10.0 m | flight 3: station max 2.80 m, turns 1.44 m |
| S6 | Longest hop between neighbours in the chain (ordered by `is_link` / slot at that sweep position), and seconds with a hop over 50 m. Give the mast → waiting entrant apart from the rest, as B09 did | **→ B02** if any hop between two drones on station is over 50 m for more than 2 s | plan 40.0 m; flight 3: 483 of 632 s were mast → waiting entrant |
| S7 | Safety-layer interventions (step 1): count, acting count, by `tag` and by sweep position; for each acting one, the pair, and how far apart their two scheduled points were at that moment (as B02's F11 trace did) | **→ B02** if more than 10 acting in one phase, or any where the scheduled points were under 25 m apart | twin, undisturbed at 50 on the split chain: 0 acting (B02 `check_f6`) |
| S8 | Apron: disarm → next arming from a pad within 25 m; climbs overlapping a nearby descent | as flight 3 | flight 3: ≥ 10.16 s (ArduPilot → ArduPilot), 0 overlaps |
| S9 | Chain first whole; last drone down; GCS loss alarms; turns flown / missed / early exits; real-time factor | reported | flight 3: 379.8 s (runner time), 2988 s, 4 alarms, 38 / 0 / 0, 0.14 |
| S10 | How long `formation.design` takes on board on the simulator machine (each drone and the GCS run it at the start; B02 seventh review, finding 7). Log it from the runner, or time `--schedule-only` | reported; it must stay well under `policy.change_effect_s` (360 s) | Mac: 10.8 s at 50 with a batch running, 0.3 s at 100 |

**Checked against each other** (07 D90; reviewer's arithmetic in `eval_results/b09_review_20261118/`). H2's 1200 s lies
above the 1180.0 s plan, and flight 3 flew 18.47 s under its plan. H5's 34.5 s lies inside the 36.5 s budget, and
flight 3's worst was 26.98 s. H3's fence holds every planned slot with 23.4 m to spare. S4 and S6 are stricter than H1
and `R_COMM`, so they are triggers, not pass marks. S2 is capped at 9 by the plan itself, so it is not stated against
G1. Nothing here prescribes a mechanism. **The split chain has flown only in the twin.**

## Report back

`## Progress` notes as you go, dated, pushed after each step (07 D102). The first one names the commit (see the top).
Then `## Result` at the bottom of this file, in B09's format:
- the commit, the commands, the archive with its SHA-256 (archives go to `../uavsim_runs/`, never into the repo);
- one table with three columns: twin dry run, flight 3 (`uavsim`, `487ddea`), **this flight** (`uavsim`). One row per
  gate H1–H5 and figure S1–S10;
- each difference from the twin with a guess at its cause, labelled as a guess;
- what the autonomy must change (→ B02);
- whether the split chain at 50 is fit for the hand-in run (B05).

Records as usual: 06 §D, 07, 05 (W2.9 ◐), STATUS. Status **done, awaiting review**. Nothing from this flight is a result
for the report until a reviewer has re-run H1–H5 from the pose log.

---

## Progress

### 2026-11-18, worker (Mac driving the simulator machine)

**Commit flown: `68cbef1`** = `7cf2bf5`'s code (the split chain `7110f51`, item (a) `8b051ae`; `main` after `7cf2bf5` changed
docs only, `d9100bc`) plus this brief's step 1 in the runner. No B04 commit was named. The autonomy, twin and eval code
are byte-identical to `7cf2bf5` (`git diff 7cf2bf5 68cbef1 -- cdawn/autonomy cdawn/twin cdawn/eval cdawn/comms` is
empty). Work is on branch `b10` in a separate worktree (the shared checkout is not touched while the flight runs).
Evidence: `eval_results/uavsim_split_20261118/`.

**First thing: `gate_check_b10.py` on `7cf2bf5`** (a clean worktree): output **identical** to the reviewer's
`gate_check_b10_3c9499f.txt` (15 slots, 7 link at the ends, `fleet_needed` 19, 87.0 %, sweep 4.80 m/s, pass 97.7 s,
period 69.47 s, 32.62 / 32.57 m, 40.0 m hop, 31.14 m to a pad, 6.61 m/s, sortie 1180.0 s, slots x −325.0 … 223.5,
y ±226.6, last landing 3039.2 s). The gates stand as written.

**Step 1, done (`68cbef1`).** `Runner.safety_interventions()` gathers every record of every safety layer an agent flies
with (the runner's shared one and any other an agent holds, each once), with the drone's name, `t` on the runner's clock,
`min_cpa_m`, `dv`, `tag`. `mission_end` gets `safety_interventions`, `safety_interventions_acting` (the twin's rule: some
`dv` component over 0.01 m/s) and `safety_intervention_list`. Also, for S10 and the script's check: `schedule_summary`
(printed by `--schedule-only`, logged in `conveyor_schedule`) now has `split`, `covered_fraction`, `sweep_mps` and
`design_wall_s` (wall seconds of `schedule_from_scenario`, which runs `formation.design`; in the runner it is built once
and handed to every agent and the GCS). Test `tests/test_uavsim_runner_safety_log.py` (fake fleet, 8 drones): both tests
fail on the runner without the change. Full suite: **350 passed, 1 skipped**, every audit passes
(`verify_all_step1.txt`, 12 min 23 s). Note: `min_cpa_m` is the closest approach **after** the layer's change, not before.

**Step 3, done: twin dry run** on the same code (seed 1, `baseline`, 3600 s, 19 drones, `R_COMM` 50, `T_MAX_BATTERY` 20
min; `fly_twin.py`, `twin_fleet19_r50_tmax20.json`, `twin_fleet19_r50_tmax20_mission_end.json`): split chain, 15 slots, 7
link, 87.0 %, sweep 4.8 m/s. **No hard-constraint event** (0 separation, collisions, fence, flat, overtime), closest pair
25.0 m, longest sortie 1174.6 s, 37 sorties, 19 of 19 home, **10 of 10 sites found, 10 inside the deadline**, route to
the mast 93.41 %, 0 early exits, 0 turns missed, **0 safety-layer interventions** (list empty).

**Step 4, started 12:13:54 UTC** (`b10_flight.sh`, detached in the container, code synced to `test/cdawn_b10`):
`uavsim up b10_fleet19_headless.yaml --seed 836204161` (flight 3's `roi_seed`, read from its `ground_truth.json`), the
drone-free schedule check (the script flies only with 15 slots, `fleet_needed` 19 and `"split": true`), then the runner
with `b09_params_r50.yaml`, `--policy-mode conveyor --duration 3600`, no `--launch-until`. Estimate, not measured: about
6 wall hours.

**Step 2, done on the Mac while the flight runs** (it does not change the flown code). The three tools rebuild the
schedule from the code that runs them, and `7cf2bf5` plans a split chain at 50, so on flight 3's archive they stopped at
their own check against the logged turns (step 16's take-off). New `flown_schedule` (in `uavsim_conveyor_check.py`, used by
the line check too): rebuild with the analyser's own choice; if that does not match the `conveyor_schedule` turns (and,
from this runner on, its `split` flag), rebuild with `formation._design_classic`; otherwise fail. With it, **all six
output files of the three tools on flight 3 are byte-identical to B09's** (`step2_flight3/`, `*.err` names the design:
`_design_classic`). Where they assume fixed link slots: none labels drones by `n_link`; the line check orders drones by
slot coordinate `q`, which is the chain's order on both designs (slot q lies (q − 1) × `split_hop_m` along one curve
gate → arm → line), so it is right as it is. New tool `tools/uavsim_split_check.py` for what the split chain adds:
roles by `formation.is_link(ch, w, q)` at each sample's sweep coordinate; S4 (closest pair on the same layer, each pose
sample); S5 (tracking on a slot, on a slide, at the sweep's ends, by role); S6 (hops between drones on station in `q`
order with their roles, seconds and the longest span over `R_COMM`, mast → waiting entrant apart); S7 (interventions from
`mission_end`); S2 (closest search pose to given markers). On flight 3 it agrees with B09: same-layer closest 26.13 m
(B09: "during the fill 26.13 m, neighbours in the line"), station max 2.79 m (B09 2.80 m at 2 Hz), mast → waiting entrant
59.0 m (B09 59 m), 0 s with a station hop over 50 m, and markers 0, 1, 6, 9 at 116.3, 122.1, 91.6, 54.1 m from any search
pose (B09: all four beyond the line's reach). It also gives H3 (every pose against `ChainInputs.fence` from the run's
manifest: flight 3 23.23 m inside at the closest, the reviewer's 23.2 m) and H5 to ArduPilot's own `Disarming motors`
(flight 3: 38 landings, 26.3–26.98 s, 0 over 34.5 s; the reviewer's 26.29–26.98 s). Test
`tests/test_uavsim_runner_tools_schedule.py`; full suite **353 passed, 1 skipped**, every audit passes
(`verify_all_step2.txt`, 21 min 30 s with another session's suite running on the Mac).

**Step 4, flown (2026-11-18).** The script started at 12:13:54 UTC. The drone-free schedule check gave 15 slots, `fleet_needed` 19 and `"split": true`, and the runner ran from 12:16:52 to 17:56:32 UTC. The run ended on the schedule's own end (`all_home_after_line_end`, runner time 3061.3 s). Then came `uavsim down`, the pad and bag checks, the archive, and `ALL_DONE` at 18:14:59. Archive: `cdawn_20261118T121354Z.tar.gz`, the same SHA-256 on the machine and on the Mac. **`ground_truth.json` is byte-identical to flight 3's** (SHA-256 `2e812fa8…d357ca7d` for both): 19 pads gave the same layout.

**Step 5, checked on the Mac** from branch `b10` (the code flown plus step 2's tools). The analyser's own design rebuilt the schedule and matched the runner's logged turns (`*.err`: `formation.design`). The bag check, conveyor check, split check (`--markers 0,1,6,9`), line check (`--launch-until` = the line end, mission time 1897.67 s) and apron gap were run. The outputs are `*_flight.*` in the evidence folder.

---

## Result

Worker, 2026-11-18, one session on the Mac driving the simulator machine. Status: **done, awaiting review.** Every figure is from `uavsim` unless it says twin. **None is a result for the report until a reviewer has re-run H1–H5 from the pose log.** Times are runner time (= pose time) unless marked "mission time" (runner time − `t_start` 22.082 s). Evidence and every command: [`eval_results/uavsim_split_20261118/`](../../eval_results/uavsim_split_20261118/README.md).

**Flown:** `68cbef1`, 2026-11-18, 12:13:54–18:14:59 UTC, detached (`b10_flight.sh`). This is `7cf2bf5`'s autonomy, twin, eval and comms code, byte for byte, plus step 1's logging in the runner. Case: 19 drones (`b10_fleet19_headless.yaml`), `R_COMM` 50, `T_MAX_BATTERY` 20 min, `R_SAFE` 20 (`b09_params_r50.yaml`), `--policy-mode conveyor --duration 3600`, no `--launch-until`, `uavsim up … --seed 836204161`. Command: `b10_flight.sh` in the evidence folder.

**Archive:** `../uavsim_runs/cdawn_20261118T121354Z.tar.gz`, SHA-256 `6bd55885dc07cc3a166a4e5f8d94cc6f10eb7cc2838ce3089e3b231754e8280b`.

| # | Gate or figure | Twin dry run (`68cbef1`, seed 1) | Flight 3 (`uavsim`, `487ddea`, 20 drones, 16-slot line) | **This flight (`uavsim`, `68cbef1`, 19 drones, split chain)** |
|---|---|---|---|---|
| H1 | Closest airborne pair ≥ 20.0 m | 25.0 m; 0 separation violations | 24.94 m (between layers, apron) | **PASS: 25.00 m.** Drones 1 / 14 at runner time 573.8 s, between layers (45.2 / 20.2 m) at x −258 m: drone 1 going home over drone 14 on the arm. The next seven are 25.01–25.05 m, all between layers. 0 samples under 20 m |
| H2 | Every sortie ≤ 1200.0 s | 1174.6 s; 37 sorties; 0 overtime | 1161.53 s; 38 sorties | **PASS: 1161.66 s** (conveyor check; bag check 1161.6 s), 37 sorties, 0 over |
| H3 | Every pose inside x −399…250, y −250…250 m | 0 fence exits | 23.2 m inside at the closest | **PASS:** poses x −374.12 … 223.80, y −227.08 … 226.94 m. **22.92 m inside at the closest** (south). West 24.88, east 26.20, north 23.06 m. The fence recomputed from this run's manifest is the same box |
| H4 | 19 of 19 on the ground within 1.0 m of their pads | 19 of 19 home | 20 of 20, 0.01–0.07 m | **PASS: 19 of 19, 0.01–0.08 m** (pad check and bag check) |
| H5 | No landing over 34.5 s, scheduled descent start → ArduPilot's `Disarming motors` | — | 26.29–26.98 s (review) | **PASS: 26.27–27.01 s, median 26.62 s**, 37 of 37 with a disarm, 0 over 34.5 s. To the runner's `sortie_end`: max 27.84 s |
| S1 | Detection → `gcs_report` | 10 of 10 inside 10 s | 6 of 6, 0.03–0.17 s | **9 of 9 inside 10 s, 0.014–0.205 s** |
| S2 | Sites found; appearance → report; markers 0, 1, 6, 9 | 10 of 10 (layout of seed 1) | 6 of 10; markers 0, 1, 6, 9 at 116.3 / 122.1 / 91.6 / 54.1 m from any search pose | **9 of 10.** Appearance → report median 76.8 s, max 421.0 s (flight 3: 186.5, 440.3 s). **Markers 0, 1, 9 found**: closest search pose 5.06 / 4.96 / 4.54 m, reported at runner time 1848.6 / 883.2 / 1193.0 s. **Marker 6 missed**: closest search pose 65.9 m (drone 17, mission time 1575.2 s, slot q 15, at the sweep's end). This is as the plan predicted (`reach_3c9499f.txt`) |
| S3 | Route to the mast, share of airborne time (→ B02 if more than 3.0 points under the twin) | 93.41 % | 92.5 % | **93.3 %** (35573.7 of 38126.1 airborne s; bag check): 0.1 points under the twin. Not triggered |
| S4 | Closest pair on the same layer (→ B02 if under 25.0 m) | — (not measured in the twin) | 26.13 m (fill, neighbours) | **26.36 m** (search layer): drone 0 taking off into slot 1 (entry 20) and drone 18 on station there as a link, mission time 698.3 s, sweep middle, w −170.9. Next: 26.65 m (drone 4 on station, drone 5 entering, mission time 1077.0 s), then 26.81 m. Not triggered |
| S5 | Distance from the schedule, median / 95 % / max (→ B02 if the max on station or at the ends is over 10.0 m) | — | station 0.16 / 0.87 / 2.80 m; turns 0.12 / 0.58 / 1.44 m | Station (all) 0.18 / 0.81 / **10.27 m**. **At the sweep's ends 0.12 / 0.76 / 10.27 m**: drone 9, search slot q 7.62, mission time 520.8 s, while drone 16 (entry 17) entered. Middle of the sweep 0.20 / 0.84 / 9.52 m (drone 8, q 6.61, mission time 1701.8 s). Slide 0.22 / 0.70 / 10.27 m. Link role 0.07 / 0.47 / 5.58 m (drone 0, mission time 37.3 s, the fill). Slot 1's keeper while a drone enters: 0.01 / 0.10 / 0.44 m. **→ B02: triggered**, 0.27 m over 10.0 m |
| S6 | Longest hop between drones on station; seconds over 50 m (→ B02 if over 50 m for more than 2 s) | — (plan 40.0 m) | 0 s between drones on station; 483 of 632 s were mast → waiting entrant | **48.18 m** (drones 9 → 8, q 7.62 → 8.62, both search, mission time 520.8 s, the same moment as S5). **0 s over 50 m** between drones on station (5596 samples, median 40.26 m). Mast → waiting entrant 59.0 m (max 59.34). Mast → first drone on station: median 41.29, 95 % 63.67, max 79.07 m. Line check, drones ordered by slot: 555 s with a hop over `R_COMM` in the whole run, 455 s of them mast → slot 0 (the waiting entrant). Not triggered |
| S7 | Safety-layer interventions: count, acting, by tag and sweep (→ B02 if more than 10 acting in one phase, or any where the scheduled points were under 25 m apart) | **0 / 0** | not logged (`487ddea`) | **49 records, 40 acting.** By tag: station 34, home 4, enter 2. By sweep: end 20, middle 20. Scheduled points under 25 m apart: **0** (closest 25.04 m, the layer crossing at 573.8 s). 34 of the 40 are between chain neighbours (consecutive entries; both on station in 29, one of them not on station in 5), with scheduled points 29.3–38.7 m apart; the other 6 are a drone going home on 45 m over one on the 20 m layer. They come in about ten bursts of 1–5 records, at mission time 518–2012 s, with \|dv\| up to 3.04 m/s. **→ B02: triggered** (34 acting on station, over 10) |
| S8 | Apron: disarm → next arming from a pad within 25 m; climbs over a nearby descent | — | from `sortie_end` 8.97–10.01 s; ArduPilot → ArduPilot ≥ 10.16 s (review); 0 overlaps | 19 landings followed by such a take-off: **9.76–79.46 s, median 10.46 s** (`apron_gap`, from the runner's `sortie_end`; ArduPilot's disarm comes earlier, so the gap from it is longer). 0 negative; **0 climbs overlapping a descent** |
| S9 | Chain whole; last down; alarms; turns; real-time factor | twin: 37 sorties, 0 early exits, 0 turns missed (chain-whole time not recorded by `fly_twin.py`) | 355.7 s (16 airborne all connected; the brief's table gives 379.8 s); 2988 s; 4 alarms; 38 / 0 / 0; 0.14 | **Chain first whole at 354.3 s** (mission time 332.3 s; first `topology` event with 15 airborne, all connected). **Last drone down:** drone 17 at 3048.2 s (pose), `sortie_end` 3051.8 s, run end 3061.3 s. **6 loss alarms** (`silent_where_route_expected`: drones 17, 18, 6, 17, 0, 2; silent 6.2–58.2 s), each followed by `drone_recovered` within 0.76 s. **Turns 37 flown / 0 missed / 0 early exits**, 0 hand-overs. 17 `conveyor_takeoff_late` of 0.02–2.25 s, held 0 s (limit 13.8 s). Drone 0's first arming was refused twice (`Arm: Gyros inconsistent`, runner time 22.2 and 24.2 s). **Real-time factor 0.149** (3039.3 mission s in 339.7 wall min) |
| S10 | `formation.design` time on board | — | — | **1.267 s** on the simulator machine (`design_wall_s` in the runner's `conveyor_schedule`; built once and handed to every agent and the GCS). This is well under `policy.change_effect_s` (360 s). Mac: 10.8 s with a batch running (B02) |

### Differences from the twin, each with a guess at its cause (guesses, not checked)

1. **Safety-layer interventions: 40 acting against 0.** They are almost all between chain neighbours on station whose scheduled points are 29–39 m apart: above the layer's `sep` (`R_SAFE` + buffer = 25 m), but close enough that a closing speed of about 1 m/s over the CPA horizon predicts a pass under 25 m. *Guess:* in `uavsim` the beacons carry ArduPilot's measured velocity, which wobbles around the schedule's (tracking median 0.2 m, up to 10 m). In the twin the drones fly the schedule's velocity almost exactly, so no prediction falls under `sep`. Nothing came of it: the closest pair stayed at 25.00 m and the closest same-layer pair at 26.36 m. To reproduce it in the twin, give the beacons' velocity an error of `uavsim`'s size and count interventions.
2. **Tracking max 10.27 m at the sweep's end** (twin not measured; flight 3 2.80 m on the 16-slot line). It happened at mission time 520.8 s, during drone 10's burst of five acting interventions against drone 9 (mission time 518.5–519.5 s, sweep end), with drone 16 entering. *Guess:* the layer's push on drone 10 and drone 9's own avoidance moved drone 9 off its slot at the sweep's end, where the arm straightens and the line slides fastest. The split chain's slide and straightening also have no counterpart in flight 3's line.
3. **Sites 9 of 10 against 10 of 10.** Not comparable: the twin flies seed 1's layout and this flight flies flight 3's. The miss is marker 6, which the plan puts outside the split chain's reach. Against flight 3 on the same layout: **6 → 9 of 10**, the gain the twin predicted at 50 (07 D135).
4. **Longest sortie 1161.66 s against 1174.6 s.** The same 13 s gap as flight 3 (1161.53 against 1174.8 s). *Guess:* `uavsim`'s landings finish sooner than the twin's landing model.
5. **Route to the mast 93.3 % against 93.41 %**, 0.1 points apart. Closest pair 25.00 against 25.0 m: the same.
6. **6 loss alarms** (twin: not counted by `fly_twin.py`; flight 3: 4). *Guess:* the same cause as flight 3, the GCS expecting a route where the radio graph has none for 6–58 s. B04's D146 (drones judged lost only by their chain neighbours) is on `main` after `7cf2bf5` and is not in the code flown.

### What the autonomy must change (→ B02; B02 is closed, so to the brief that owns `cdawn/autonomy/`, now B04)

| # | What | Reproduce in the twin |
|---|---|---|
| a | **S7:** the safety layer acts between chain neighbours on station whose scheduled points never come within 25 m (40 acting, 34 on station, in about ten bursts). It moves drones off a schedule that was already safe. Decide whether the layer should predict from the scheduled velocity (or filter the measured one) for drones both on the shared schedule, or whether the bursts are harmless | Fly B10's case (19 drones, `R_COMM` 50, seed 1) with each beacon's velocity perturbed by `uavsim`'s tracking error and count acting interventions between neighbours |
| b | **S5:** off the schedule by 10.27 m at the sweep's end (drone 9, mission time 520.8 s), during (a)'s first burst. 0.27 m over the trigger, once | The same flight: tracking at the sweep's ends with and without (a) |
| c | Loss alarms (6, all false): **already addressed** by B04 D146, which is not in the code flown; B05 shows whether it holds in `uavsim` | — |

### Is the split chain at `R_COMM` 50 fit for the hand-in run (B05)?

**Yes, on the hard constraints and the scored figures; the two triggers above stay open.** 19 drones flew the full mission at the organisers' default range in `uavsim` with **no hard-constraint event**:
- closest pair 25.00 m;
- longest sortie 1161.66 s;
- every pose at least 22.92 m inside the fence;
- 19 of 19 drones home within 0.08 m of their pads;
- every landing 26.27–27.01 s to the disarm.

On the same layout as flight 3 it found **9 of 10 sites instead of 6**, the most the plan allows. Every report arrived inside 0.21 s, and the route to the mast was 93.3 % of airborne time, against 92.5 %.

Neither trigger is a hard-constraint event:
- (a) is the safety layer acting where no schedule conflict exists;
- (b) is one 0.27 m excess.

B05 should fly the split chain. Whatever (a) changes, it must be flown in `uavsim` again before the hand-in, since only `uavsim` shows the interventions. Wall time is about 5.7 h for this mission (real-time factor 0.149).

### For the reviewer

- **Pose checks to re-run:** `bag_check_flight.*` (H1, H2, H4, S3), `split_check_flight.*` (H3, H5, S4–S7, S2), `apron_gap_flight.*` (S8).
- **Archive:** `../uavsim_runs/cdawn_20261118T121354Z.tar.gz`, SHA-256 above. Flight 3's `ground_truth.json` is byte-identical.
- **Not verified:** the cause of the interventions (guess 1), and whether they changed tracking (guess 2). No disturbance was injected.

---

## Review

Reviewer, 2026-11-19 (a fresh session on the Mac; 07 D148). Evidence: [`eval_results/b10_review_20261119/`](../../eval_results/b10_review_20261119/README.md).
**Verdict: accepted with follow-ups. W2.9 ☑.**

**Re-run from the raw pose log, with no project code** (B09's reviewer's own decoder and scripts, unchanged; archive
SHA-256 and its `SHA256SUMS` checked). Every hard gate reproduces:

| Gate | Worker | Reviewer (pose log) |
|---|---|---|
| H1 closest airborne pair | 25.00 m (1 / 14, 573.8 s) | **25.001 m**, the same pair and time; 0 samples under 25 m |
| H2 longest sortie | 1161.66 s, 37 sorties | **1161.66 s** (drone 18), 37 sorties, 0 over 1200 s |
| H3 fence | 22.92 m inside (south) | **22.9 m** (W 24.9, E 26.2, S 22.9, N 23.1) |
| H4 home | 19 of 19, 0.01–0.08 m | **19 of 19**, 0.009–0.077 m |
| H5 descent start → disarm | 26.27–27.01 s | **26.27–27.02 s**, 37 of 37, 0 over 34.5 s |
| S3 route to the mast | 93.3 % | **93.31 %** |
| S7 interventions | 49 / 40 acting | **49 / 40** (from `mission_end`) |

The runner change (step 1) was read: it gathers every safety layer once and writes the twin's "acting" rule. The suite
passes on the merge (`verify_all_merged.txt`: 373 passed, 1 skipped, every audit). S4, S6 and S2 were not recomputed by
the reviewer; they come from the worker's `uavsim_split_check.py`, whose output on flight 3 matched B09's numbers.

**Findings**

1. **S5 is not caused by the safety layer, as far as the log shows** (corrects guess 2). The 10.27 m is drone 9 on the
   slide from slot 7 to slot 8 at the sweep's end. **Drone 9 has no safety-layer record in the whole window.** Drone 10's
   burst moved drone 10 by at most 0.12 m. Three seconds later drone 10 left its own point by 9.01 m, again with no
   record. Both happen while the scheduled distance between 9 and 10 falls from 40.0 to 32.9 m and back in about 6 s,
   where the arm straightens (`s5_trace.txt`). The cause is open; it looks like ArduCopter lagging a sharp turn in the
   scheduled path. Drones 9 and 10 stayed at least 29.8 m apart, and the 8–9 hop reached 48.1 m (under `R_COMM` 50). **→ B04** (owner of `cdawn/autonomy/`), as item (b) of the
   Result.
2. **S7's mechanism is in the code, as guess 1 says.** `SafetyLayer._conflict` predicts each neighbour from its beacon,
   which in `uavsim` carries ArduPilot's measured velocity (`runner.py`, `Beacon(... u.tel.vel ...)`). It predicts the
   drone itself from its commanded velocity, with `sep` 25 m and `cpa_horizon_s` 6.0 s. Two neighbours 29–39 m apart trip it
   with a closing error of (29 − 25) / 6 ≈ 0.7 m/s. That is a guess at the trigger, not measured. It never mattered for
   separation: 40 acting, 0 with scheduled points under 25 m, closest pair 25.00 m. Each one still moves a drone that was
   safe off its schedule. **→ B04**, as item (a).
3. **The loss alarms (6, all false) are on the code before 07 D146.** The B04 check flight of 2026-11-19 (`affc43e`,
   which carries D146; a new layout) measures them. Nothing to do here.
4. **The Result calls the split chain fit for the hand-in run at 50, and the reviewer agrees.** It had 0 hard-constraint
   events on re-run and 9 of 10 sites on the layout where the 16-slot line found 6, the plan's maximum. One layout is n = 1;
   the 2026-11-19 flight flies a fresh one.

**Follow-ups**
- (a) and (b) above → **B04** (the paragraph handed to the B04 session on 2026-11-19 is in 07 D148). B04 must not edit
  this brief.
- Whatever B04 changes for (a) or (b) changes how drones fly, so it is flown in `uavsim` by **B05** before the hand-in
  (B05's first flights).
- B10's tools (`uavsim_split_check.py`, `flown_schedule`) are B05's from now on.
