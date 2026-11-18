# B05 · B04's fixes in the organisers' simulator, failures injected from outside, then the hand-in flights

Status: **open, ready for a worker** · rewritten 2026-11-19 by the reviewer of B10 (07 D149; the sketch of 2026-11-16 is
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

**The two-flights-at-once side step (07 D134)** was retried beside it in a fresh container (`meity_par2`). See
"Two flights at once" below for how it was run and how to read the result.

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

   Read the side step's result by its rule (below) and write it in Progress.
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

Steps 1–4 do not wait for B04. If B04 names a new gate commit while you are at step 2 or 3, fly the commit that was
latest when the flight started and write which in Progress.

**Dropped from the 2026-11-16 sketch:** the 4- and 8-drone steps. B08, B09 and B10 already flew full fleets.

## Two flights at once (07 D134): retried 2026-11-19, read the result, do not run it again

**How it was run.** Beside the undisturbed flight, after its take-offs, in container `meity_par2`:
- fresh from the saved image `cdawn/meity-uav-challenge:w1-20261116`, bridge network, `--init`;
- its own copy of the organisers' repository (`~/pushpak/meity_par`, `d42d39e`) at `/workspace`, the main flight's run
  folder read-only at `/main_runs`;
- **Gazebo and ROS 2 discovery kept inside the container**: `GZ_PARTITION=cdawnpar`, `GZ_IP=127.0.0.1`,
  `ROS_DOMAIN_ID=37`, `ROS_LOCALHOST_ONLY=1`.

On 2026-11-17 neither container set these. The main container uses the host network, so its discovery multicast reaches
the bridge network, and both simulations publish the same world and topic names. That is the reviewer's suspected
cause of the old freeze at 3.9 s (a guess; the organisers' own `uavsim/review.py` sets `GZ_PARTITION` for the same reason).
`meity_par1`, the 2026-11-17 container, already had its own repository copy. It held about 30 dead processes and was
stopped, not removed.

**What ran.** `par2_side.sh` flies 1 drone, then 4 (frontier mode, 240 s each), then the real case: 19 drones,
`affc43e`, a second fresh layout (`--seed 2014416983`). Each step runs only if the one before passed.

**How it was watched.** `par_watch.py` logs both flights' runner time every minute (`cdawn_runs/par_watch.tsv` in the
second repository copy). It writes `par_stop` if the main flight's 15-minute rate falls under 0.9 × its rate in the
15 minutes before the chain started, and the chain then stops its runner.

**Pass (B05's rule, unchanged):** the second flight reaches take-off and finishes with no `LinkStalled` and no lockstep
warning, and both flights keep their lone real-time factor within 10 %:
- the main flight against its own pre-chain rate;
- the second flight's whole-run factor against B10's 0.149;
- the main flight's archive passes H1–H5.

**If it passed:** fly two at once for steps 2, 3 and 5, the second in `meity_par2` set up as above. The 19-drone second
flight is then also a valid undisturbed flight on a third layout. **If it failed** (any freeze, `par_stop`, a step that
did not pass): fly one at a time for the rest of Stage 2 and do not come back to it. Either way, write the result and
its evidence in Progress, and 07.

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
- One flight per container. Times in runner time (= pose time); mission time marked.
- Every flight script refuses to fly unless `--schedule-only` gives the analyser's slots, fleet and split flag.
- Record as you go: 06 §D, 07 (next free D#; the checkout is shared, check every hunk before staging), 05 (◐, never ☑),
  STATUS. Push after each step; ask the user before a push that carries another session's commit.

## Report back

`## Progress`, dated, as you go. Then `## Result`:
- per step: the commit, the commands, the archive and SHA-256;
- one table, a column per flight (twin and `uavsim` apart), a row per hard gate and figure;
- the side step's outcome;
- the runbook;
- the twin-against-`uavsim` differences, for the report's comparison table;
- the tier reached.

Status **done, awaiting review**.

## Progress
