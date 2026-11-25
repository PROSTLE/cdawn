# FLIGHTS PENDING: the `uavsim` flight queue

The one list of behaviours that are built and twin-tested but **not yet flown in `uavsim`**, in the order to fly them.
Separation and timing are proven only in `uavsim` (CLAUDE.md §3 rule 1), so anything that moves drones in a new way
belongs here until a flight shows it. B05 owns the simulator machine and flies these
([B05](briefs/B05_conveyor_on_the_real_fleet.md)); any session may add a row.

Last updated: **2026-11-25** (row 0b: B14 flight A flown, B failed, 07 D231); before that **2026-11-23**, code `f6d5fe4` (`main` with fault recovery 07 D204/D205 and B11 07 D206–D210). Row 1 flown. **Row 2 flew on `f6d5fe4` and the runner crashed at the 900 s R_SAFE change (07 D211); re-flown on `42142e5`: flown, H1–H5 pass.** Row 1 still holds with D211 (F1 has no R_COMM / R_SAFE change, so the changed code never runs there). Row 3 (B12, 07 D212/D213; on `main` since `3791c1f`, with H4 restated by 07 D214) ranked above the R_SAFE 25 and battery-drop flights: new drone motion for mission completion (25 %).

## Queue (fly top to bottom, one at a time, 07 D151)

