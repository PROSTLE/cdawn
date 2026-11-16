# W2.2 check — reports reach the GCS only over a route our radio model gives (2026-11-16)

Brief [B03](../../docs/briefs/B03_apron_and_fleet_scaling_in_uavsim.md) step 3, plan step W2.2.
The W2.1 runs (`eval_results/uavsim_w21_20261116/`) already flew our radio model over the real
drone positions: a packet reaches the GCS process only if `cdawn/comms/network.py` delivers it.
This check shows from the run logs that the one report of each run waited for a route.

    python tools/uavsim_report_route.py eval_results/uavsim_w21_20261116/run2/events.jsonl

| Run | Report | Detected (s) | Delivered (s) | State rows before delivery with a route | First row after delivery | Distance to the GCS mast, last row before → first row after | Result |
|---|---|---|---|---|---|---|---|
| 2 | drone 3, marker 7 (the "28 s report") | 173.5 | 201.73 | 0 of 26 (no relay in range either) | 201.98 s: route, 1 hop | 53.3 m → 47.9 m (`R_COMM` 50 m) | PASS ([run2_report_route.txt](run2_report_route.txt)) |
| 1 | drone 2, marker 0 | 237.0 | 261.94 | 0 of 24 | 262.69 s: route, 1 hop | 50.1 m → 46.5 m | PASS ([run1_report_route.txt](run1_report_route.txt)) |

The detecting drone flew back toward the GCS carrying the report (MULE) and it was delivered in
the second in which the drone came inside `R_COMM` of the mast (`comms.gcs_antenna_m` above the
GCS pose); no other drone was a connected relay within range on the way.

**What the log cannot show.** State rows are written once per `mission.telemetry_log_period_s`
(1 s); the network's edge set at each 0.25 s tick is not logged. So the moment the route appeared
is known to within one second, and the delivery could be tied to the exact tick only if the runner
logged route changes (a one-line addition for B05 if a reviewer wants it).
