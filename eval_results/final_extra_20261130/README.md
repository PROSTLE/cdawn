# Extra twin flights for the Stage 2 report template (2026-11-30): packet loss, comms severity, logs kept

**Twin only**: our simulator on the Mac, never `uavsim`. Every number in `table_packet_loss.md`,
`table_severity.md` and `severity.*` is made by `summarise.py` from JSON records committed in this folder or in
`../final_20261129/rec_1km/` (the final batch's baseline). The time-series plots in `plots/` come from the four kept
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
  500 m flight matches the same flight in the fleet-20 re-run of the 500 m batch (`rec_500_f20`, still flying when
  this was committed). So switching the log on changes no flight.

| Part | Profile | World, fleet | R_COMM | Seeds | Flights | Records |
|---|---|---|---|---|---|---|
| 1 packet loss | `loss_20`: from 300 s, 20 % of every link's transmission attempts lost | 1 km, 24 / 500 m, 20 | 50, 100 | 1-10 | 40 | `rec_loss_1km/`, `rec_loss_500/` |
| 2 severity | `bercurve_1e-3`, `bercurve_1e-2`, `bercurve_1e-1`: that bit-error rate on every link from 0 s | 1 km, 24 | 50 | 1-5 | 15 | `rec_sev_1km/` |
| 3 logs kept | `baseline`, `fail3`, `combined` (1 km); `baseline` (500 m) | 1 km, 24 / 500 m, 20 | 50 | 1 | 4 | `rec_logs/` |

Parts 1 and 2 deleted each flight's log folder after its record was written (disk). Their records are the evidence.

## Files

| File | What |
|---|---|
| `table_packet_loss.md` | §7 "Packet loss": `loss_20` in `../final_20261129/table_s10.md`'s columns, with the same-world baseline and the change on the same seeds |
| `table_severity.md`, `severity.csv`, `severity.png` | §7.3: sites found, reports inside 10 s, route to the mast (and PDR) against BER 0 / 1e-3 / 1e-2 / 1e-1 |
| `plots/<tag>_{trajectories,connectivity,sites}.png` | §10: per kept-log flight: top-view tracks; airborne drones and drones with a route to the GCS over time; marker-plate sites present and reported over time. Disturbance times marked |
| `summarise.py` | makes the tables and the severity plot: `python3 summarise.py` (matplotlib for the PNG only) |
| `harness/run_extra.sh`, `harness/fly_ml.py` | the batch script and the mission-log wrapper |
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

## Results (twin; full tables in `table_packet_loss.md`, `table_severity.md`)

**Packet loss (`loss_20`, seeds 1-10): 0 hard-constraint events in 40 flights, 10 of 10 sites in every flight.**

| World, fleet, R_COMM | inside 10 s: baseline → loss_20 | PDR (reports): baseline → loss_20 | route to the mast | detect→GCS p50, change on same seeds | closest pair (m) |
|---|---|---|---|---|---|
| 1 km, 24, 50 | 5.60 ± 1.51 → 5.60 ± 1.51 | 0.855 → 0.855 | 0.782 → 0.782 | +0.2 ± 0.1 s | 25.00 |
| 1 km, 24, 100 | 6.80 ± 1.03 → 6.70 ± 1.16 | 0.975 → 0.975 | 0.773 → 0.773 | +0.8 ± 2.1 s | 22.42 |
| 500 m, 20, 50 | — → 9.80 ± 0.42 | — → 1.000 | — → 0.922 | — | 25.00 |
| 500 m, 20, 100 | — → 10.00 ± 0.00 | — → 1.000 | — → 0.980 | — | 23.51 |

- A 20 % loss of every link's attempts costs **almost nothing**. Each hop retries a lost frame (ARQ), so end-to-end
  delivery is unchanged; only latency grows a little. Example from the records, 1 km R_COMM 50 seed 1: image-chunk
  latency p50 449 → 530 ms. The loss was applied in every flight (a `disturbance` `loss` 0.2 event at 300 s).
- **500 m has no baseline row yet.** The fleet-20 500 m baseline (`../final_20261129/rec_500_f20/`, being re-flown
  when this was committed) was not on `main`. `summarise.py` picks it up automatically if it lands there; rerun it.
  The fleet-24 baseline in `../final_20261129/rec_500/` is a different fleet and is not used.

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

**Other observation (not a hard-constraint event):** `all_home` is False in every 1 km flight here (20 `loss_20`, 15
severity flights at BER 1e-3 and 1e-2, 3 kept-log flights). It is also False in all 160 1 km records of the final batch,
including the identical baseline flights. All 21 500 m flights here have it True. Not investigated.
