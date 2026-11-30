# Extra twin flights for the Stage 2 report template (2026-11-30): packet loss, comms severity, logs kept, mid-flight BER jump

**Twin only**: our simulator on the Mac, never `uavsim`. Every number in `table_packet_loss.md`,
`table_severity.md`, `table_berjump.md` and `severity.*` is made by `summarise.py` from JSON records committed in this
folder or in `../final_20261129/rec_1km/` and `../final_20261129/rec_500/` (the final batch's baselines). The time-series plots in `plots/` come from the four kept
logs. Those logs are outside the repository; see "Kept logs" below.

What it fills in the report template (`stage2_report_template.docx`, not in git):
- the §7 table's **"Packet loss"** row: `table_packet_loss.md`. The final batch flew only bit errors.
- §7.3 **degradation against comms severity**: `table_severity.md`, `severity.png`. The final batch's
  `robustness.png` covers 0-3 drone failures only.
- §10 **trajectory, connectivity-over-time and coverage-over-time plots**: `plots/`. The final batch deleted every
  log.
- §13.2 **logs in the organisers' format**: four flights with the mission log on (`mission_log/`, 03 S71, 07 D241).
  Each passes `tools/mission_log_check.py` (`mission_log_check/`). `mission_log_excerpt/` is a small excerpt of one of
  them.
- a judge dragging the panel's **BER slider live** (03 S25): `table_berjump.md`, BER 1e-1 from 1200 s to the end or
  for 300 s only (section "Mid-flight BER jump" below).

## Set-up (as the final batch, `../final_20261129/README.md`)

- **Code:** `code/` = `git archive` of `main` `217af60` (flying code = hand-in `81beeb5`), with
  `forest_1km.yaml` `mission.duration_s` 3500. Every record's `provenance.code_version` is `217af60`. `cdawn/` is
  unchanged between `217af60` and this commit's parent, so `tools/mission_log_check.py` here checks the same format.
- **Design:** `policy.mode conveyor`, seeds varied as B04's (`--vary`), R_SAFE 20 m, T_MAX_BATTERY 20 min, 3500 s.
  **1 km: fleet 24. 500 m: fleet 20** (the organisers' 500 m fleet, `fleet20_500m_headless.yaml`).
- **Harness:** `../final_20261129/harness/h1km/fly15.py` and `h500/fly15.py`, unchanged:
  `python h1km/fly15.py code conveyor <R_COMM> <seed> <profile> <out>` and
  `python h500/fly15.py code conveyor <R_COMM> <seed> <profile> <out> '{"fleet": 20}'`. The batch was flown by
  `harness/run_extra.sh` with 3 workers, from `~/Desktop/iitb/final_twin_20261129` on the Mac (`bash extra/run_extra.sh 3`,
  10:51 to 12:56 IST on 30 Nov). The `cdawn_q4fly` venv was used and `B15_CACHE` was the batch's design cache.
  59 flights, 0 errors.
- **Flights with logs kept:** `harness/fly_ml.py` runs the same `fly15.py` with `Simulation(..., mission_log=True)`.
  That is the twin's own switch for the organisers' log (`cdawn/twin/sim.py`: "Logging only; no draw, packet or command
  changes"). The record tag gets a `_logs` suffix, so these flights write their own log folders.
  **Check:** all four kept-log records have `metrics` identical, key for key, to the same seed's flight with the log
  off. The three 1 km flights match `../final_20261129/rec_1km/conveyor_{baseline,fail3,combined}_r50_s1.json`. The
  500 m flight matches `../final_20261129/rec_500/conveyor_baseline_r50_s1_n20.json` (the fleet-20 500 m batch,
  on `main` since `f033340`; checked when it landed). So switching the log on changes no flight.

| Part | Profile | World, fleet | R_COMM | Seeds | Flights | Records |
|---|---|---|---|---|---|---|
| 1 packet loss | `loss_20`: from 300 s, 20 % of every link's transmission attempts lost | 1 km, 24 / 500 m, 20 | 50, 100 | 1-10 | 40 | `rec_loss_1km/`, `rec_loss_500/` |
| 2 severity | `bercurve_1e-3`, `bercurve_1e-2`, `bercurve_1e-1`: that bit-error rate on every link from 0 s | 1 km, 24 | 50 | 1-5 | 15 | `rec_sev_1km/` |
| 3 logs kept | `baseline`, `fail3`, `combined` (1 km); `baseline` (500 m) | 1 km, 24 / 500 m, 20 | 50 | 1 | 4 | `rec_logs/` |
| 4 BER jump | `berjump_1e-1` (BER 1e-1 from 1200 s to the end), `berpulse_1e-1` (1e-1 from 1200 s to 1500 s), and `baseline` through the same wrapper | 1 km, 24 | 50 (all three), 100 (jump, baseline) | 1-5 | 25 | `rec_ber_1km/` |

Parts 1, 2 and 4 deleted each flight's log folder after its record was written (disk). Their records are the evidence.

## Files

| File | What |
|---|---|
| `table_packet_loss.md` | §7 "Packet loss": `loss_20` in `../final_20261129/table_s10.md`'s columns, with the same-world baseline and the change on the same seeds |
| `table_severity.md`, `severity.csv`, `severity.png` | §7.3: sites found, reports inside 10 s, route to the mast (and PDR) against BER 0 / 1e-3 / 1e-2 / 1e-1 |
| `plots/<tag>_{trajectories,connectivity,sites}.png` | §10: per kept-log flight: top-view tracks; airborne drones and drones with a route to the GCS over time; marker-plate sites present and reported over time. Disturbance times marked |
| `summarise.py` | makes the tables and the severity plot: `python3 summarise.py` (matplotlib for the PNG only) |
| `harness/run_extra.sh`, `harness/fly_ml.py` | the batch script and the mission-log wrapper |
| `table_berjump.md` | part 4: whole flight per profile and R_COMM against the same seeds' baseline; R_COMM 50 by time window (0-1200, 1200-1500, 1500-1800, 1800-3500 s) |
| `harness/fly_ber.py`, `harness/run_ber.sh`, `harness/refly_ber.sh` | part 4: the wrapper (adds the two profiles, mission log on, writes `after_ber` into each record), the batch, and the re-fly of 4 flights (below) |
| `harness/plot_timeseries.py` | the §10 plots: `python3 plot_timeseries.py rec_logs/<tag>.json <run dir> plots` |
| `mission_log_check/<tag>.txt` | `tools/mission_log_check.py <run dir>` output for each kept log: all four `OK` |
| `mission_log_excerpt/` | from `conveyor_combined_r50_s1_logs`: every `mission` and `report` record, the first 3 records of each `comms` type and both `switch_route` records (32 lines), plus the log's `README.md` and `images/` |
| `logs_sha256.txt` | sha256 of every file of the four kept logs |
| `rec_*/` | the records (as the final batch's: `metrics`, `network`, `dist_events`, `schedule_flown`, provenance) |

Sites are counted over **marker-plate sites only**. The twin's emergency survivor has no plate and can never be
reported (`../emergency_diag_20261130/`). No profile in parts 1-2 places an emergency, so this changes no table
number here. In the plots, the `combined` flight's survivor is left out of "sites present".

## Kept logs (outside the repository: 263 MB)

The four run folders total 263 MB (the mission log alone is about 50 MB per flight). That is over the 50 MB limit for
git, so they stay on the Mac at
`~/Desktop/iitb/final_twin_20261129/extra/logs/<tag>/<run>/`, with `events.jsonl`, `judge.jsonl` and `mission_log/`
(`mission.jsonl`, `README.md`, `images/`). `logs_sha256.txt` gives each file's sha256 (paths relative to `extra/logs/`).
Mapping for §13.2: `mission.jsonl` is the organisers' `LOGGING.md` form. Its kinds are `mission` (start, end),
`report` (one per site found, with image, route and relays) and `comms` (telemetry, beacon, plan, coverage, report,
image, switch_route). There are **no `command` records**: the twin sends no MAVLink. In `uavsim`, the runner writes
them (`cdawn/backends/uavsim/runner.py`). The `images/` are drawn markers (`image_source: twin_synthetic`), not
camera frames.

## Results (twin; full tables in `table_packet_loss.md`, `table_severity.md`, `table_berjump.md`)

**Packet loss (`loss_20`, seeds 1-10): 0 hard-constraint events in 40 flights, 10 of 10 sites in every flight.**

| World, fleet, R_COMM | inside 10 s: baseline → loss_20 | PDR (reports): baseline → loss_20 | route to the mast | detect→GCS p50, change on same seeds | closest pair (m) |
|---|---|---|---|---|---|
| 1 km, 24, 50 | 5.60 ± 1.51 → 5.60 ± 1.51 | 0.855 → 0.855 | 0.782 → 0.782 | +0.2 ± 0.1 s | 25.00 |
| 1 km, 24, 100 | 6.80 ± 1.03 → 6.70 ± 1.16 | 0.975 → 0.975 | 0.773 → 0.773 | +0.8 ± 2.1 s | 22.42 |
| 500 m, 20, 50 | 9.80 ± 0.42 → 9.80 ± 0.42 | 1.000 → 1.000 | 0.922 → 0.922 | +0.2 ± 0.1 s | 25.00 |
| 500 m, 20, 100 | 10.00 ± 0.00 → 10.00 ± 0.00 | 1.000 → 1.000 | 0.980 → 0.980 | +0.1 ± 0.1 s | 23.51 |

- A 20 % loss of every link's attempts costs **almost nothing**. Each hop retries a lost frame (ARQ), so end-to-end
  delivery is unchanged; only latency grows a little. Example from the records, 1 km R_COMM 50 seed 1: image-chunk
  latency p50 449 → 530 ms. The loss was applied in every flight (a `disturbance` `loss` 0.2 event at 300 s).
- **500 m baseline:** the fleet-20 records in `../final_20261129/rec_500/` (on `main` since `f033340`; `summarise.py`
  uses only records with `fleet` 20, so `rec_500_fleet24/` is never mixed in). At 500 m, too, `loss_20` changes
  nothing but latency: every column equal to the baseline on the same seeds, p50 +0.1 to +0.2 s.

**Comms severity (1 km, fleet 24, R_COMM 50, seeds 1-5; baseline = the final batch's BER 0 flights, same seeds).**

| BER | sites found | inside 10 s | route to the mast | PDR reports / telemetry | detect→GCS p50 (s) | hard-constraint events |
|---|---|---|---|---|---|---|
| 0 | 10.00 | 4.60 ± 1.14 | 0.782 | 0.835 / 0.909 | 161 ± 128 | 0 |
| 1e-3 | 10.00 | 4.60 ± 1.14 | 0.782 | 0.834 / 0.909 | 163 ± 127 | 0 |
| 1e-2 | 10.00 | **0.00** | 0.777 | 0.946 / 0.907 | 273 ± 66 | 0 |
| 1e-1 | **0.00** | 0.00 | — (no drone flew) | — / **0.000** | — | 0 |

- **1e-3:** no measurable cost.
- **1e-2:** every site is still found and the line flies as at baseline. But **no report reaches the GCS inside
  10 s** (0 in all 5 flights). Reports get through late, by retries and store-and-forward (the per-flight median detection-to-GCS time
  averages 273 s).
- **1e-1:** no message gets through at all (telemetry 0 delivered of 84,000 originated). Every step of the line is
  missed (`conveyor_steps.missed` 37) and **no drone takes off**: longest sortie 0 s, 0 sites, every drone on its pad
  at the end. The mission fails, but safely. The records do not say why the drones wait on the ground (the logs were
  deleted); that is not traced here.
- The baseline here is seeds 1-5 only (inside 10 s 4.60; it is 5.60 over seeds 1-10 in `table_s10.md`).

**End state (not a hard-constraint event):** `all_home` is False in every 1 km flight here (20 `loss_20`, 15
severity flights at BER 1e-3 and 1e-2, 3 kept-log flights, and every part-4 flight except the five `berjump_1e-1`
flights at R_COMM 50). It is also False in all 160 1 km records of the final batch, including the identical baseline
flights. These are the designed land-outs: drones that end parked on an open-ground spot (07 D142) and are not flown
home (07 D252), not a fault. All 21 500 m flights here have it True. Part 4's records count, for each drone, where it
ends (`after_ber.end`).

## Mid-flight BER jump (part 4, twin; full tables in `table_berjump.md`)

A judge drags the panel's BER slider to 1e-1 while the line is up (03 S25). The twin has no such profile, so
`harness/fly_ber.py` adds two where `fly.py` loads `scenarios/eval_profiles.yaml`, as plain `set_param ber` steps (the
command `bercurve_*` and `combined` already use; no `vary_t`, so the same time on every seed). Nothing in `cdawn/` or
`code/` is changed:
- `berjump_1e-1`: BER 0 until 1200 s, then 1e-1 on every link to the end.
- `berpulse_1e-1`: BER 1e-1 from 1200 s to 1500 s, then 0.

Set-up as parts 1-2: 1 km, fleet 24, conveyor, `--vary`, 3500 s, the final batch's design cache and harness. The
wrapper also turns the mission log on (logging only, part 3's check) and, after the flight, writes an `after_ber`
section into the record from the twin's own events and mission log: drones airborne at 1200 s, take-offs and
touchdowns after it (on a pad / on open ground), the last second any drone is airborne, where each drone ends, and
route to the mast, telemetry delivery and reports per time window.
`python extra/fly_ber.py h1km/fly15.py code conveyor <R_COMM> <seed> <profile> extra/rec_ber_1km`, batch
`harness/run_ber.sh` (3 workers, 13:40 to 14:59 IST on 30 Nov), 25 flights, 0 errors. The baselines were flown again
through the same wrapper, and all 10 have `metrics` identical, key for key, to `../final_20261129/rec_1km/`. Four
flights (baseline and `berjump_1e-1`, R_COMM 50, seeds 1-2) had started before the windows were made the same for
every profile. They were flown again (`harness/refly_ber.sh`) and gave `metrics` identical to their first flight.
The first copies were deleted.

**Hard constraints: 0 in all 25 flights** (collisions, separation violations, geofence exits, flat batteries, sorties
over T_MAX). Closest pair: 25.00 m at R_COMM 50 in every flight; 24.56 m or more for the jump at R_COMM 100 (baseline
23.17 m).

| R_COMM, profile (seeds 1-5) | sites found | inside 10 s (Δ same seeds) | line steps flown / withheld / missed | take-offs after 1200 s | last drone down | end: on its pad / landed out |
|---|---|---|---|---|---|---|
| 50, baseline | 10.00 | 4.60 ± 1.14 | 37 / 0 / 0 | 19 | 3193 s | 19 / 5 |
| 50, `berjump_1e-1` | 4.80 ± 1.64 | 2.80 ± 1.48 (−1.80 ± 0.84) | 26 / 7 / 4 | 1 | 2379 s | **24 / 0** |
| 50, `berpulse_1e-1` | 10.00 | 3.40 ± 1.67 (−1.20 ± 1.30) | 34 / 0 / 3 | 15 | 3193 s | 21 / 3 |
| 100, baseline | 10.00 | 6.80 ± 1.30 | 32 / 0 / 0 | 33 | 3460 s | 14 / 10 |
| 100, `berjump_1e-1` | 5.20 ± 1.30 | 3.60 ± 1.34 (−3.20 ± 0.45) | 22 / 7 / 3 | 1 | 2386 s | 22 / 2 |

(Line steps from the records' `conveyor_steps`; the schedule is the same on every seed, so these counts and the
airborne / take-off / end counts are equal across seeds.)

**After the jump (`berjump_1e-1`).** Nothing reaches the GCS from 1200 s on: telemetry delivery 0.000 in every window
after it, and no detection made after 1200 s reaches the GCS (detections go on: 16.8 a flight at R_COMM 50). The 17
drones airborne at R_COMM 50 (15 at 100) keep the shared schedule with no word from the GCS: each leaves the line on
its own clock (`RETURNING:clock`, `LANDING:clock`) and lands on its pad (18 pad touchdowns after 1200 s at R_COMM 50,
16 at 100, 0 on open ground). Launches stop by 07 D99 / D118: a pad drone whose last roster from the GCS is older than
`T_eff` (360 s) withholds its turn ("a lost roster costs a launch, never separation"). So 7 steps are withheld, 3-4
more are missed, no excursion flies, and the one take-off after 1200 s is a turn still inside `T_eff`. That drone is
the last one down, at 2379 s (R_COMM 50) and 2386 s (100), against 3193 s and 3460 s at baseline. **End state:** at
R_COMM 50, every drone ends on its own pad (`all_home` True). At R_COMM 100, 22 end on their pads and 2 are parked on
open-ground spots, both landed out before 1200 s (07 D142 designed land-outs, D252). Sites found fall to 4.8 and 5.2
of 10, which is every site whose report had reached the GCS by 1200 s. The mission degrades, but safely.

**The pulse (`berpulse_1e-1`): delivery recovers, the route to the mast only partly.** By window, R_COMM 50, mean
over seeds 1-5:

| window (s) | route to the mast: baseline / pulse | telemetry delivery: baseline / pulse | detections reaching the GCS: baseline / pulse | inside 10 s: baseline / pulse |
|---|---|---|---|---|
| 0-1200 | 0.805 / 0.805 | 0.960 / 0.959 | 4.8 / 4.8 | 2.8 / 2.8 |
| 1200-1500 (BER 1e-1) | 0.878 / 0.401 | 0.958 / 0.532 | 1.2 / 1.2 | 0.6 / 0.0 |
| 1500-1800 | 0.848 / 0.222 | 0.959 / 0.762 | 1.4 / 0.4 | 0.4 / 0.0 |
| 1800-3500 | 0.711 / 0.578 | 0.855 / 0.904 | 2.6 / 3.6 | 0.8 / 0.6 |

- Messages get through again once BER is back to 0. Telemetry delivery is 0.762 in the first 300 s and 0.904 after
  that (baseline 0.855). Every site is found (10 of 10 in all 5 flights), and the reports held during the pulse
  arrive late, by store-and-forward.
- The route to the mast does not come straight back: 0.222 in 1500-1800 s, lower than during the pulse, and 0.578
  after that against 0.711. During the pulse 3 line steps were missed (0 withheld: rosters were back before
  1200 s + `T_eff`), and one excursion fewer flew: 15 take-offs after 1200 s against 19. Why the route share drops
  further after 1500 s is not traced (logs deleted). Reports inside 10 s: 0 in 1200-1800 s, then 0.6 against 0.8 a
  flight after 1800 s.
- The last drone is down at 3193 s, as at baseline. 21 end on their pads and 3 are parked on open-ground spots
  (D142), against 19 / 5.
