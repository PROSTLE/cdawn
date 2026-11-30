# Final twin batch for the Stage 2 report (2026-11-29/30): T1, T2, T4 of SUBMISSION_PLAN §4

**Twin only**: our simulator on the Mac, never `uavsim`. Every number in `table_s10.md`, `table_s7.md`,
`robustness.*` and `table_500_fleet20_vs_24.md` is made by `summarise.py` from the JSON records in `rec_1km/` (1 km
forest, `uavsim_forest_1000`, **fleet 24**) and `rec_500/` (500 m forest, `uavsim_forest_500`, **fleet 20**, the
organisers' 500 m fleet). One record per flight: `<mode>_<profile>_r<R_COMM>_s<seed>[_n<fleet>].json` (fleet 20 adds
`_n20`). `rec_500_fleet24/` keeps the first 500 m batch, flown at fleet 24; it is used only for the fleet comparison.

## Set-up

- **Code:** `git archive` of `main` `217af60` (`cdawn/` and `scenarios/`), whose flying code is the hand-in commit
  `81beeb5`'s. One local change: `scenarios/forest_1km.yaml` `mission.duration_s` 2400 → **3500** (the line's end runs
  to about 3450 s; 2400 s hid Q4's breach, 07 D262). Each record's `provenance.code_version` says `217af60`.
- **Design:** `policy.mode conveyor` (the hand-in design), seeds 1-10 varied as B04's (`--vary`: take-off delays, dead
  time, loss times, the drone lost), R_COMM 50 and 100 m, R_SAFE 20 m, T_MAX_BATTERY 20 min. **Fleet 24 on 1 km
  (every pad), fleet 20 on 500 m** (the organisers' 500 m fleet, as SUBMISSION_PLAN §4 T4 asks; the harness's `{"fleet": 20}`). The code has no branch
  on area size; the fleet is the only set-up difference between the worlds' configurations.
- **Profiles** (`scenarios/eval_profiles.yaml`): baseline, fail1, fail2, fail3 (1, 2, 3 random airborne drones switched
  off at once at 450-1050 s), gcs_outage (GCS radio silent 90 s, starting 450-1050 s), ber_1e-4 (bit-error rate 1e-4 on
  every link from 300 s), emergency (a new emergency region at 900 s), combined. 160 flights per world.
