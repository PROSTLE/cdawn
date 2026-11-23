# FLIGHTS_PENDING row 2 in `uavsim`: R_COMM 40 → 100 at 300 s, R_SAFE 20 → 21 at 900 s (07 D209, D206, D197, D211)

Case: R_COMM 40 at the start ([`fq2_params_r40.yaml`](fq2_params_r40.yaml): B09's R_COMM 50 params with only R_COMM
changed), R_SAFE 20, `T_MAX_BATTERY` 20 min, fleet 20 (`fleet_needed` 19 + 1 spare), `--seed 1734979148` (B05's
switch-off layout), conveyor. Inject file [`inject_fq2.jsonl`](inject_fq2.jsonl): `set_param r_comm 100` at mission
300 s, `set_param r_safe 21` at mission 900 s. Container `meity_uav_challenge`.

## Two flights

1. **On `f6d5fe4`** (2026-11-22 20:35 UTC, script [`fq2_flight_f6d5fe4.sh`](fq2_flight_f6d5fe4.sh), `--duration 3600`).
   **The runner crashed at mission 900.15 s**, at the R_SAFE change, with 18 drones in the air:
   `ValueError: max() arg is an empty sequence` in `Schedule.last_landing_s`, called by the runner's end check. The
   successor line announced at 900 s had been cut before its first step, so it had no turns. Up to 921 s it matched the
   twin: the R_COMM 40 start on the 45 m line (spacing 0.88, D209) and `conveyor_change_kept` at the start and at 300 s
   (D206). Closest pair 25.03 m. Fixed by 07 D211 (`42142e5`); evidence for the fix in `../succ_line_end_20261123/`.
   Archive on the machine only (`uavsim_runs/cdawn_20261122T203528Z.tar.gz`; SHA-256 starts `af5dc29c`, ends `a024`).
2. **On `42142e5`** (this folder, [`flight_42142e5/`](flight_42142e5/)), script [`fq2b_flight.sh`](fq2b_flight.sh):
   the first script with `CODE`, `OUT` and `--duration 4200` changed. Its code folder differs from the first flight's
   only in `cdawn/autonomy/conveyor.py` (D211) and `gcs.py` (`fb7ec58`).
   - Started 02:04:16 UTC on 2026-11-23. Simulator up 02:06:01, schedule check 02:07:31 (identical to the first flight:
     15 slots, 7 link, split, covered 0.8603, `fleet_needed` 19, spacing 0.88). Runner exit 0 at 11:18:15 UTC, after
     **9 h 14 min of wall time**.
   - The runner ended on the schedule's own end (`all_home_after_line_end`, mission 3795.95 s).
   - **Archive `uavsim_runs/cdawn_20261123T020416Z.tar.gz`, SHA-256
     `11c2bc38d2eac7dd4876e906061200832103b638399fc5b74c9c0519c28085b6`**, the same on the machine and on the Mac.

