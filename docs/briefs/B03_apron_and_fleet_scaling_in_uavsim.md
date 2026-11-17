# B03 · In the organisers' simulator: how fast it runs with a real fleet, and an apron that holds `R_SAFE`

Status: **open** · written 2026-11-16 by the reviewer (review [R01](R01_review_20261116.md)) ·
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

## Worker progress and handoff (2026-11-17 02:10 IST; the brief is not finished)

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