- **Harness:** `harness/h1km/` and `harness/h500/` (`fly15.py` runs `fly.py` beside it; copies of
  `eval_results/km1000_20261123/fly.py` and `eval_results/f500_c0dc131_20261129/fly.py` with B15's design cache). At
  about 22:33 and 22:36 IST on 29 Nov, after the first batch had started, two output-only lines were added: the record
  also keeps the twin's `mission_end` packet counts (`network`, for PDR) and the disturbance-related events
  (`dist_events`, for the §7 table's detection and response times). The flight itself is unchanged. The records
  written before that (11 at 1 km, 12 at 500 m fleet 24) were flown again with the patched harness after the batch; the
  first copies are in `prepatch_1km/` and `prepatch_500/` (fleet 24). **All 23 re-flights give metrics identical to
  their first copies** (every key of `metrics`), so the patch changed no flight and a seed repeats exactly. The fleet-20
  batch was flown with the patched harness throughout.
- **Commands** (in `final_twin_20261129/`, a folder beside the repository on the Mac):
  - fleet 24: `bash run.sh 1km 4` and `bash run.sh 500 3` (`harness/run.sh`), started about 22:19 IST on 29 Nov; 500 m
    done 03:57, 1 km done 05:01 IST on 30 Nov; re-flights by `../final_t3t5_20261130/harness/run_after.sh` (done 05:19).
  - fleet 20 (500 m): `bash run_f20.sh 3` (`harness/run_f20.sh`: `h500/fly15.py … '{"fleet": 20}'`), 10:47 to 13:40
    IST on 30 Nov, into `rec_500_f20/`, copied here as `rec_500/`.
  - Flight logs were deleted after each record was written (disk), so the records are the evidence. 0 flights errored
    in either batch.

## Files

| File | What |
|---|---|
| `table_s10.md` | template §10: per world and R_COMM, baseline and each disturbance, mean ± std over seeds |
| `table_s7.md` | template §7: one row per disturbance: detection, response, recovery, mission impact against baseline on the same seeds |
| `robustness.csv`, `robustness.png` | template §7.3: sites found, reports inside 10 s and route to the mast against 0-3 failures, 1 km (fleet 24) and 500 m (fleet 20) |
| `table_500_fleet20_vs_24.md` | 500 m only: fleet 20 against fleet 24, same seeds, per profile |
| `summarise.py` | makes all of them from the records: `python3 summarise.py` (needs matplotlib for the PNG only) |
| `rec_1km/`, `rec_500/` | the records the tables use (1 km fleet 24, 500 m fleet 20) |
| `rec_500_fleet24/` | the first 500 m batch at fleet 24 (fleet comparison only) |
| `prepatch_*/` | first copies of the flights flown before the harness patch (fleet 24) |
| `harness/` | the scripts that flew them (`run.sh`, `run_f20.sh`, `h1km/`, `h500/`) |

Metric definitions are in `summarise.py`'s docstring (they are `cdawn/eval/metrics.py`'s), with one change of counting:
**sites found and completion rate count the 10 marker-plate sites only.** In `emergency` and `combined` the twin also
places a survivor at the emergency mark; it has no plate, so our RGB-only drones can never report it, and `uavsim`
places none (`eval_results/emergency_diag_20261130/README.md`). It is left out of sites and completion and the
emergency is reported as region coverage ("region covered N/10, X s after marking", 07 D154). The priority score is the
metric's own and still counts that survivor (marked * in `table_s10.md`).

## Results (twin; mean ± std over seeds 1-10; full tables in `table_s10.md`, `table_s7.md`)

| World (fleet), R_COMM | sites found (baseline) | inside 10 s: baseline / fail1 / fail3 | route to the mast: baseline / fail3 | report PDR (baseline) | closest pair, all 80 flights (m) | hard-constraint events, all 80 flights |
|---|---|---|---|---|---|---|
| 1 km (fleet 24), 50 | 10.00 ± 0.00 of 10 | 5.60 ± 1.51 / 5.30 ± 1.95 / 4.80 ± 1.99 | 0.782 / 0.714 | 0.855 ± 0.067 | 24.09 | 0 |
| 1 km (fleet 24), 100 | 10.00 ± 0.00 of 10 | 6.80 ± 1.03 / 6.30 ± 1.49 / 5.60 ± 1.26 | 0.773 / 0.718 | 0.975 ± 0.031 | 22.80 | 0 |
| 500 m (fleet 20), 50 | 10.00 ± 0.00 of 10 | 9.80 ± 0.42 / 9.60 ± 0.52 / 6.80 ± 1.69 | 0.922 / 0.657 | 1.000 ± 0.000 | 24.00 | 0 |
| 500 m (fleet 20), 100 | 10.00 ± 0.00 of 10 | 10.00 ± 0.00 / 10.00 ± 0.00 / 10.00 ± 0.00 | 0.980 / 0.955 | 1.000 ± 0.000 | 22.64 | 0 |

- **Every one of the 320 flights (and the 160 fleet-24 500 m flights) found all 10 marker-plate sites, with 0
  hard-constraint events** (collisions, separation violations, geofence exits, flat batteries, sorties over T_MAX);
  closest pair 22.64 m at R_SAFE 20; longest sortie 1174.6 s of 1200. Disturbances cost reports inside 10 s and route
  to the mast, never sites.
- **Recovery** (07 D121: every slot of the line held again) at 1 km, R_COMM 50: one loss 281 ± 200 s; three at once
  518 ± 186 s, and for 9 of 30 losses the line stayed one slot short until its end ("never"). At 500 m fleet 20,
  R_COMM 50, three at once: the line is never whole again (30 of 30 losses "never"). A lost drone is known at once
  because the GCS issues the panel's switch-off itself (07 D145); that is not a silence detection.
- **GCS outage (90 s):** the drones fly on; the GCS plans again 0.3 ± 0.1 s after its radio returns; route to the mast
  −0.032 (1 km, 50).
- **BER 1e-4:** no measurable cost (report PDR equal to baseline, inside 10 s within 0.1; detection-to-GCS p50 +0.2 to
  +0.4 s). Reports are carried by ARQ and store-and-forward, so a dropped frame delays rather than loses.
- **New emergency:** region covered 10/10 every time: 803 s after marking at 1 km R_COMM 50, 199 s at 100; 83 s and
  70 s at 500 m fleet 20. The twin's plateless survivor is left out (see above); do not claim it is found.
- **Report PDR below 1 at 1 km R_COMM 50 (0.855 ± 0.067):** about one report packet in seven is never delivered, yet
  completion is 1.000 in every flight (the mechanism is not traced from these records). At 500 m fleet 20, R_COMM 50,
  PDR is 1.000 at baseline but falls to 0.804 ± 0.088 under fail3 and 0.909 ± 0.063 under combined (fleet 24:
  0.911 and 0.999).
- `robustness.png`: in the first panel all four lines sit at 10 (sites are not lost to failures), so they overlap.

### 500 m: fleet 20 against fleet 24 (`table_500_fleet20_vs_24.md`)

- **Undisturbed and single-fault flights are the same at both fleets** (baseline, fail1, gcs_outage, ber_1e-4,
  emergency): inside 10 s equal, route to the mast within 0.011, PDR equal, closest pair equal or within 0.2 m. This
  matches the earlier fleet curve (fleets 19-24 nearly identical), which was flown undisturbed.
- **Multiple losses at R_COMM 50 cost more at fleet 20**, which has 4 fewer spare drones: inside 10 s fail2 8.20 vs
  9.00, fail3 6.80 vs 8.90, combined 7.20 vs 9.20; route to the mast fail3 0.657 vs 0.829, combined 0.713 vs 0.884;
  unrecovered losses fail3 30 of 30 vs 9 of 30. At R_COMM 100 the cost is small (route −0.011 at fail3, −0.008 at
  combined; inside 10 s 10.00 at both).
- Sites found 10/10 and 0 hard-constraint events at both fleets in every flight.
