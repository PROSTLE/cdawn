# B10 · The split chain's first flight in the organisers' simulator: `R_COMM` 50, the analyser's fleet

Status: **in progress** (worker, 2026-11-18; the flight is in the air) · written 2026-11-18 by the reviewer of B09 (07 D137) · plan step **W2.9** in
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
