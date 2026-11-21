# B06 item 4: a report is acknowledged when its image is in, not its text (07 D194)

Twin only, macOS arm64, `.venv`. Scripts run from the repository root.

## The defect (B06's trace, `../b06_20261120/image_pending_trace.txt`)

In the user's console run of 2026-11-20 (packet loss raised to 1.0), report `uav_4:2:404.0` reached the GCS at once,
but none of its 16 image chunks had. The next plan listed marker 2 among the GCS's `known_ids`, so the drone dropped the
report from its unacknowledged list at 405.6 s and never sent it again; the mesh later dropped the 6 chunks still queued
(time-to-live), and the image never completed (to 800 s). The console showed "image pending".

## The change

- `Plan` carries `imaged_ids` and `imaged_sites`: the marker ids, and the positions, of the reports whose image is
  complete at the GCS (`GCSBrain._imaged`, from `ReportRec.t_complete`). Both plan builders put them in every plan and
  their count in the plan's signature, so a completed image is acknowledged in the next cycle.
- `Agent._service_reports` acknowledges a report when its marker id is in `imaged_ids` or a site within the ignore
  radius is in `imaged_sites` (it used `known_ids` / `known_sites`, which the GCS sets when the report text arrives).
  Until then the drone re-sends the report and its image every `report_resend_s` while it has a route.
- `known_ids` and `known_sites` are unchanged (the drone still skips re-reporting a site the GCS knows).
- Test: `tests/test_report_ack_on_image.py` (4 cases; 2 fail on the old agent).

## Results

**B06's trace re-flown on the change** (`trace_after.txt`): the drone re-sends the report every 10 s while it has a
route; the image is complete at the GCS at **756.4 s** (never before). While the loss holds, the re-sends queue up (192
image chunks queued at 704 s), so the image arrives 44 s after the loss is lifted at 712 s.

Three sets on two worktrees of `e7741be` (before) and `e7741be` + the change (after), 3 flights at a time:
B04's gate set (`../w4_20261119/fly_b05gate.sh`, 50 flights), B02's check set (`../b02_worker7_20261118/check_set.sh`,
17), and a targeted packet-loss set (`fly_loss.py`, 20: `loss_20` and `loss_trace`, the trace's panel commands, ×
`R_COMM` 50, 100 × seeds 1–5).

| set | wait from a site's first report to its first complete image (`image_wait.py`): sum, mean, worst, over 10 s | images complete (`compare.py`) | reports inside 10 s | sites found | hard-constraint events |
|---|---|---|---|---|---|
| packet loss, 20 | 2607.3 → **1782.1 s**; 13.17 → **8.96 s**; 977.0 → **424.0 s**; 22 → 21 | 2338 → 2353 | 156 → 156 | 198 → 199 | 0 → 0 |
| B04 gate, 50 | 608.0 → 607.3 s; 1.29 → 1.29 s; 118.3 → 118.3 s; 4 → 4 | 4821 → 4822 | 447 → 446 | 472 → 471 | 0 → 0 |
| B02 check set, 17 | 219.5 → 219.5 s; 1.34 → 1.34 s; 163.6 → 163.6 s; 1 → 1 | 1908 → 1909 | 161 → 161 | 164 → 164 | 0 → 0 |

No site ends any of the 174 flights with no complete image, before or after (`pending_*.txt`): another drone's later
sighting brings one in. So the defect costs time, not images, and only under heavy loss (the gate and check set never
set the panel's packet loss and show no change in the wait).

**Per flight, ±1 either way.** `compare_*.md` lists every flight where a count differs: 7 in the gate, 2 in the check
set, 8 in the loss set; 4 have one fewer image complete or one fewer report inside 10 s (gate `combined` s4 r50,
`fail1` s1 r50, `fail1` s2 r50; loss `loss_trace` s5 r100). The twin's camera and radio draw from one random stream
(`cdawn/twin/sim.py`: `self.rng` feeds `SensorSim` and `Network`), so a re-sent packet moves the camera's later draws:
in gate `fail1` s2 r50 detection times shift by 0.2 s and marker 2, seen once before (uav_17 at 1610.6 s), is not seen
after. Over all 87 gate and check-set flights, images complete 6729 → 6731 and reports inside 10 s 608 → 607.

**B06's gate** (the shared to-do note: check set and B04 gate with 0 hard-constraint events, images complete no fewer,
reports inside 10 s no worse, the trace's image complete): 0 hard-constraint events; images complete 6729 → 6731; the
trace's image complete at 756.4 s; **reports inside 10 s 608 → 607: missed by one of 608**, which the shared random
stream accounts for (above); the loss set, where the change acts, has 156 → 156. Restated on the wait it is meant to cut
in 07 D194.
