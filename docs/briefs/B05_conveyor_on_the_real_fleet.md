# B05 · The conveyor line flying the organisers' fleet, with the control panel, packaged

Status: **open, starts when B02 and B03 are accepted** · written 2026-11-16 by the reviewer · plan
steps **W2.3, W2.4, W2.5 (second half), W2.6, W9** in [05](../05_PLAN.md) · machine: **the
simulator machine** (campus network; not 00:00–06:00) · this is tier B of 00 §7 and half of what
is handed in (07 D64).

**Sketch, not yet a task (07 D91).** Written on 2026-11-16, before the conveyor had flown. It assumes the conveyor line is the mode that flies the organisers' fleet. **The reviewer who accepts B02 and B03 rewrites this brief against what they actually delivered**, or against the fallback if the kill criterion was applied, before a worker starts it. A worker handed this file unrevised stops and says so.

Read first: `CLAUDE.md`, `docs/STATUS.md`, 00 §4 and §8, `docs/10_UAVSIM_BACKEND.md`, the Results
of B02 and B03, B03's working rules for the machine (they apply here unchanged).
Files: `cdawn/backends/uavsim/`, `tools/uavsim_*`, `scripts/`, the `uavsim:` scenario block,
`docs/10`. If the real fleet shows a fault in `cdawn/autonomy`, fix it **on the Mac side in the
twin first** (a test that reproduces it, then the fix), then fly it: never patch the autonomy only
for the simulator.

## Order

1. **Four drones, conveyor mode, short battery** (as W2.1: `T_MAX_BATTERY` 6 min so every drone
   rotates). Gate: `tools/uavsim_bag_check.py --r-safe 20 --t-max-s 360` exits 0; every drone on
   its pad; at least one rotation step and one find reported.
   Extend `uavsim_bag_check.py` with `--r-comm R --gcs X Y Z`: from poses alone, the share of
   airborne time each drone had a multi-hop path to the GCS, and the longest hop in the chain.
   That is what the judges can compute `[S27]`; it must agree with our own connectivity metric.
2. **Eight drones, then the fleet B03 says the machine can afford**, default parameters
   (`R_SAFE` 20, `T_MAX_BATTERY` 20). Start with a 10-minute run, then a full mission.
3. **W2.3 control from outside** (`cdawn/backends/uavsim/inject.py`): switch a drone off (we
   command our own aircraft to land where it is and go silent; never touch the world `[S17]`),
   radio off for one drone, bit-error rate, `R_COMM`, `R_SAFE`, `T_MAX_BATTERY`, an emergency
   region. The same commands the twin's panel sends, over the same server interface, so the
   console drives either backend. Each is logged as a `disturbance` event.
4. **W2.4 silent failure:** stop one drone's SITL process from outside our code. The chain must
   notice from silence and repair.
5. **W2.5 one command.** From a fresh clone of the organisers' repository plus ours:
   `scripts/install_in_container.sh` then one start script runs the mission headless and leaves
   the archive and our logs in a folder. A one-page runbook in `docs/10` §2. Changed ports, fleet
   size and `params.yaml` need zero edits (W9.2).
6. **W2.6 full missions for the hand-in:** three clean archives on fresh layouts (W9.4), each
   passing `uavsim_bag_check.py` for separation, flight time and connectivity, plus one run with
   a drone switched off and one with a bit-error rate set, kept with their SHA-256 in
   `eval_results/uavsim_full_<yyyymmdd>/`.
7. **W9.1 clean rehearsal:** a fresh container, the runbook only.

## Side step: two flights at once (time-boxed, 07 D134)

Do this once, early, beside the first long flight of step 2. A 16-drone flight takes about 4.5 hours
of wall time (B09), and one flight used about 4.5 of the machine's 24 cores, so a second flight beside
it would nearly double what this brief can fly before 2026-11-27. On 2026-11-17 a second container
(bridge network) froze twice at start-up at 3.9 s of simulated time, with lockstep warnings
(`Drained n packets`, `Duplicate input frame`) the main container never shows, and the cause was not
found; the main flight's real-time factor did not change (B09, Progress before flight 1).

- **Keep the bridge network for the second container.** `uavsim` assigns fixed ports per drone
  (`14650 + 10·i`, `14750 + i`, `5760 + 10·i`; MAN §4.3), so two simulations on `--network host`
  would collide. Each container needs its own loopback.
- **Check first what the two containers share.** If both mount the same organisers' folder at
  `/workspace`, the second `uavsim up` writes its run state, manifest and generated world into the
  same paths as the first. Give the second container its own copy of the organisers' repository
  (same commit, `d42d39e`) and its own `test/` folder, and start it from the saved image.
  Write down in the Progress note exactly how each container was started (`docker inspect`), so the
  difference is on record whatever the outcome.
- **Order:** 1 drone, then 4, then the real case, each beside a flight that is already past its
  take-offs (never during the main flight's first take-offs). Start nothing between 00:00 and 06:00.
- **Pass:** the second flight reaches take-off and finishes with no `LinkStalled`, no lockstep
  warnings, and both flights keep their lone real-time factor within 10 %; the main flight's archive
  passes its usual checks.
- **Stop rule:** one hour of work in all. Any freeze at start-up, or the main flight slowing by more
  than 10 %: stop, record what was tried and seen, and fly one at a time, back to back, for the
  rest of Stage 2. Do not come back to this.

## Gate

The gates of 05 W2.3–W2.6 and W9.1–W9.4. Above all: **no archive that is handed in contains a
separation below `R_SAFE`, a flight above `T_MAX_BATTERY`, a hop above `R_COMM` in the chain, or a
drone that did not end on its pad.** An archive that breaks one is not handed in, whatever else it
shows.

## Decisions already taken

- Fleet size for these runs: B03 step 1 and 00 §8 row 6.
- If a full mission cannot be completed without a hard-constraint breach by **2026-11-27**, hand
  in tier A for this path (00 §7, 00 §8 row 1): the best breach-free archive, however small, and
  the limitation stated in the report. Do not ship a breach.
- The twin and the real fleet must run the **same** autonomy commit for the hand-in.
- Differences between twin and real fleet that this brief finds go back into the twin's
  calibration (B02 Part 1's tool) and into the report's comparison table.

## Report back

`## Result`: per step, the archive, its checks and what was learned; the runbook; the list of
twin-against-real differences; what tier was reached. Status **done, awaiting review**.
