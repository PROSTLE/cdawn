# B03 · In the organisers' simulator: how fast it runs with a real fleet, and an apron that holds `R_SAFE`

Status: **done, awaiting review** (2026-11-17; step 4 not done) · written 2026-11-16 by the reviewer (review [R01](R01_review_20261116.md)) ·
plan steps **W2.2 (check), W2.5 (first half), W5.2 (`uavsim` side), W3.0 follow-up** in
[05](../05_PLAN.md) · machine: **the simulator machine** (x86-64, Docker only; reachable from the
campus network; **not available 00:00–06:00**) · runs in parallel with B02 · decisions: 07 **D62,
D63**.

Read first: `CLAUDE.md`, `docs/STATUS.md`, R01, `docs/10_UAVSIM_BACKEND.md` §2 (how to start the
organisers' container headless), `eval_results/uavsim_w21_20261116/README.md`.

**Files this brief owns:** `cdawn/backends/uavsim/`, `tools/uavsim_*`, the `uavsim:` block of
`scenarios/uavsim_forest_500.yaml`, `scripts/` for the organisers' container, `docs/10`.
**Do not edit** anything under `cdawn/autonomy/`, `cdawn/twin/`, `cdawn/models/`, `cdawn/comms/`:
brief B02 is changing those on the development Mac at the same time. Everything here is measured
with **tool scripts** that fly the drones directly through `link.py`, as `tools/uavsim_one_drone.py`
does; the agents are not involved until B05.

Working rules for this machine (they cost a flight when ignored on 2026-11-16):
- Start every run **detached inside the container** (`docker exec -d … bash -c "… > log 2>&1"`)
  and collect results afterwards. Never depend on the SSH session staying up.
- Always end a run with `uavsim down`, copy the archive to the Mac's `../uavsim_runs/` (never into
  this public repository: `run_info.json` holds the host name), and check it there with
  `python tools/uavsim_bag_check.py <archive> --r-safe 20 --t-max-s <limit>`.
- A test flight is still a flight: it must not break `R_SAFE` or `T_MAX_BATTERY`. If one does,
  record it in 06 §D as a breach.
- Install nothing on the host. Never commit the machine's address, login or the university's name.

---

## Step 1 — Real-time factor against fleet size (decides the fleet, 00 §8 row 6). Half a day

Nobody has measured how fast the organisers' simulator runs with more than four drones. The W2.1
README says about 0.33×; the run-2 archive's own start and end times give 492.7 simulated seconds
in 790 wall seconds (0.62×). Settle it.

- Write `tools/uavsim_scale_test.py`: for a fleet already up, take off every drone one at a time
  (25 s apart), climb each to 20 m, fly each out to its own point on a line `R_SAFE + 10` m apart
  **beyond the apron** (pads are 6 m apart: drones must not hover over neighbouring pads), hold
  for 180 simulated seconds with every camera subscribed and decoding, then bring them home and
  land **one at a time**. Record simulated seconds against wall seconds for the hold window (from
  `time_boot_ms` and the wall clock), CPU use of the Gazebo server, frames received and dropped
  per drone.
- Run it for fleets of **4, 8, 12, 16, 20 and 24** (edit a copy of the headless scenario's
  `fleet.count`; nothing else).
- Output `eval_results/uavsim_scale_<yyyymmdd>/README.md`: the table, and for each fleet size the
  wall-clock time a 2400 s mission would take.

**Gate.** The table exists for at least 4, 8, 12 and 16 drones; every archive passes
`uavsim_bag_check.py` for separation and flight time. Then apply 00 §8 row 6 and write the result
in `docs/STATUS.md`: which fleet size the `uavsim` hand-in run can afford.

## Step 2 — The apron procedure of D62, measured. One day

