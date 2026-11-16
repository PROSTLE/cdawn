# W1.3 + W1.4 — camera frames with pose, ArUco decode and marker position, in the organisers' simulator (2026-11-16)

Plan steps 05 W1.3, W1.4; checks 06 B6.3. Same machine, container and one-drone headless
scenario as W1.1 / W1.2. Code: `cdawn/backends/uavsim/{link,camera,detect}.py`, run by
`tools/uavsim_marker_test.py` (defaults: 20 m, 8 m/s, lane overlap 0.25, hover 10 s, search 600 s),
synced from this repository's working tree before the commit that adds this folder.

## What the drone did

It knew nothing about where the sites were (S17). It flew north–south lanes over the search area
from the manifest, spaced from the camera footprint at 20 m (62.3 × 46.7 m, lane spacing 46.7 m,
11 lanes planned). Each time it decoded an id it had not visited, it flew over **its own
estimate** of that marker and hovered 10 s decoding every frame, then went back to its lanes.
After 600 s of search (7 lanes done) it flew to its own pad and landed. Never RTL.

Run log `cdawn_20261116T070005Z`, layout seed 1843167223, archive sha256
`a2d67b22c326b3ec3bdacf8d2db00e97c69400d2b5e55aa7ac2975100789f8bd` (not committed, 07 D53).
All 97 saved frames are kept outside the repo; four are here in `frames/`.

## Results (truth read after `uavsim down` with `tools/uavsim_marker_error.py`)

| Measure | Result |
|---|---|
| **Hover over a marker: error of the mean estimate** (gate W1.4) | id 4: **0.058 m** (77 decodes) · id 5: **0.066 m** (80) · id 8: **0.069 m** (73) |
| First-sighting estimate (at search speed) | 0.47, 0.37, 0.25 m |
| All 738 decodes | median 0.20 m, mean 0.42 m, p95 1.44 m, max 1.91 m |
| Decodes while searching (moving, up to 8 m/s), 200 | median 0.54 m, p95 1.66 m, max 1.82 m |
| Decodes while hovering, 538 | median 0.12 m, p95 1.23 m |
| Mean error in the drone's frame (sign or heading mistake would show here) | 0.20 m behind, 0.06 m to the left: no geometry error |
| Wrong ids (decoded id not present at that time) | **0**; ids outside the manifest: 0 |
| Markers present while it searched, and decoded | 3 of the 3 it flew over (ids 4, 5, 8). Ids 7 and 9 appeared at 485 s and 619 s and were never within 70 m of its track |
| Seen after appearing | 414, 479, 624 s: the search pattern, not the decoder (W3.3) |
| Frames (W1.3 gate: counts in the log) | received 6162, processed 5674, dropped 100, camera errors 0 (`summary.json`); dropped frames are from the bounded queue, which is not read before the gimbal is at nadir |
| Frames reaching our code per simulated second | **8.4** (seq 200 → 5800 over 237 → 902 s). W1.1 counted 9.8/s on the Gazebo topic with nothing else running; the 10 Hz nominal is not what arrives on ROS 2 under load |
| Camera stamp against autopilot time | the image header stamp is ahead of `time_boot_ms` at processing by 0.17 s (median) and at least 0.07 s in 95 % of decodes. Pairing frames with poses by stamp still gives a 0.20 m along-track bias at 8 m/s; proper clock alignment is a W2.1 item |
| Landing (judges' pose log, `tools/uavsim_pad_check.py`) | 0.15 m from its start point, pad radius 1.6 m: ON PAD |
| Flight | armed 215 s, airborne 721 s (12.0 min, below the 20 min limit), flown 4645 m, max altitude 20.0 m, 620 s over the forest (`uavsim review`) |
| Safety-relevant autopilot parameters | `FENCE_ENABLE 0` (fence off; if it were on: `FENCE_ACTION 1` = RTL, radius 150 m around the forest centre), `BATT_FS_LOW_ACT 0`, `FS_GCS_ENABLE 0`: nothing in the autopilot would trigger RTL on its own |

## What this says about the scored criteria

- Decoding and position are not the bottleneck: once a drone passes over a plate at 20 m it
  reads it, and its position is well inside any plausible match radius (`scoring.match_radius_m`,
  00 §5 Q6). Time from appearance to detection (mission completion, 25 %) depends on the search
  pattern and fleet: W3.3, W5.
- The twin's decode model can now be checked against real frames (W1.5): decode by height and
  speed is still to measure.

## Files

`summary.json` (counts, timeline, parameters), `detections.jsonl` (every decode with pixel,
pose, yaw, estimate), `frames.jsonl` + `frames/` (saved frames with pose), `link.jsonl`,
`marker_error.json` (the comparison, every row), `pad_check.json`, `tracks.png`.
