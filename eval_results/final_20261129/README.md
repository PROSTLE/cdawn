# Final twin batch for the Stage 2 report (2026-11-29/30): T1, T2, T4 of SUBMISSION_PLAN §4

**Twin only**: our simulator on the Mac, never `uavsim`. Every number in `table_s10.md`, `table_s7.md` and
`robustness.*` is made by `summarise.py` from the JSON records in `rec_1km/` (1 km forest, `uavsim_forest_1000`) and
`rec_500/` (500 m forest, `uavsim_forest_500`). One record per flight: `<mode>_<profile>_r<R_COMM>_s<seed>.json`.

## Set-up

- **Code:** `git archive` of `main` `217af60` (`cdawn/` and `scenarios/`), whose flying code is the hand-in commit
  `81beeb5`'s. One local change: `scenarios/forest_1km.yaml` `mission.duration_s` 2400 → **3500** (the line's end runs
  to about 3450 s; 2400 s hid Q4's breach, 07 D262). Each record's `provenance.code_version` says `217af60`.
- **Design:** `policy.mode conveyor` (the hand-in design), **fleet 24** (every pad), seeds 1-10 varied as B04's
  (`--vary`: take-off delays, dead time, loss times, the drone lost), R_COMM 50 and 100 m, R_SAFE 20 m,
  T_MAX_BATTERY 20 min. SUBMISSION_PLAN §4 asked for fleet 20 on 500 m; this batch flew 24 on both worlds (the same
  configuration on both, the code has no branch on area size).
- **Profiles** (`scenarios/eval_profiles.yaml`): baseline, fail1, fail2, fail3 (1, 2, 3 random airborne drones switched
  off at once at 450-1050 s), gcs_outage (GCS radio silent 90 s, starting 450-1050 s), ber_1e-4 (bit-error rate 1e-4 on
  every link from 300 s), emergency (a new emergency region at 900 s), combined. 160 flights per world.
- **Harness:** `harness/h1km/` and `harness/h500/` (`fly15.py` runs `fly.py` beside it; copies of
  `eval_results/km1000_20261123/fly.py` and `eval_results/f500_c0dc131_20261129/fly.py` with B15's design cache). At
  about 22:33 and 22:36 IST on 29 Nov, after the batch had started, two output-only lines were added: the record also
  keeps the twin's `mission_end` packet counts (`network`, for PDR) and the disturbance-related events
  (`dist_events`, for the §7 table's detection and response times). The flight itself is unchanged. The records
  written before that (11 at 1 km, 12 at 500 m) were flown again with the patched harness after the batch; the first
  copies are in `prepatch_1km/` and `prepatch_500/`. **All 23 re-flights give metrics identical to their first copies**
  (every key of `metrics`), so the patch changed no flight and a seed repeats exactly.
- **Command** (in `final_twin_20261129/`, a folder beside the repository on the Mac):
  `bash run.sh 1km 4` and `bash run.sh 500 3` (`harness/run.sh`), started about 22:19 IST on 29 Nov; 500 m done 03:57,
  1 km done 05:01 IST on 30 Nov; re-flights by `../final_t3t5_20261130/harness/run_after.sh` (done 05:19). Flight logs
  were deleted after each record was written (disk), so the records are the evidence. 0 flights errored.

## Files

| File | What |
|---|---|
| `table_s10.md` | template §10: per world and R_COMM, baseline and each disturbance, mean ± std over seeds |
| `table_s7.md` | template §7: one row per disturbance: detection, response, recovery, mission impact against baseline on the same seeds |
| `robustness.csv`, `robustness.png` | template §7.3: sites found, reports inside 10 s and route to the mast against 0-3 failures, both worlds |
| `summarise.py` | makes the three from the records: `python3 summarise.py` (needs matplotlib for the PNG only) |
| `rec_1km/`, `rec_500/` | the records |
| `prepatch_*/` | first copies of the flights flown before the harness patch |
| `harness/` | the scripts that flew them (`run.sh`, `h1km/`, `h500/`) |

Metric definitions are in `summarise.py`'s docstring (they are `cdawn/eval/metrics.py`'s).

## Results (twin; mean ± std over seeds 1-10; full tables in `table_s10.md`, `table_s7.md`)

| World, R_COMM | sites found (baseline) | inside 10 s: baseline / fail1 / fail3 | route to the mast: baseline / fail3 | report PDR (baseline) | closest pair, all 80 flights (m) | hard-constraint events, all 80 flights |
|---|---|---|---|---|---|---|
| 1 km, 50 | 10.00 ± 0.00 | 5.60 ± 1.51 / 5.30 ± 1.95 / 4.80 ± 1.99 | 0.782 / 0.714 | 0.855 ± 0.067 | 24.09 | 0 |
| 1 km, 100 | 10.00 ± 0.00 | 6.80 ± 1.03 / 6.30 ± 1.49 / 5.60 ± 1.26 | 0.773 / 0.718 | 0.975 ± 0.031 | 22.80 | 0 |
| 500 m, 50 | 10.00 ± 0.00 | 9.80 ± 0.42 / 9.60 ± 0.52 / 8.90 ± 1.45 | 0.920 / 0.829 | 1.000 ± 0.000 | 24.00 | 0 |
| 500 m, 100 | 10.00 ± 0.00 | 10.00 ± 0.00 / 10.00 ± 0.00 / 10.00 ± 0.00 | 0.980 / 0.967 | 1.000 ± 0.000 | 22.64 | 0 |

- **Every one of the 320 flights found all 10 scheduled sites, with 0 hard-constraint events** (collisions, separation
  violations, geofence exits, flat batteries, sorties over T_MAX); closest pair 22.64 m at R_SAFE 20; longest sortie
  1174.6 s of 1200. Disturbances cost reports inside 10 s and route to the mast, never sites.
- **Recovery** (07 D121: every slot of the line held again) at 1 km, R_COMM 50: one loss 281 ± 200 s; three at once
  518 ± 186 s, and for 9 of 30 losses the line stayed one slot short until its end ("never"). A lost drone is known at
  once because the GCS issues the panel's switch-off itself (07 D145); that is not a silence detection.
- **GCS outage (90 s):** the drones fly on; the GCS plans again 0.3 ± 0.1 s after its radio returns; route to the mast
  −0.032 (1 km, 50).
- **BER 1e-4:** no measurable cost (report PDR equal to baseline, inside 10 s within 0.1; detection-to-GCS p50 +0.2 to +0.3 s). Reports
  are carried by ARQ and store-and-forward, so a dropped frame delays rather than loses.
- **New emergency:** the region is under a footprint 803 s after marking at 1 km R_COMM 50 (199 s at 100; 83 s and
  70 s at 500 m), every flight. **The survivor the twin places in the region is reported in 0 of 80
  flights** (`emergency` and `combined`, both worlds, both ranges): `sites_spawned` 11, `sites_found` 10. Known since B02
  (its history: "the emergency survivor in `combined` was not reported"); 07 D154 measures the response as the region
  covered. Do not claim the emergency site is found.
- **Report PDR below 1 at 1 km R_COMM 50 (0.855 ± 0.067):** about one report packet in seven is never delivered, yet
  completion is 1.000 in every flight (the mechanism is not traced from these records).
- `robustness.png`: in the first panel all four lines sit at 10 (sites are not lost to failures), so they overlap.
