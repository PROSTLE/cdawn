# Comms severity at R_COMM 100 m on the hand-in flight code `747332d` (twin, 1 km)

Twin only: our simulator on the Mac, not `uavsim`. 36 flights, 2026-12-02 02:20–03:27 IST, 3500 s each, code `747332d`
(a `git archive` copy with `duration_s` 3500), every pose judged against the organisers' geofence by `fence_watch.py`.
The harness is that of `../final_rerun_747332d_20261201/`, unchanged (`harness/`), which flew this set at R_COMM 50 only.

| set | flights |
|---|---|
| `bercurve_1e-3`, `1e-2`, `1e-1`: the bit-error rate on every link from 0 s | 30 (seeds 1–10) |
| `berpulse_1e-1`: 1e-1 from 1200 s to 1500 s | 5 (seeds 1–5) |
| control: `baseline`, seed 1 | 1 |

**Control:** metrics, network counts and flown schedule identical, key for key, to
`../climbout_fix_20261201/gate34_747332d/rec_1km/conveyor_baseline_r100_s1.json`.

**Result** (`table_severity_r100.md`, by `summarise.py`): 0 hard-constraint events and 0 drones outside the fence in all
36. BER 1e-3 changes nothing (10 of 10 sites, 7.2 inside 10 s). At 1e-2 every site is found and 99.6 % of report packets
arrive, but no image inside 10 s (median 168 s). A 300 s pulse of 1e-1 costs no site (5.2 inside 10 s). At 1e-1 from
take-off no packet gets through: three drones fly their turns and land, and no site is reported.
