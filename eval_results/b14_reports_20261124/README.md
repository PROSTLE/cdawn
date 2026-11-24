# B14-3: late reports, fault profiles and the 20-seed table on the pivot line (2026-11-24)

Twin only (macOS arm64, fleet 24, `uavsim_forest_1000`, varied seeds). **Nothing here has flown in `uavsim`.** Branch
`b14-reports`, cut from `b14-pivot-line` `5439ba7`. Every table is recomputed from the raw `events.jsonl` /
`judge.jsonl` by the scripts here (standard library, no project code). The raw logs stay on the development Mac
(`runs/` is gitignored): the runs replay from seed and commit.

| file | what it is |
|---|---|
| `diagnose.py`, `diag_r50.txt`, `diag_r100gap.txt` | every site found: who reported it first (line or outer-search drone), and why a late report was late (no route at detection, the route wait). Records `../b14_20261124/twin_29d5e8a/` (R_COMM 50, seeds 1–10) and `twin_gap_3c8aabf/` (R_COMM 100, gapped ray, seeds 1–5) |
| `reach.py`, `reach_r50.txt`, `reach_r100gap.txt` | share of outer-search drone-seconds with a route to the GCS, by distance from the apron |
| `run_faults.sh`, `faults_5439ba7/`, `batch_faults.log`, `faults_table.py`, `faults_table.md` | task 2: `fail3`, `relay_loss`, `ber_1e-4`, `gcs_outage`, R_COMM 50 and 100, seeds 1–5, on `5439ba7` (40 flights) against the undisturbed flights of the same seeds |
| `reconnect.py`, `reconnect_faults_5439ba7.md`, `reconnect_fail1_5439ba7.md` | per loss: seconds until every drone on the line has a route to the GCS again for one period (radio), beside 07 D121's recovery |
| `run_table.sh`, `table_5439ba7/`, `batch_table.log` | task 3: the pivot line on `5439ba7`, R_COMM 100 seeds 1–20 and R_COMM 50 seeds 11–20, `baseline` and `fail1` (60 flights; R_COMM 50 seeds 1–10 are `../b14_20261124/twin_29d5e8a/`, the same R_COMM 50 design) |
| `run_band.sh`, `band_66f9f91/`, `batch_band.log` | `main`'s band on `66f9f91` (as `../km1000_20261123/roll_66f9f91/`), seeds 11–20 (40 flights) |
| `final_table.py`, `final_table_5439ba7.md` | **the 20-seed table**, pivot against band, paired by seed |
| `run_take.sh`, `take_be7de96/`, `batch_take.log`, `faults_table_take_be7de96.md`, `reconnect_take_be7de96.md`, `probe_closest_pair.txt` | **B14-4, rejected:** a spare takes over a switched-off drone's entry as a checked rejoin (`be7de96`, reverted). 66 flights |

## Findings (twin)

- **Late reports.** Undisturbed, every late report is an outer-search drone with no route to the GCS when it sees the
  site. At R_COMM 50 that is 31 of 31 late out of 86 found (seeds 1–10, median wait 342 s). At R_COMM 100 it is 10 of 10
  out of 49 (median 185 s). Under `fail1`, line drones cut off outboard of the lost drone add 5 (R_COMM 50) and 7 (100).
  Away from the apron, outer-search drones have a route 0–4.5 % of their search time at R_COMM 50 and 5–15 % at 100.
  A report already leaves the second a route exists, so no reporting-side change shortens the wait. Ideas that move
  drones are in `docs/08` I43 (outer search in reach) and I44 (closing a hole).
- **Faults** (`faults_table.md`, 0 hard-constraint events in 40 flights):
  - `ber_1e-4` is identical to undisturbed.
  - `gcs_outage` costs 0.2 / 0.4 reports inside 10 s (the R_COMM 50 / 100 cells).
  - `fail3` costs 1.2 / 0.2 sites and 1.2 / 1.2 reports.
  - `relay_loss` costs 0.0 / 0.2 sites and **1.6 / 2.8 reports inside 10 s**. A lost drone near the gate cuts the
    whole ray off until its hole rides out: 760–929 s to reconnect, and 07 D121's recovery 818–962 s or never.
  - No bridge flies on the pivot line. At the ray's 0.95 R hop, a spare one separation above the empty slot is
    hypot(0.95 R, 25 m) = 53.7 m / 98.2 m from its neighbours, against a 47.5 / 95 m reach.
- **B14-4 (rejected):** a spare takes the switched-off drone's own entry and flies 07 D195's checked rejoin onto the
  empty slot at the search layer.
  - **What improved:** the line reconnected after 144–285 s instead of 760–929 s under `relay_loss`. Reports inside
    10 s rose +1.2 / +1.8 (`relay_loss`) and +0.15 / +0.30 (`fail1`, 20 seeds). Undisturbed and no-loss flights were
    identical.
  - **Why it is rejected:**
    - Sites found fell at R_COMM 50: −0.40 under `fail1` (worse on 5 of 20 seeds, better on none) and −1.4 under
      `relay_loss` (5 of 5). The spare it takes is an outer-search drone.
    - One separation violation (17.18 m, R_COMM 100 `fail3` seed 3). The takeover spare's take-off beside an
      outer-search drone pushed an outer-search / open-ground-landing encounter, already at 23.17 m without the change,
      below R_SAFE (`probe_closest_pair.txt`; `main`'s 07 D228 is not on this branch).
- **20-seed table** (`final_table_5439ba7.md`, the branch's final code; B14-4 reverted). Pivot against band:
  - R_COMM 50: sites 7.90 → 8.75 / 7.00 → 8.25 (baseline / `fail1`); inside 10 s 3.65 → 5.50 / 3.50 → 5.05, worse on
    no seed.
  - R_COMM 100: sites 6.55 → 9.55 / 6.40 → 9.50, worse on no seed; inside 10 s 3.40 → 7.15 / 3.25 → 6.35.
  - Route to the mast: +0.04 / +0.01 at R_COMM 50, −0.08 / −0.08 at R_COMM 100.
  - 0 hard-constraint events on both sides; closest pair 22.71 m (pivot) and 23.35 m (band).
