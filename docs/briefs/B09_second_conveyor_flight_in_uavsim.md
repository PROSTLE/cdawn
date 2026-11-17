# B09 · The conveyor's second flight in the organisers' simulator: the gate after the fix, then 16 drones

Status: **waiting for brief B02's take-off change on `main`** (its Progress note names the commit) ·
written 2026-11-17 by the reviewer of B08 (07 D105) · plan step **W2.8** in [05](../05_PLAN.md) ·
machine: **the simulator machine** (campus network or VPN; Docker only; one flight at a time).

Read first: `CLAUDE.md` (§3.1 and §5), `docs/STATUS.md`, `docs/10_UAVSIM_BACKEND.md`, the Result and
Review of [B08](B08_first_conveyor_flight_in_uavsim.md), then this file. B08's working rules for the
machine and its "Rules" section apply here unchanged.

**Files this brief owns:** `cdawn/backends/uavsim/runner.py` (the conveyor hook only), `tools/uavsim_*`,
`eval_results/uavsim_conveyor2_<yyyymmdd>/`, a paragraph in `docs/10`. **Do not edit**
`cdawn/autonomy/`, `cdawn/twin/`, `cdawn/eval/` or their tests (brief B02).

---

## Why

The first flight (B08) had no hard-constraint event, but its closest pair was 23.56 m at the gate
against 26 m planned: drones 0 and 4 arrived at the waiting point at 6.6–8.5 m/s and went 3–7.5 m
past it (`eval_results/b08_review_20261117/arrival_speed.txt`). Brief B02 is changing the take-off
(B08 follow-up F1). Whether that change works is a statement about an ArduCopter, so it is
measured here and nowhere else (CLAUDE.md §3.1). Eight drones also say nothing yet about a line
long enough to search the area.

## What to fly

**Start only when B02's Progress note says the take-off change is on `main`.** If B02's end rule is
on `main` too, use it; otherwise end the run as B08 did (`--launch-until`).

1. **Flight 1: B08's case again**, so the two flights differ only by the code. 8 drones, `R_COMM`
   100, `T_MAX_BATTERY` 10 min, `R_SAFE` 20, launches to 1000 s, run until every drone is home;
   B08's commands and `params.yaml`. About 76 minutes of wall time (B08: 0.34 of real time).
   Twin dry run first, as B08 step 3.
2. **Flight 2, only if flight 1 has no pair below `R_SAFE` and no sortie over the limit: 16 drones,
   `R_COMM` 100, `T_MAX_BATTERY` 20 min.** The analyser gives 13 slots (4 link), 96.2 % of the area
   covered, a rotation period of 79.7 s and a fill of 69.9 s, and the line can be timed
   (`eval_results/b08_review_20261117/next_flight_sizing.txt`). **This case has not been flown in the
   twin with 16 drones**: fly it there first and put the two side by side. Launch long enough for
   the chain to be whole and for the first drone to rotate out (about 1500 s of launches; estimate:
   13 fills of 69.9 s, then a sortie of about 1180 s), then run until every drone is home.
   Estimate, not measured: 2 to 4 hours of wall time (B03: 0.317 of real time with 16 airborne,
   lower with drones on pads). Start it detached.
   Do not use a 10-minute battery with more than 8 drones: the analyser's line cannot be timed
   there (B08 review, finding a).
3. **If a flight breaches or cannot be completed**, that is a result: keep the archive and report.
   One more attempt is allowed after a fix that lies in the files this brief owns.

## What to measure and report

B08's table again for each flight, each value beside B08's and beside the twin's, plus:

| Quantity | B08's value | How |
|---|---|---|
| per take-off: speed 5 m before the waiting point, and how far past it towards the line | drone 0: 7.9 and 8.5 m/s, 6.78 and 7.51 m; drone 4: 6.8 and 6.6 m/s, 3.07 and 3.99 m; the other nine: under 6.2 m/s, under 1.6 m | `eval_results/b08_review_20261117/recompute_*.py` are the pattern (they hold B08's waiting point as typed values: take yours from the schedule) |
| closest airborne pair at the gate | 23.56 m | pose log |
| a slot keeper's distance from its slot while another drone enters | drone 7: up to 10.3 m | poses against `Schedule.where` |
| between neighbours in the line: smallest and largest distance, and seconds any hop of the chain is longer than `R_COMM` | not measured | pose log |
| arming → velocity control, per take-off | 7.0–9.0 s (15.1 s on the run's first) | event log |

**There is no pass mark.** A pair below `R_SAFE`, a sortie over the limit or a hop over `R_COMM` is
reported as found, with the archive and its SHA-256, and goes to brief B02 as a fault that can be
reproduced in the twin. Nothing from these flights is a result for the report until a reviewer has
re-run the pose-level checks.

## Report back

`## Result` at the bottom of this file, in B08's format: the commits flown, the commands, each
archive and its SHA-256, the tables, the differences from the twin with a guess at each cause
(labelled as a guess), what the autonomy must change, and whether the analyser's fleet at `R_COMM`
50 looks flyable. Records as usual: 06 §D, 07, 05 (◐), STATUS. Status **done, awaiting review**.