Times are **mission** time (runner time − 23.098 s, the runner's `t_start`).

## Files in `flight_42142e5/`

- **From the machine:** the flight log, manifest, schedule, `bag_check.json` (the script's own run at 20 m),
  `pad_check.json`, `tracks.png` and `events.jsonl.gz`.
- **B10's four tools, run on the Mac from `main`** with the commands of `../uavsim_b05_20261119/README.md` step 0,
  using `P=../fq2_params_r40.yaml`:
  - `bag_check_flight.*` at `--r-safe 21`, which holds the whole flight to the later limit, and route to the mast at
    R_COMM 40;
  - `bag_check_flight_rcomm100.*`, the same with route to the mast at R_COMM 100, the live range from 300 s on;
  - `conveyor_check_flight.*`, `split_check_flight.*` and `apron_gap_flight.*`.
- [`fq2_checks.py`](fq2_checks.py) `<archive> <events>` → `flight_42142e5/fq2_checks.txt`. It covers:
  - the changes and the GCS's answers, and adoption by the drones;
  - take-offs per line, reports, runner gaps;
  - the closest airborne pair per window against the live R_SAFE;
  - every landing timed from pose, and climbs overlapping a neighbour's descent.

## Results (`flight_42142e5/`)

| Check | Twin (`../succ_line_end_20261123/twin_fq2_fixed_4200.json`, seed 1 layout) | `uavsim`, `42142e5` | File |
|---|---|---|---|
| Start on the 45 m line (D209) | `conveyor_change_kept` "no line fits" | **same**, at 0.2 s; spacing 0.88 | `fq2_checks.txt` |
| R_COMM 100 at 300 s (D206) | kept, "still valid" | **kept at 300.21 s, "still valid"** | `fq2_checks.txt` |
| R_SAFE 21 at 900 s (D197) | announced 900.2 s, last entry 28, successor 2439.9 s | **announced 900.21 s, last entry 28, successor 2439.9 s** (runner 2463.0); all 20 drones adopted it at 901.5 s | `fq2_checks.txt` |
| Successor flies (D211) | 10 take-offs 2414.0–2616.0 s | **10 take-offs 2413.95–2615.96 s** (entries 1–10) | `fq2_checks.txt` |
| Last landing | 3791.2 s | **3795.95 s** (`all_home_after_line_end`) | `fq2_checks.txt` |
| **H1** closest airborne pair against the live R_SAFE | 27.22 / 25.01 / 25.02 m | **27.26 m before 300 s, 25.00 m at 300–900 s, 25.02 m after 900 s; 0 samples below 20 / 20 / 21 m.** Whole flight 25.00 m against 21 m: `bag_check` exit 0 | `fq2_checks.txt`, `bag_check_flight.txt` |
| **H2** sortie ≤ 1200 s | longest 1175.0 s | **longest 1161.45 s**, 38 sorties, none over | `conveyor_check_flight.json`, `bag_check_flight.txt` |
| **H3** fence | 0 exits | **no exit** | `split_check_flight.json` |
| **H4** home | all home | **20 of 20 on their own pads within 0.10 m** (the spare never flew) | `pad_check.json` |
| **H5** landings | — | **38 landings from pose, 40 m → below 1 m in 20.0–20.3 s; 0 climbs from a pad within 25 m overlapping a descent.** The apron tool's FAIL line comes from it rebuilding only the first line, so it pairs entries 1–10 of the successor with entries 1–10 of the first line (descent-to-disarm "2368 s"). The same tool limit is noted in `../uavsim_b05_20261120/drop_f2/` | `fq2_checks.txt`, `apron_gap_flight.txt` |
| Runner | — | 3850 `state` records, largest gap 1.25 s, 0 `runner_slow_step`; 0 missed or withheld turns, 0 loss alarms, 0 battery faults | `fq2_checks.txt` |
| Safety layer | 88 actions | 72 records (52 acting), none below 20.95 m predicted | `events.jsonl.gz` (`mission_end`) |
| Sites | 10 of 10 found (seed 1 layout) | **10 of 10 found and reported** | `fq2_checks.txt` |
| **Reports inside 10 s** | 9 of 10 (seed 1 layout) | **5 of 10.** Markers 7, 6, 2, 5 and 3 were detected at 1431–1803 s, while the old line unwound after the 900 s change (last take-off 1234 s, successor from 2414 s), and reported 21–482 s later by store-and-forward. On this layout, undisturbed (`9907dca`) and F1: 10 of 10 | `fq2_checks.txt` |
| Route to the mast | — | 80.9 % of airborne time at R_COMM 100 (25.7 % at 40, the range before 300 s) | `bag_check_flight_rcomm100.txt` |

**Verdict:**
- The flight shows D209, D206, D197 and D211 as in the twin: the start on the 45 m line, the line kept at 300 s, the
  change announced at 900 s and the new line flown after it. H1–H5 pass, with every airborne pair at least 25.00 m
  apart against R_SAFE 21 after the change.
- **The cost of a late R_SAFE rise is the gap between the old line's last take-off and the new line's first: about
  1180 s with the chain shrinking.** Half the reports came late on this layout. D211 does not touch that gap: the twin
  is event-identical up to the successor's first take-off. Whether a small R_SAFE rise should keep the line is a
  design question for the user. The line keeps its 25 m (R_SAFE 20 + 5 m buffer); R_SAFE 21 + buffer asks for 26 m.
