# B04 step 4, the rest: `gcs_outage` and `interference` (2026-11-18)

Twin, macOS arm64, `.venv`. Step 1's flights (`770950e`, varied seeds 1–3, `R_COMM` 50 and 100,
`../../w4_first_20261118/`) plus eighteen outage flights at chosen times on `41a94e3` (`fly_outage.py`, varied seeds,
`VARY=1`; `41a94e3` changes nothing outside a `T_MAX_BATTERY` drop: `../check_step4/`). Not flown in `uavsim`.

## `gcs_outage` (W4.3)

`gcs_outage_check.py` (raw logs, no `cdawn` import; the flight against `baseline` of the same seed and range) →
`gcs_outage_tables.md`; every outage flight's figures: `outage_flights_table.md`, `outage_flights.jsonl`.

- **0 hard-constraint events** in all 24 outage flights (6 of step 1, 18 at 300 / 400 / 500 s).
- **Rotation goes on from the clock, launches by the pad rule**: in all 24 every launch (time, drone, turn) is
  identical to the baseline flight; 0 turns missed or withheld.
- **Finds made during the outage are delivered after it**: 28 of 28, 0.2 s after the GCS returns in 25, 3.0–38.2 s in 3.
- **Priority order**: they arrive in the order they were found (reports before images before everything else, then the
  oldest first: `comms/network.py`). By the sites' true types (which only the judge knows: the manifest gives marker ids,
  not types, S13) 4 of 18 backlogs at 300–500 s were not in type-priority order. The swarm cannot order by a type it
  cannot see (fair play, S17); the one priority it knows is an operator's emergency region (step 5). 07 D143.
- Cost: reports inside 10 s fall by up to 4 of 10 when the outage meets several finds (a find held 90 s is late by
  definition); connectivity 89.7–89.9 % at 50 and 94.2–94.4 % at 100 (93.3 / 98.0 % baseline); loss alarms 5–12.

## `interference` (W4.5: what it does to the chain)

`interference_table.md` (step 1's six flights against `baseline`): a zone of bit-error rate 1e-2 (`comms.interference_default_ber`),
radius 120 m, at (−100, 0) from 500 s.

- **0 hard-constraint events.** The chain's routes stand (connectivity identical to `baseline`, 93.3 / 98.0 %) and
  every report arrives (delivery ratio 1.0).
- **Images through the zone are slow**: image latency p95 14.6–43.8 s (baseline 0.56–0.89 s); 1–3 finds a flight miss
  the 10 s rule (50: 8 / 7 / 9 of 10 against 10 / 9 / 10; 100: 8 / 9 / 9 against 10).
- **The GCS's loss alarms: 89–98 a flight at 50, 183–263 at 100** (baseline 5–7 and 2): telemetry through the zone is lost
  and the GCS's predicted route fails. Steps 3 (packet size and repetition from the measured delivery) and 2 (c) (loss
  judged by chain neighbours) are where these are fixed.
