# W1.5 — ArUco decode rate on real frames, by height, speed and position in the image (2026-11-16)

Plan step 05 W1.5, docs/10 §8. One drone in the organisers' simulator (headless, their default
software rendering), our camera feed and decoder (`cdawn/backends/uavsim/camera.py`,
`detect.py`; OpenCV 5.0.0 `ArucoDetector`, default detector parameters), flown by
`tools/uavsim_decode_rate.py`; table by `tools/uavsim_decode_table.py`.

Method, fair play kept (S17): the drone searches lanes until it decodes a manifest marker, hovers
over **its own estimate** of it and averages the estimates, then flies straight north–south passes
over that estimate (or hovers on it). Each frame, the estimate is projected into the image with
the pose and yaw at the frame's time; a frame counts when the projected 3 m plate lies wholly
inside the image. Truth is used only after `uavsim down`, to check the estimate.

## Run 1 — straight over the marker, 15–35 m, 0–10 m/s (`run1/`)

Run log `cdawn_20261116T090750Z`, layout seed 333117377, archive sha256
`b36effe4db6242a74731bdcb74d9edf2b874c0fa19fe5a8f60fa8dab0654a887` (not committed, 07 D53).
Marker 0; our estimate (156 decodes averaged) **0.139 m** from the true plate. 34 of 40 planned
passes before the flight limit; 2946 in-view frames. Airborne 1182 s (limit 1200 s); landed
0.19 m from its start, on its pad.

| Height | Plate in the image | Per-frame decode rate, real (all speeds) | Twin's per-frame p | Passes with ≥ 1 decode |
|---|---|---|---|---|
| 15 m | 41 px | **92–99 %** | 0.967 | 8 / 8 |
| 20 m | 31 px | **59–68 %** | 0.967 | 8 / 8 |
| 25 m | 25 px | **2–8 %** | 0.967 | 8 / 8 |
| 30 m | 21 px | **0 %** (0 of 687 frames) | 0.967 | 0 / 6 |
| 35 m | 18 px | **4–6 %** | 0.400 | 4 / 4 |

Full table, per speed: `run1/decode_table.md`. Findings:

- **Height decides; speed does not.** Within a height, 0, 3, 6 and 10 m/s give the same rate to
  within a few points: the simulated camera has no motion blur. Speed only reduces the number of
  frames per pass (69 → 26 at 15 m).
- **The twin is far too optimistic between 20 and 30 m.** Its decode curve (`DecodeModel`, fitted
  to the organisers' still-camera table S15: 30/30 at 15–30 m) gives 0.967 per frame up to 30 m;
  our detector on real frames gives 0.63 at 20 m, 0.05 at 25 m and 0 at 30 m. The organisers'
  table was measured "with parameters tuned for small markers" (MAN §6); ours uses OpenCV's
  defaults. Tuning the detector may move these numbers: not tried.
- **Non-monotone at 30–35 m** (0 % at 30 m, 5 % at 35 m), like the organisers' own table (25 m:
  26/30, 30 m: 30/30). Probably pixel-grid aliasing of the 6-cell marker; not investigated.
- **Off-centre is worse along the track.** By distance from the image centre (fraction of the
  half-diagonal): at 15 m 99 % / 97 % / 52 % (centre / middle / outer); at 20 m 66 % / 63 % / 48 %.
  Run 1's passes all crossed the image's centre column, so across-track (what sets lane spacing)
  is run 2.

## Run 2 — across-track offsets at 15, 18, 20 m (`run2/`)

Heights 15, 18, 20 m; hover and 6 m/s; pass lines 0, 7, 14, 21, 28 m east of the marker, so
the marker crosses the image that far off its centre column. Run log `cdawn_20261116T093125Z`,
archive sha256 `653917fe7203eddabb3573266991465d5618d6cb7b21d57cacebb8b1220aabae` (not committed).
Marker 1; our estimate (149 decodes) **0.066 m** from the true plate. 33 of 36 planned passes
(the second repeat at 20 m stopped at 7 m offset on the flight limit). Airborne 1181 s; landed
0.2 m from its start, on its pad. The team's Mac slept near the end and dropped the SSH session
while results were being copied; the run itself had finished, nothing was lost.

Per-frame decode rate (`run2/decode_table.md`), 6 m/s, by across-track offset of the pass line
(the footprint half-width is 23.4 m at 15 m, 28.0 m at 18 m, 31.1 m at 20 m; at 28 m the whole
plate is in view only at 20 m):

| Height | 0 m | 7 m | 14 m | 21 m | 28 m | hover |
|---|---|---|---|---|---|---|
| 15 m | 0.99 | 0.96 | 0.96 | **0.55** | not in view | 1.00 |
| 18 m | 0.92 | 0.93 | 0.90 | 0.90 | not in view | 0.95 |
| 20 m | 0.97 | 0.94 | 0.95 | 0.99 | 0.93 | 0.99 |

**Marker 1 decodes almost everywhere in the footprint at 18–20 m**, and at 15 m it drops near the
edge of the image. Across-track position matters much less than run 1's along-track breakdown
suggested.

## The two markers disagree: what is and is not known

At 20 m, marker 1 (run 2) decodes in 93–99 % of frames; marker 0 (run 1) in 59–68 %. Same
detector, same height, same camera settings; different marker id, plate rotation, prop and
surroundings, and a different layout. Two markers are not enough to say why. What holds for both:

- **15 m reads reliably** (run 1: 0.92–0.99; run 2: 0.96–1.00 except the image edge).
- **20 m reads on every pass** (16 / 16 passes across both runs), with 30–130 in-view frames per
  pass, but the per-frame rate varies 0.59–0.99 by marker.
- **Above 20 m is unproven**: only marker 0 was flown there, and it collapsed (25 m 0.02–0.08,
  30 m 0). Marker 1 was not tested above 20 m.

## What this means (for the reviewer; nothing in the code or twin was changed)

- **Search height.** 20 m (the twin's `policy.search_agl_m`) saw the marker on every pass in both
  runs; its full footprint width (62 m) worked for marker 1. Above 20 m the camera may be nearly
  blind (marker 0). Until more markers are measured, plan the search at or below 20 m. The W2.1
  finding that transit layers sit at 66–90 m means nothing is read in transit.
- **Measure more markers before any re-fit**: 20 m and 25 m over 4–5 different markers (one more
  flight of about 20 minutes each with `tools/uavsim_decode_rate.py --heights 20,25`).
- **The twin's decode model is optimistic above 20 m** and should be re-fitted from `run*/frames.jsonl` (per-frame outcomes
  with plate pixels and image position) before W3.3 is judged. That changes the B01 baseline, so it
  is the reviewer's call (05 W1.5 says "re-fit `sensors.rgb.decode_calibration`").
- **Detector tuning** (`ArucoDecoder(params=…)`: e.g. `minMarkerPerimeterRate`,
  `adaptiveThreshWinSize*`, corner refinement) is a cheap experiment that could lift 20–25 m.