Today a landing takes 55–114 s and neighbouring landings push each other out. The new procedure
(07 D62): arrive on the return layer (`policy.search_agl_m + R_SAFE + policy.separation_buffer_m`
above the pad's ground) directly over the own pad, then descend straight down; one vertical
movement at a time among pads closer than `R_SAFE + buffer`.

- Write `tools/uavsim_apron_test.py`: four drones on neighbouring pads. Take off one at a time,
  each straight up to the search height then out 60 m east; then each in turn climbs to the
  return layer where it is, flies back to over its own pad, descends at
  `vehicle.descent_max_mps` to `uavsim.land_handoff_m`, centres and lands with the existing
  hand-over in `runner.py`'s pilot (reuse that code; do not copy it).
- Measure, per landing: arrival over the pad → disarm; where the time goes (descent, centring,
  ArduCopter's own landing); horizontal wander during the descent. Measure the shortest safe
  take-off interval (next drone starts when the previous one is `R_SAFE + buffer` clear in 3D).
- Try the final descent without the "within 1 m" stall: descend while within
  `uavsim.land_capture_r_m` and correct sideways on the way down.
- If two pads of this fleet are farther apart than `R_SAFE + buffer`, land those two at the same
  time once, and record the closest distance.

**Gate.** `eval_results/uavsim_apron_<yyyymmdd>/README.md` with: landing time (min, max over at
least 8 landings), take-off interval, closest airborne pair ≥ `R_SAFE` in every archive, every
drone within the pad radius. **Target: arrival over the pad → disarm ≤ 40 s.** Whatever is
measured, the worst value plus 20 % becomes `apron.landing_budget_s`, and the take-off interval
becomes `apron.takeoff_cycle_s`: tell the B02 session (write both numbers in `docs/STATUS.md`
"Handoff notes"; B02 owns the scenario's `apron` block and enters them).

## Step 3 — Packaging pieces that do not depend on the planner. Half a day

- **Our dependencies inside the organisers' container** (07 D56): `requirements-uavsim.txt`
  pinned for their Python 3.10, and `scripts/install_in_container.sh` that installs them into
  `test/cdawn_deps` and never touches the organisers' packages. From a fresh container: one
  command, then `python3 -m pytest -q tests/test_uavsim_*.py` passes there.
- **The twin image on real x86-64** (R01 follow-up): `docker build` of the repository's
  `Dockerfile` on this machine, `scripts/run.sh tests` (the whole suite), `scripts/run.sh batch
  --seeds 1 --profiles baseline`. Evidence in `eval_results/w30_x86_<yyyymmdd>/`.
- **W2.2 check.** The W2.1 runs already used our radio model. Show from `run2/events.jsonl` that a
  report made out of range was delivered only after a route existed (the 28 s report), and write
  the 06 §D row; if the log cannot show it, say what is missing.

## Step 4 — Optional, at most two hours, any machine

Detector tuning on the 276 saved frames (`../uavsim_runs/w15c_*/`, 20 m and 25 m):
`ArucoDecoder(params=…)` with a smaller `minMarkerPerimeterRate`, wider adaptive-threshold
windows, corner refinement. Report the per-frame rate at 25 m per marker before and after. The
trigger that matters is in 00 §8 row 2: ≥ 0.8 for **every** marker. Below that, stop: 20 m stays.

---

## Rules for this brief

CLAUDE.md §3 in full. Fair play: tools read `ground_truth.json` and the pose bag only **after**
`uavsim down`. Never RTL. Commit after each step with its evidence (CLAUDE.md §6); 06 §D rows, 07
change-log rows, 05 marks as ◐. The reviewing session sets ☑.

## Report back

`## Result` at the bottom of this file; Status **done, awaiting review** or **stopped**.
1. The real-time-factor table and the fleet the hand-in run can afford.
2. The apron numbers: landing time, take-off interval, the two values for the scenario.
3. Packaging: what a fresh container needs, command by command.
4. Every archive made, with its SHA-256, and its `uavsim_bag_check.py` output.
5. What you could not do and why.

## Worker progress and handoff (2026-11-17 02:10 IST; superseded by the Result below)

The first worker session hands over here because its context is full. A new worker session continues
this brief from this section; it does not need the old conversation.

**Done, committed and pushed.**
- Step 2: `eval_results/uavsim_apron_20261116/` (5 runs: 12 landings at 2 m/s, 34.25–37.0 s; 4 with
  the agents' 1 m rule; 4 at 3 m/s, 27.25–29.5 s). `apron.landing_budget_s` 45 and
  `apron.takeoff_cycle_s` 19 are in STATUS for B02 (36 s if the scenario's descent becomes 3 m/s).
  Decisions D76, D77.
- Step 1 gate: `eval_results/uavsim_scale_20261116/` (4, 8, 12, 16 drones; README applies 00 §8
  row 6: does not trigger). Decisions D82 (hold rows 60 m apart after the 8-drone 20.06 m near
  miss), D83 (no 24-drone run; last run at the analyser's `R_COMM` 50 fleet, 23 with the 3 m/s
  trial values).
- B02 review follow-up 5: the runner builds `SafetyConfig.from_scenario` (`9a13cb8`).
- Step 3, W2.2 check: `eval_results/uavsim_w22_check_20261116/`, `tools/uavsim_report_route.py`.

**Update 2026-11-17 05:00 IST: the 23-drone and 4-drone runs below are done, copied, checked and recorded (scale README addendum); items 1–4 are done. What remains is step 3 on the machine, step 4 and the Result.**

**Flying on the simulator machine (detached, queue `test/b03_chain8.sh` in the organisers' repo,
log `test/cdawn_runs/b03_chain8.log`).** 23 drones (`b03_scale23`, started 17:50 UTC 2026-11-16,
expected done about 23:00 UTC), then a 4-drone baseline (`b03_dead4`, about 20 min). Both log
command responses (`"ev": "response"`, B02 review follow-up 4). When `b03_chain8.log` says
`ALL_DONE`:
1. Copy each output folder (`test/cdawn_runs/b03_scale23_20261116T175037Z/`, the newest
   `b03_dead4_*`) into `eval_results/uavsim_scale_20261116/fleet23/` and `dead4/`, and each
   archive (its `ARCHIVE=` line in `test/cdawn_runs/b03_scale23.log`, `b03_dead4.log`) into
   `../uavsim_runs/`. Ignore `b03_scale23_20261116T174536Z/`: an aborted start, nothing flew
   (already listed in the README).
2. On the Mac: `shasum -a 256` and `python tools/uavsim_bag_check.py <archive> --r-safe 20
   --t-max-s 1200` for both; `python tools/uavsim_scale_table.py
   eval_results/uavsim_scale_20261116/fleet{4,8,12,16,23} eval_results/uavsim_scale_20261116/dead4
   --fit --predict 16,4 --predict 18,5 --json …/scale_table.json > …/scale_table.md`.
3. Add a 23-drone addendum to the scale README: the measured factor against the fit (D83 trigger:
   more than 25 % slower than predicted reopens D83), row 6 at 23 drones, and the response table.
   Follow-up 4: if the median response at the flown fleet exceeds 1.0 s, say that
   `vehicle.response_delay_s` must rise (B02 owns the scenario's `vehicle` block; tell it in STATUS).
4. 06 §D row, 07 change-log row, STATUS; commit (fetch first: other sessions rebase and push here).

**Then step 3 on the machine (nothing else may run during a scale run; the queue is then idle).**
- Packaging: `requirements-uavsim.txt` and `scripts/install_in_container.sh` are written but
  **untested and uncommitted**. Test from a fresh container of the organisers' image
  (`theamanansari/meity-uav-challenge`, digest in docs/10 §2), e.g. `docker run -d --name
  cdawn_fresh … sleep infinity` with the repo mounted, then `bash scripts/install_in_container.sh
  /tmp/deps` and `PYTHONPATH=/tmp/deps:$PYTHONPATH python3 -m pytest -q tests/test_uavsim_*.py`.
  The image's pytest is 6.2.5 and PyYAML 5.4.1: check the tests run on them. Remove the container
  afterwards. Mark 05 W2.5 ◐.
- Twin image on x86-64: `docker build` of the repository's `Dockerfile` on the machine, then
  `scripts/run.sh tests` and `scripts/run.sh batch --seeds 1 --profiles baseline`; evidence in
  `eval_results/w30_x86_<date>/`. Install nothing on the host.
- Optional step 4 (detector tuning on the saved frames in `../uavsim_runs/w15c_*`).
- Then `## Result` below in the brief's report format, Status **done, awaiting review**.

Machine rules learnt here: `pkill -f` inside `docker exec … bash -c` kills its own shell; kill by
PID (`docker exec <ctr> ps -eo pid,args`). Files the container writes belong to another user:
the host account cannot rename them. With more than 10 drones only the B03 scenario copies work
(D77).

## Result

Worker, 2026-11-16 18:30 IST → 2026-11-17 09:00 IST, one session. Status: **done, awaiting review**;
optional step 4 not done.

**1. Real-time factor and the fleet the hand-in run can afford**
(`eval_results/uavsim_scale_20261116/README.md`). All drones airborne, every camera decoded:

| Fleet | 4 | 8 | 12 | 16 | 23 |
|---|---|---|---|---|---|
| Factor, all airborne | 0.957 (repeat 0.960) | 0.670 | 0.450 | 0.317 | 0.199 |
| Factor, take-offs / landings | 0.57 / 0.64 | 0.31 / 0.35 | 0.21 / 0.23 | 0.15 / 0.16 | 0.09 / 0.11 |

A drone on its pad slows the simulator far more than one in the air; the Gazebo server stays at
2.3–2.7 cores (the machine ≤ 18 % busy), so more cores would not help. The 0.33 on record for four
drones was a progress print, not the factor. **00 §8 row 6 does not trigger**: at the conveyor's own
mix with 23 drones (18 airborne, 5 on pads) the measured factor is 0.138, about 4.8 wall hours per
2400 s mission (estimate from that factor); with today's 2 m/s descent the fleet is 20 and the fit
gives about 3.7 h (estimate). The `uavsim` hand-in run is sized for `R_COMM` 50. No 24-drone run
(07 D83, decided in a separate session at the user's request).

**2. Apron** (`eval_results/uavsim_apron_20261116/README.md`). D62 procedure, four drones on
neighbouring pads: arrival over the pad → disarm **34.25–37.0 s** over 12 landings (target ≤ 40 s
met); 37.25–38.0 s with the agents' 1 m rule; descent 2/3 of it, centring 0.25 s, ArduCopter's LAND
5 s. Shortest safe take-off interval 17.5–18.5 s. **`apron.landing_budget_s` = 45,
`apron.takeoff_cycle_s` = 19**, in STATUS for B02 (entered by B02). Trial at 3 m/s descent: 27.25–29.5 s
over 4 landings, budget 36 s if the scenario adopts that descent (analyser fleet then 23). Simultaneous
landing on far-apart pads: not testable with this fleet (its pads are at most 18 m apart).

**3. Packaging, command by command** (`eval_results/w25_packaging_20261117/README.md`). Inside the
organisers' container, from our code in `test/cdawn`:
`bash scripts/install_in_container.sh` (scipy 1.15.3 into `/workspace/test/cdawn_deps`, nothing else
touched), then for every run `source /opt/ros/humble/setup.bash` and
`export PYTHONPATH=/workspace/test/cdawn_deps:$PYTHONPATH`. From a fresh container: one command,
about 3 s, then 31 `uavsim` tests pass on their pytest 6.2.5. **Twin image on x86-64**
(`eval_results/w30_x86_20261117/`): builds; batch runs; tests 171 passed, 4 failed — B02's
`tests/test_twin_calibration.py` reads `eval_results/`, which the image excludes (to B02). The image's
test command had been collecting `tools/*_test.py` and erroring before any test: fixed.
**W2.2** (`eval_results/uavsim_w22_check_20261116/`): both W2.1 reports were delivered only once our
radio model gave a route (the 28 s report: no route in 26 state rows, one hop at the next).

**4. Every archive** (in `../uavsim_runs/`; `python tools/uavsim_bag_check.py <archive> --r-safe 20
--t-max-s 1200`, exit 0 for all):

| Archive | What | SHA-256 | Closest airborne pair | Longest airborne (s) |
|---|---|---|---|---|
| `cdawn_20261116T124644Z` | idle check, 16 drones (void, scratch) | `02ce5c2bdbd484c7bd41b11ad23e7f4b95f574f7fb575faa280f290addd8278c` | — (nothing flew) | 0 |
| `cdawn_20261116T130011Z` | apron run 1 | `a3fa3759b33c4133ce5c3dceef6166acc884ae6e1952c41a15b64d1c400d2fab` | 25.72 m | 164.4 |
| `cdawn_20261116T130818Z` | apron run 2 | `04bcd22b4e30b6608cecd3a804be7e75bc7538398ab1acd40438d3130a752d8a` | 25.72 m | 164.7 |
| `cdawn_20261116T131556Z` | apron run 3 (1 m rule) | `78324fcaf8cca318b4cb5ab4c5c068c20b9c28e83f399d4bb375604e8dc131d9` | 25.73 m | 172.2 |
| `cdawn_20261116T132345Z` | apron run 4 | `9d2341d56281aef0abaf0cd7b4c423c3ba242ffc5472e63c4426ea7e6d38b0be` | 25.73 m | 163.1 |
| `cdawn_20261116T133120Z` | scale, 4 drones | `d416ffbac2a7ced5de5dd64803d832c3e084a0778cc64b1bad3f570e6296e84d` | 28.72 m | 345.4 |
| `cdawn_20261116T134245Z` | scale, 8 drones | `b0ceb905c03afb3b35d0412eca02ef421e18685cf78979d27f76ca2edbe0a88e` | **20.06 m** (no margin; D82) | 476.2 |
| `cdawn_20261116T141533Z` | aborted start, 16 drones | `d77b0c2c221daff0b2d08b254b97df869e6403e0b87019166bc6618b36e9c511` | — (nothing flew) | 0 |
| `cdawn_20261116T141844Z` | scale, 12 drones | `f2bb22fbd7adc615fcc1df03c82cab5ea885e8f419b5eda1d731563a0256efc3` | 25.00 m | 588.7 |
| `cdawn_20261116T152701Z` | apron run 5, 3 m/s descent | `2410b947c2bad9caf540cdc2b867b6afa9260b7c5c1c36ced0614683556d704b` | 25.73 m | 143.5 |
| `cdawn_20261116T153409Z` | scale, 16 drones | `ea3d418dcb18636a62c43697205b8d08dda4aebf5723f61a73543c443a96ba43` | 25.01 m | 764.7 |
| `cdawn_20261116T174536Z` | aborted start, 23 drones | `78df9ff8ed34a00f9c7960c7f992071390ccf0ea96cd69bb5230ea9e69c47585` | — (nothing flew) | 0 |
| `cdawn_20261116T175037Z` | scale, 23 drones | `630a5a5d21b9c32e26f6c570b4176ddbcc2e1b020c2f796370ad94ad86d579e9` | 24.99 m | 1072.1 |
| `cdawn_20261116T230331Z` | scale, 4 drones (repeat, response baseline) | `2edbce61bdd04b2cd7eb46e1035e2b97c7782e1fb429aa4a95720fad1749628b` | 29.84 m | 335.2 |

Also made and never packed: `cdawn_20261116T141427Z` (aborted 12-drone start, nothing flew; folder
on the simulator machine only). No flight broke `R_SAFE` or `T_MAX_BATTERY`; no 06 §D breach row.
Every drone that flew landed on its own pad.

**5. Not done, and why.**
- **Step 4** (detector tuning on the saved frames): optional; not started, to hand in steps 1–3.
- **B02's four calibration tests fail in the twin image** (they need `eval_results/`): B02's file.
- **The organisers' image digest** on this machine (`d72f77cf…`) differs from Docker Hub's (`fffd75d1…`) only
  because `skopeo` re-packed the manifest: all 31 layer ids are identical (checked 2026-11-17). Not an issue.
- **Follow-up 6 of the B02 review** (fly D79/D80 in `uavsim`) needs our agents to fly: B05.
- Also done for the B02 review: follow-up 4 (command → first response median 0.75 s at 4 and at 23
  drones; `vehicle.response_delay_s` need not rise) and follow-up 5 (`SafetyConfig.from_scenario` in
  the runner). The organisers' reference scenario breaks fleets above 10 drones (D77): worth a
  line in the organiser e-mail.