All on layout `--seed 1734979148` (B05's switch-off world), so every flight compares with B05's undisturbed flight on
`9907dca` (route to the mast 93.3 %, 10 of 10 sites, `eval_results/uavsim_b05_20261119/flight_9907dca/`). Times in
the inject file are mission seconds. Commands for a live change: `set_param` with `r_comm`, `r_safe`,
`t_max_battery_min` (`cdawn/backends/uavsim/inject.py`); a switch-off is `fail_uav`.

| # | Flight | Settings | Live changes / injections | Proves (07) | Pass checks | Wall h | Status |
|---|---|---|---|---|---|---|---|
| 0 | **B13: the 1 km forest, first flight (fly first)** | `uavsim` at `d7e9ca8`/`bad46f6` or later **on the organisers' Docker image of 2026-11-24** (the old image is the 500 m world); fleet 24 (every pad), `R_COMM` 50, `R_SAFE` 20, `T_MAX_BATTERY` 20 min; scenario `uavsim_forest_1000` (the runner's default from B13's merge) | none (undisturbed) | 03 S68 / C13, 07 D222 (the band line), D223 (early outer-search pieces), D225 (their lanes stop at the band: more of them launch while the line rotates), D226 / D227 (pieces fly again until the end, climbs charged), D228 (landing spots two separations apart: check the closest pair at the spots) | **before take-off:** the run's `manifest.json` against S68 (extent ±500, GCS −615, 24 pads at x −624 … −606); `--schedule-only` shows the band line (R_COMM 50: spacing 0.95, 7 + 7 slots, fleet 18, 28.2 % of the area) and notes how long the GCS took to choose it (about 2.5 min of analyser time in the twin); **real-time factor** over the first 10 sim minutes (1452 trees, 24 drones; 0.138 at the 500 m conveyor mix, `uavsim_scale_20261116/`) to size the wall time; **after:** `uavsim_bag_check.py --r-safe 20 --t-max-s 1200` (no pair below 20 m, no sortie over 1200 s, fence margin), `uavsim_pad_check.py --events` (H4), the two early `excursion_launch` events near the start and their take-offs clear of the line's | estimate from the RTF | **queued** (B13, 2026-11-24) |
| 0b | **B14: the pivot line on 1 km (fly in place of row 0 when B14 merges)** | as row 0: the organisers' 2026-11-24 image, fleet 24, `R_COMM` 50, `R_SAFE` 20, `T_MAX_BATTERY` 20 min, `uavsim_forest_1000`, the console's conveyor start, on the merge commit of `b14-pivot-line` | none (undisturbed) | B14-1 (the start takes the band or the pivot, whichever covers more), the B14 review fix (a pivot chain's axis and sign from the GCS frame) | **before take-off:** `--schedule-only` shows a pivot line (R_COMM 50: gate (−567.5, 0), ±78.8°, 1 + 13 slots, spacing 0.95, fleet 18, 50.2 % of the area, period 74 s) and its `design_wall_s` (start-up; twin Mac 570 s for the first build, done before any drone connects: F3 in the B14 brief); **after:** `uavsim_bag_check.py --r-safe 20 --t-max-s 1200` (no pair below 20 m: the shortening ray's slides are planned up to the 9.09 m/s bound, simulated peak 7.6 m/s; no sortie over 1200 s; fence margin), `uavsim_pad_check.py --events` (H4); tracking of the ray slots, worst at the tip where its circle turns along the area's edges; take-offs on the 74 s period clear of the gate | estimate from row 0's RTF | **A flown 2026-11-24 on `5439ba7`** (branch, not merged; organisers' repository `1c84ba1` on the old image, 03 S70; `--seed 1734979148`, `--duration 3700`, 10 h 17 min wall, RTF 0.093): **H1–H5 pass** (24.94 m, longest sortie 1161.5 s, fence margin 28.21 m, 19 on pads + 5 on planned spots), pivot as built (14 slots, 50.18 %), first take-off at mission 0.2 s (F3), 8 of 10 sites, 6 inside 10 s, route to the mast 83.0 %; the twin on the same layout gives the same 8 sites and 6 inside 10 s. Archive SHA-256 `abc15c67…8d2f8792`. **B (R_COMM 100, gapped ray) flown 2026-11-25 and FAILED by a runner fault, not the design** (07 D231: GCS stalls of 32–48 s wall → 11 live autopilots judged dead → 7 drones hovered uncontrolled; 1.04 m, sorties to 3304 s). **B owed again after D231's two fixes: built as 07 D232; B re-flying on it (2026-11-25).** Evidence `eval_results/uavsim_b14_20261124/` |
| 1 | **F1: fault recovery** | fleet 20, `R_COMM` 50, `R_SAFE` 20, `T_MAX_BATTERY` 20 min | `fail_uav` at 500 s on the pad drone whose turn is next (twin: entry 18), at 900 s likewise (entry 24); names from the schedule on the run's manifest (`fly_twin_flight1.py` pattern) | D204, D205 | H1–H5 (`tools/uavsim_bag_check.py --r-safe 20 --t-max-s 1200`, `uavsim_pad_check.py`, `uavsim_apron_gap.py`); events: `turn_handover` 18 → spare, spare's `conveyor_entry` 18, `conveyor_skip` 24 (twin 955 s), `conveyor_skip_heard` from every drone on the line, no `conveyor_entry` 24; route to the mast against 93.3 % (twin 0.932); sites. Spec: `eval_results/fault_recovery_20261122/README.md` step 4 | ~7 | **flown** 2026-11-22 on `f6d5fe4` (6 h 48 min): H1–H5 pass (25.02 m), hand-over 18 and 37 → spare at 500.97 s, skip 24 at 954.04 s heard by all 18, no entry 24, route to the mast 94.2 % against 93.3 %, 10 of 10 sites inside 10 s. Archive SHA-256 `a02ffa1e28c7411393fff6f684ef6ad6709e30ac7ad3b37bc6e47e3306f263db`; evidence `6dee8c8`, `eval_results/uavsim_b05_20261122/f1/` |
| 2 | **Range 40 → 100, then R_SAFE up** | `R_COMM` 40 at the start, `R_SAFE` 20, `T_MAX_BATTERY` 20 min, fleet = `--schedule-only`'s `fleet_needed` + 1 | `r_comm` 100 at 300 s; `r_safe` 21 at 900 s | D209, D206, D197, D211 | schedule check shows a line at `R_COMM` 40 (refused before B11); no new line announced at 300 s; no airborne pair below 20 m before 900 s, 21 m after; sites (twin 10/9/10); H1–H5. **Twin dry run of the exact inject first: if any pair falls below the live `R_SAFE`, take D197 out and fly it alone (`R_COMM` 100, 20 → 21 at 190 s, `eval_results/airspace_20261121/`)** **D211: the successor announced at 900.2 s launches** (twin: 10 take-offs 2414.0–2616.0 s, last landing 3791.2 s, closest pair after 900 s 25.02 m against 21 m, 0 hard-constraint events; `eval_results/succ_line_end_20261123/`); the runner reaches the successor's last landing, so fly it with `--duration 4200` (3600 would end the run with the successor in the air) | ~8 | **flown on `f6d5fe4` 2026-11-22, runner crashed at mission 900.15 s** (`ValueError: max() arg is an empty sequence` in `Schedule.last_landing_s`, called by the runner's end check: the successor cut before its first step had no turns), 18 drones still airborne, the spare never flew. What flew 0–921 s matches the twin: the R_COMM 40 start on the 45 m line (spacing 0.88, D209), `conveyor_change_kept` at the start and at 300 s (D206), `conveyor_change_announced` at 900 s (last entry 28, successor 2461.1 s); closest pair 25.03 m, `uavsim_bag_check` exit 0 over 3.3–921.7 s, all 10 sites passed over. No data after 900 s (the 21 m check could not run). Archive `uavsim_runs/cdawn_20261122T203528Z.tar.gz` on the machine (SHA-256 starts `af5dc29c`, ends `a024`). **Re-flown on `42142e5` 2026-11-23 (9 h 14 min, `--duration 4200`): flown.** H1–H5 pass: closest pair 27.26 / 25.00 / 25.02 m before 300 / 300–900 / after 900 s against 20 / 20 / 21 m, longest sortie 1161.45 s, 20 of 20 on their pads, 38 landings 20.0–20.3 s from pose with no neighbour climbing meanwhile. Kept at 0.2 and 300 s, announced at 900.21 s (last entry 28, successor 2439.9 s) as in the twin; **the successor flew: 10 take-offs 2413.95–2615.96 s, last landing 3795.95 s.** 10 of 10 sites, **5 inside 10 s**: five found at 1431–1803 s while the old line unwound (no take-off 1234–2414 s) came by store-and-forward. Archive SHA-256 `11c2bc38d2eac7dd4876e906061200832103b638399fc5b74c9c0519c28085b6`; evidence `eval_results/uavsim_fq2_20261123/` |
| 3 | **B12: search beyond the chain** (on `main` from `3791c1f`; fly that commit or later) | fleet 20, `R_COMM` 50, `R_SAFE` 20, `T_MAX_BATTERY` 20 min | none (undisturbed; the sweep starts by itself after 1800 s) | D212, D213 | events: `residual_area`, two `excursion_ordered` / `excursion_launch` (twin: line drones `uav_18`, `uav_0`, launches 1928 s and 1998 s, never the spare), `excursion_to_spot`, `excursion_landed_out`; sites delivered before 2400 s against the twin's 10/10 and against row 1's layout without B12; connectivity; H1–H5, **H4 as restated by 07 D214**: `tools/uavsim_pad_check.py <archive> --events events.jsonl.gz` exit 0, every drone on the ground within 1.0 m of its pad or of the spot its last `excursion_to_spot` names (both sweep drones `ON SPOT`, the rest `ON PAD`); the two spots at least `R_SAFE` + buffer apart and from every other land-out; H1 over the sweep drones' whole flight, landing included. Twin dry run on the flown commit first | ~7 | waiting |
| 4 | **R_SAFE 25 at the start** | `R_COMM` 50, `R_SAFE` 25, `T_MAX_BATTERY` 20 min, fleet `fleet_needed` + 1 (19) | none | D199, D200 | schedule shows `relay_spacing_fraction` 0.95; `uavsim_bag_check.py --r-safe 25 --t-max-s 1200`: no pair below 25 m; route to the mast against the twin's 0.885; sites; H1–H5. Spec: `eval_results/rsafe_start_20261121/README.md` | ~6–7 | waiting |
| 5 | **Battery drop** | `R_COMM` 50, `R_SAFE` 20, `T_MAX_BATTERY` 20 min | `t_max_battery_min` 10 at 300 s (B11's case B2) | D208, D192, D193 | no gap over 1.5 s between the runner's periodic `state` records after the drop; 0 `battery_fault_detected`; a successor line launches (twin: 19 launches); `tools/uavsim_drop_track.py`: home legs ≤ 10 m off the schedule; H1–H5 and apron gap. D193 shows only if a drone lands out | ~7–8 | waiting |

**Left out on purpose:** D207 (`R_COMM` dropped to 30: the line flies as built, no new motion; fly only with spare
time); D195, D196, D198 (flown in B05's Flight 1, `eval_results/uavsim_b05_20261122/flight1/`); D194 (rides on every
flight); B06's console proof flight (the user, 2026-11-22: not until the UI is finished; add it as a row then).

**If time runs out, drop from the bottom:** 5 first (lowest weight, and the drop path already flew in
`uavsim_b05_20261120/drop_f2/`), then 4 (a wider line only spaces drones further); if row 3 cannot fly before the hand-in
(no code freeze since 07 D221), B12 is handed in with `policy.residual: false` and its result stays a twin claim. Never drop 1 (fault recovery,
15 %, never flown).

**Wall time on 1 km** (measured 2026-11-24/25, fleet 24, the line to its last landing at about 3200–3300 mission s): **10 h 17 min per flight** script to `ALL_DONE` (RTF 0.071 in the first minutes, 0.093–0.096 over the flight; 1452 trees, 24 software-rendered cameras; `eval_results/uavsim_b14_20261124/`). Two flights a day at most. **On 500 m** (measured, full missions, fleet 19–20, `R_COMM` 50): 6.0–8.2 h (B09 flight 3 6.3 h, `9907dca` about 6 h,
switch-off re-flight 6.7 h, Flight 1 7.1 h, the drop flight with `--duration 4200` 8.2 h). The "4–5 h" in STATUS's B03
row is an estimate for a 2400 s mission. Do not cut a flight short with `--duration`: the checks need the line's end
and every drone home.

## How to fly one

Pattern: `eval_results/uavsim_b05_20261121/flight1/b05flight1.sh` and its inject file; machine rules in
[10](10_UAVSIM_BACKEND.md) §2 and B05's "Rules".
1. Twin dry run of the same case and inject on the Mac first (minutes); it also gives the drone names.
2. Copy the commit's tree to the machine as `test/cdawn_<name>/` with a `COMMIT` file (no `.git`, `.venv`,
   `eval_results`, `runs`), `chmod -R a+rX`. No Docker image rebuild: the flight runs inside the organisers'
   container with `test/cdawn_deps` on `PYTHONPATH`.
3. Copy the flight script, change only `CODE`, the `OUT` name, `--params` and `--inject`, and the schedule check's
   expected slots / `fleet_needed` / split (from step 1).
4. Start it detached: `docker exec -d meity_uav_challenge bash -c "bash /workspace/test/<script>.sh >
   /workspace/test/cdawn_runs/<name>.log 2>&1"`. Wait for `ALL_DONE`.
5. Archive to `../uavsim_runs/` (never into the repository), checks into `eval_results/uavsim_b05_<yyyymmdd>/`.
   Mark the row **flown** with the commit, the archive's SHA-256 and the evidence folder; a miss is written down, not
   re-flown.

**Saving machine time:** flights in this queue do not depend on each other's results, so a waiter script can start the
next one 60 s after the last prints `ALL_DONE` (B05 did this on 2026-11-19); one campus visit then covers two flights.
Check the last archive on the Mac while the next one flies.

## Keeping this list right when new features land

- **A new behaviour that moves drones in a new way** (new routes, timings, spacing, take-offs or landings; a reaction
  to a live change or a failure): add a row before it merges. Twin-only logic with no new motion (a filter, a message,
  a count) does not need its own flight; say which flight it rides on.
- **Combine** a new row into an existing flight only if all four hold: (1) one start setting per flight; (2) each live
  change or injection in its own time window, late enough not to hide an earlier one; (3) a switch-off on a drone the
  other change does not touch; (4) a twin dry run of the exact combined inject shows 0 hard-constraint events.
  Otherwise it is its own row.
- **Order** by score weight (02 §1: mission 25, communication 25, relay and roles 20, fault recovery 15, safety 10)
  × the chance the flight changes something (new drone motion ranks above logic the twin already carries over).
- **When the code under a flown row changes** (its `cdawn/autonomy/`, `cdawn/comms/` or the runner), set it back to
  **waiting** if the change touches what that flight proved; otherwise write "still holds on `<commit>`".
- ~~**After the autonomy freeze** (Wed 2026-11-25, 05 §2)~~ **No freeze since 2026-11-24 (07 D221); 1 km flights go first.** Before the hand-in this list becomes B05 step 5: the hand-in flights on the frozen
  commit. A row still waiting then is flown as a proof on the frozen commit or written into Known Limitations.
